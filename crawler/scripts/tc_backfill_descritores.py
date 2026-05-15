#!/usr/bin/env python3
"""Pass 2 do crawl TC oficial: reverse-index dos descritores.

A página individual `tribunalconstitucional.pt/tc/acordaos/YYYYNNNN.html`
não expõe descritores por acórdão. A BD `acordaosv22` tem-nos indexados
(3500+ tags com IDs) mas só os usa como filtro de pesquisa, nunca os
mostra por linha.

Este script faz reverse-index:
1. Apanha a lista de descritores (id -> nome) da home v22.
2. Para cada descritor, faz POST grid filtrando por esse descritor.
3. Para cada linha da grid, extrai (Acórdão NNN/YY, Ano).
4. Resolve para o acordao.id local via n_documento normalizado.
5. UPSERT em `descritores` e `acordao_descritores`.

Idempotente: corre cada vez que se quer reconciliar. `ON CONFLICT DO NOTHING`
no link, `ON CONFLICT DO NOTHING` no descritor.

Custo: ~3500 POSTs base + paginação. Com DOWNLOAD_DELAY 1.5s → ~90 min
para a run completa. Roda fora do cron normal (ad-hoc).

Uso:
    DATABASE_URL=postgresql://... python tc_backfill_descritores.py
    DATABASE_URL=... python tc_backfill_descritores.py --limit 5
"""

import argparse
import logging
import os
import re
import sys
import time
from typing import Iterator

import psycopg2
import requests
from bs4 import BeautifulSoup
from unidecode import unidecode

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("tc_backfill_descritores")

BASE_V22 = "https://acordaosv22.tribunalconstitucional.pt"
USER_AGENT = "togga-crawler/1.0 (+https://togga.pt)"
REQUEST_DELAY = 1.5  # segundos entre requests
PAGE_MAX = 50  # safety cap por descritor


def _normalize_descritor(raw: str) -> str:
    return unidecode(raw).lower().strip()


def fetch_descritor_options(session: requests.Session) -> list[tuple[int, str]]:
    """Apanha a lista <option> do <select id="DescritoresFrom"> na home v22."""
    r = session.get(BASE_V22 + "/", timeout=30)
    r.raise_for_status()
    soup = BeautifulSoup(r.text, "lxml")
    opts = soup.select("#DescritoresFrom option")
    out = []
    for o in opts:
        val = o.get("value")
        nome = o.get_text(strip=True)
        if not val or not nome:
            continue
        try:
            descritor_id = int(val)
        except ValueError:
            continue
        out.append((descritor_id, nome))
    logger.info("Descobertos %d descritores na v22.", len(out))
    return out


def fetch_grid_for_descritor(
    session: requests.Session, descritor_id: int, page: int = 1
) -> tuple[list[str], int]:
    """Faz POST grid filtrando por descritor. Devolve (lista de Acórdão N/YY,
    total páginas)."""
    data = {
        "AnoAcordaoInicio": "",
        "AnoAcordaoFim": "",
        "NumAcordaoInicio": "",
        "NumAcordaoFim": "",
        "NumProcessoInicio": "",
        "NumProcessoFim": "",
        "AnoProcessoInicio": "",
        "AnoProcessoFim": "",
        "DataAcordaoInicio": "",
        "DataAcordaoFim": "",
        "Especie": "",
        "DescritoresFrom": str(descritor_id),
        "Page": str(page),
    }
    headers = {
        "User-Agent": USER_AGENT,
        "X-Requested-With": "XMLHttpRequest",
        "Referer": BASE_V22 + "/",
    }
    r = session.post(
        BASE_V22 + "/PesquisaAcordao/ActualizaGridAcordaos",
        data=data,
        headers=headers,
        timeout=60,
    )
    r.raise_for_status()
    soup = BeautifulSoup(r.text, "lxml")

    # Cada linha tem `<td><a href=".../YYYYNNNN.html">NNNN/YY</a></td>`.
    acordaos: list[str] = []
    for tr in soup.find_all("tr", class_=["row", "alt"]):
        a = tr.find("a", href=re.compile(r"/tc/acordaos/\d+\.html"))
        if not a:
            continue
        label = a.get_text(strip=True)  # ex.: "1212/25"
        if label:
            acordaos.append(label)

    pager_links = soup.select(".pager a")
    total_pages = max(len(pager_links), 1) if pager_links else 1
    return acordaos, total_pages


def acordao_label_to_n_documento(label: str) -> str | None:
    """Converte '1212/25' (label da grid) para '1212/2025' (formato local)."""
    m = re.match(r"^\s*(\d+)\s*/\s*(\d{2})\s*$", label)
    if not m:
        return None
    num, yy = m.group(1), m.group(2)
    # Heurística do TC: anos 60-99 → 19xx, 00-59 → 20xx. TC só começou em 1983.
    yy_int = int(yy)
    year = 1900 + yy_int if yy_int >= 60 else 2000 + yy_int
    return f"{num}/{year}"


