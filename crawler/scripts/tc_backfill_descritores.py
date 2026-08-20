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

from __future__ import annotations

import argparse
import json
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
    total páginas).

    Atenção: o form v22 tem 2 selects. `DescritoresFrom` é a lista de
    *disponíveis* (esquerda), `DescritoresTo` é a *selecção* (direita)
    e é a única que filtra o grid. POST com `DescritoresFrom` é
    silenciosamente ignorado e devolve o default (acórdãos mais recentes
    sem filtro). Bug observado em prod 2026-05-15: 60k+ links bogus
    inseridos antes do fix.
    """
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
        "DescritoresTo": str(descritor_id),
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


def build_acordao_index(conn, since_job_id: str | None = None) -> dict[str, int]:
    """Mapa n_documento -> acordao.id para acórdãos TC oficiais em BD.

    Quando `since_job_id` é dado, restringe a acórdãos criados/actualizados
    dentro da janela do job (`created_at BETWEEN job.started_at AND
    job.finished_at`). Útil para rodar Pass 2 logo após um backfill
    específico (Story 2.3 do PRD backfill-efficiency) sem reprocessar
    o histórico todo.
    """
    cur = conn.cursor()
    if since_job_id:
        cur.execute(
            """
            SELECT a.id, a.n_documento
            FROM acordaos a
            JOIN tc_backfill_jobs j ON j.job_id = %s
            WHERE a.source = 'tc_official'
              AND a.n_documento IS NOT NULL
              AND j.started_at IS NOT NULL
              AND a.criado_em >= j.started_at
              AND (j.finished_at IS NULL OR a.criado_em <= j.finished_at)
            """,
            (since_job_id,),
        )
    else:
        cur.execute(
            "SELECT id, n_documento FROM acordaos "
            "WHERE source = 'tc_official' AND n_documento IS NOT NULL"
        )
    idx = {n_doc: aid for aid, n_doc in cur.fetchall()}
    cur.close()
    return idx


def compute_descritores_coverage(conn, since_job_id: str | None = None) -> tuple[int, int]:
    """Devolve `(acordaos_com_descritor, total_acordaos)` para o job (ou
    todos os tc_official quando `since_job_id` é None).

    Story 2.3: usado pelo worker para decidir se o job termina como
    `completed` ou `completed_with_warnings` (<90% de cobertura).
    """
    cur = conn.cursor()
    if since_job_id:
        cur.execute(
            """
            SELECT
              COUNT(DISTINCT a.id) FILTER (
                  WHERE EXISTS (
                      SELECT 1 FROM acordao_descritores ad
                      WHERE ad.acordao_id = a.id
                  )
              ) AS with_desc,
              COUNT(*) AS total
            FROM acordaos a
            JOIN tc_backfill_jobs j ON j.job_id = %s
            WHERE a.source = 'tc_official'
              AND j.started_at IS NOT NULL
              AND a.criado_em >= j.started_at
              AND (j.finished_at IS NULL OR a.criado_em <= j.finished_at)
            """,
            (since_job_id,),
        )
    else:
        cur.execute(
            """
            SELECT
              COUNT(DISTINCT a.id) FILTER (
                  WHERE EXISTS (
                      SELECT 1 FROM acordao_descritores ad
                      WHERE ad.acordao_id = a.id
                  )
              ) AS with_desc,
              COUNT(*) AS total
            FROM acordaos a
            WHERE a.source = 'tc_official'
            """,
        )
    row = cur.fetchone()
    cur.close()
    return (row[0] or 0, row[1] or 0)


def avg_descritores_per_acordao(conn, since_job_id: str | None = None) -> tuple[float, int]:
    """Devolve (avg_descritores_por_acordao_com_links, max_descritores).

    Smoke check para detectar contaminação por filtro mal aplicado.
    Legítimo: TC v22 grid retorna pequenos subsets (1-30 acórdãos por
    descritor); cada acórdão tem tipicamente 3-15 descritores. Bug em
    2026-05-15: filtro `DescritoresFrom` ignorado → cada acórdão ficou
    com TODOS os descritores processados (max 921).
    """
    cur = conn.cursor()
    if since_job_id:
        cur.execute(
            """
            SELECT
              COALESCE(AVG(n)::float, 0) AS avg_n,
              COALESCE(MAX(n)::int, 0) AS max_n
            FROM (
                SELECT a.id, COUNT(ad.descritor_id) AS n
                FROM acordaos a
                JOIN tc_backfill_jobs j ON j.job_id = %s
                LEFT JOIN acordao_descritores ad ON ad.acordao_id = a.id
                WHERE a.source = 'tc_official'
                  AND j.started_at IS NOT NULL
                  AND a.criado_em >= j.started_at
                  AND (j.finished_at IS NULL OR a.criado_em <= j.finished_at)
                GROUP BY a.id
                HAVING COUNT(ad.descritor_id) > 0
            ) s
            """,
            (since_job_id,),
        )
    else:
        cur.execute(
            """
            SELECT
              COALESCE(AVG(n)::float, 0) AS avg_n,
              COALESCE(MAX(n)::int, 0) AS max_n
            FROM (
                SELECT a.id, COUNT(ad.descritor_id) AS n
                FROM acordaos a
                LEFT JOIN acordao_descritores ad ON ad.acordao_id = a.id
                WHERE a.source = 'tc_official'
                GROUP BY a.id
                HAVING COUNT(ad.descritor_id) > 0
            ) s
            """,
        )
    row = cur.fetchone()
    cur.close()
    return (float(row[0] or 0), int(row[1] or 0))


# Limites de contaminação. Acima destes, o filtro v22 não está a ser
# aplicado (regressão do bug DescritoresFrom→DescritoresTo) e o script
# faz exit com erro para não propagar dados podres.
MAX_AVG_DESCRITORES_PER_ACORDAO = 50.0
MAX_DESCRITORES_PER_ACORDAO = 150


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
    parser.add_argument(
        "--since-job-id", type=str, default=None,
        help="Restringe reconciliação aos acórdãos criados durante o job "
             "indicado (UUID de tc_backfill_jobs). Story 2.3.",
    )
    parser.add_argument(
        "--emit-coverage-json", action="store_true",
        help="No fim imprime uma linha JSON com {coverage_pct, with_desc, "
             "total} em stdout. Usado pelo worker para preencher "
             "tc_backfill_jobs.descritores_coverage_pct.",
    )
    args = parser.parse_args()

    database_url = os.environ.get("DATABASE_URL")
    if not database_url:
        logger.error("DATABASE_URL não definida.")
        sys.exit(1)

    conn = psycopg2.connect(database_url)
    conn.autocommit = False
    logger.info("Conectado à BD.")

    acordao_idx = build_acordao_index(conn, since_job_id=args.since_job_id)
    scope = f"job {args.since_job_id}" if args.since_job_id else "todos os tc_official"
    logger.info("BD tem %d acórdãos para reconciliar (%s).",
                len(acordao_idx), scope)
    if not acordao_idx:
        logger.warning("Sem acórdãos TC oficiais no scope — correr Pass 1 primeiro.")
        if args.emit_coverage_json:
            payload = json.dumps({"coverage_pct": 0.0, "with_desc": 0, "total": 0})
            print(f"COVERAGE_JSON: {payload}")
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
            acordao_ids_touched: set[int] = set()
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
                    acordao_ids_touched.add(acordao_id)
            if acordao_ids_touched:
                cur = conn.cursor()
                cur.execute(
                    "UPDATE acordaos SET atualizado_em = NOW() WHERE id = ANY(%s)",
                    (list(acordao_ids_touched),),
                )
                cur.close()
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

    with_desc, total = compute_descritores_coverage(
        conn, since_job_id=args.since_job_id
    )
    coverage_pct = (with_desc / total * 100.0) if total else 0.0
    logger.info(
        "Coverage: %d / %d acórdãos com descritor (%.1f%%).",
        with_desc, total, coverage_pct,
    )

    avg_n, max_n = avg_descritores_per_acordao(
        conn, since_job_id=args.since_job_id
    )
    logger.info(
        "Smoke check: avg_descritores_per_acordao=%.1f max=%d (limits %.0f / %d).",
        avg_n, max_n, MAX_AVG_DESCRITORES_PER_ACORDAO, MAX_DESCRITORES_PER_ACORDAO,
    )
    contamination = (
        avg_n > MAX_AVG_DESCRITORES_PER_ACORDAO
        or max_n > MAX_DESCRITORES_PER_ACORDAO
    )
    if contamination:
        logger.error(
            "Contaminação detectada (avg=%.1f, max=%d) — filtro v22 "
            "provavelmente não está a aplicar. Abortar com erro para "
            "não propagar dados podres.",
            avg_n, max_n,
        )

    if args.emit_coverage_json:
        # Sentinel `COVERAGE_JSON: …` para o worker grep-ar sem
        # contaminação de logger output (logs vão para stderr, mas
        # stderr está combinado em 2>&1 no worker).
        payload = json.dumps({
            "coverage_pct": round(coverage_pct, 2),
            "with_desc": with_desc,
            "total": total,
        })
        print(f"COVERAGE_JSON: {payload}")

    conn.close()

    if contamination:
        sys.exit(2)


if __name__ == "__main__":
    main()