def build_acordao_index(conn) -> dict[str, int]:
    """Mapa n_documento -> acordao.id para todos os acórdãos TC oficiais
    actualmente em BD. Usado para resolver as referências da grid."""
    cur = conn.cursor()
    cur.execute(
        "SELECT id, n_documento FROM acordaos "
        "WHERE source = 'tc_official' AND n_documento IS NOT NULL"
    )
    idx = {n_doc: aid for aid, n_doc in cur.fetchall()}
    cur.close()
    return idx


def upsert_descritor(conn, nome: str) -> int:
    """Insere o descritor (idempotente) e devolve o id."""
    normalized = _normalize_descritor(nome)
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO descritores (nome, nome_normalizado)
        VALUES (%s, %s)
        ON CONFLICT (nome_normalizado) DO NOTHING
        RETURNING id
        """,
        (nome.strip(), normalized),
    )
    row = cur.fetchone()
    if row:
        descritor_id = row[0]
    else:
        cur.execute(
            "SELECT id FROM descritores WHERE nome_normalizado = %s",
            (normalized,),
        )
        descritor_id = cur.fetchone()[0]
    cur.close()
    return descritor_id


def link_acordao_descritor(conn, acordao_id: int, descritor_id: int) -> bool:
    """Liga acordao_id <-> descritor_id, idempotente. Devolve True se novo."""
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO acordao_descritores (acordao_id, descritor_id)
        VALUES (%s, %s)
        ON CONFLICT DO NOTHING
        """,
        (acordao_id, descritor_id),
    )
    inserted = cur.rowcount > 0
    cur.close()
    return inserted


def iter_acordao_labels(
    session: requests.Session, descritor_id: int
) -> Iterator[str]:
    """Itera todas as páginas da grid filtrada por descritor."""
    page = 1
    while page <= PAGE_MAX:
        labels, total = fetch_grid_for_descritor(session, descritor_id, page)
        if not labels:
            return
        for lbl in labels:
            yield lbl
        if page >= total:
            return
        page += 1
        time.sleep(REQUEST_DELAY)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--limit", type=int, help="Limita número de descritores (para smoke)."
    )
    parser.add_argument(
        "--start-from", type=int, default=0,
        help="Saltar os primeiros N descritores (resume)."
    )
    args = parser.parse_args()

    database_url = os.environ.get("DATABASE_URL")
    if not database_url:
        logger.error("DATABASE_URL não definida.")
        sys.exit(1)

    conn = psycopg2.connect(database_url)
    conn.autocommit = False
    logger.info("Conectado à BD.")

    acordao_idx = build_acordao_index(conn)
    logger.info("BD tem %d acórdãos TC oficiais para reconciliar.",
                len(acordao_idx))
    if not acordao_idx:
        logger.warning("Sem acórdãos TC oficiais em BD — correr Pass 1 primeiro.")
        return

    session = requests.Session()
    session.headers["User-Agent"] = USER_AGENT

    descritores = fetch_descritor_options(session)
    if args.limit:
        descritores = descritores[args.start_from:args.start_from + args.limit]
    else:
        descritores = descritores[args.start_from:]

    total_links_new = 0
    total_unresolved = 0
    started = time.time()

    for i, (descritor_id_v22, nome) in enumerate(descritores, start=1):
        try:
            descritor_local_id = upsert_descritor(conn, nome)
            new_links = 0
            unresolved = 0
            for label in iter_acordao_labels(session, descritor_id_v22):
                n_doc = acordao_label_to_n_documento(label)
                if not n_doc:
                    continue
                acordao_id = acordao_idx.get(n_doc)
                if acordao_id is None:
                    unresolved += 1
                    continue
                if link_acordao_descritor(conn, acordao_id, descritor_local_id):
                    new_links += 1
            conn.commit()
            total_links_new += new_links
            total_unresolved += unresolved
            elapsed = time.time() - started
            logger.info(
                "[%d/%d] %s — +%d links, %d acórdãos não locais (elapsed %.0fs)",
                i, len(descritores), nome, new_links, unresolved, elapsed,
            )
            time.sleep(REQUEST_DELAY)
        except Exception as e:
            logger.exception("Erro no descritor %s (%d): %s",
                             nome, descritor_id_v22, e)
            conn.rollback()

    logger.info(
        "Done. %d novos links criados, %d acórdãos da grid sem match local.",
        total_links_new, total_unresolved,
    )
    conn.close()


if __name__ == "__main__":
    main()
