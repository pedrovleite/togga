"""Parser para páginas individuais do Tribunal Constitucional.

Fonte: tribunalconstitucional.pt/tc/acordaos/YYYYNNNN.html

A página tem estrutura completamente diferente do DGSI (que usa tabelas
label/value). Aqui o conteúdo está em:

- `<title>TC > Jurisprudência > Acordãos > Acórdão NNN/YYYY</title>`
- `<div class="textoacordao">` contém:
    - Cabeçalho inline com "Processo n.º X/YYYY", "Plenário" / "Nª Secção",
      "Relator(a): NOME" — tudo em `<span>` text inline.
    - Texto integral do acórdão.
    - Assinatura "Lisboa, DD de MES de YYYY" no fim — única ocorrência
      desse padrão (testado em 3 acórdãos).

Campos NÃO disponíveis na página individual (verificado):
- descritores (existem na BD interna mas não expostos por acórdão).
- sumário separado do texto integral.
- votação.

Pipeline de descritores corre num pass separado via
`scripts/tc_backfill_descritores.py` (reverse-index por descritor).
"""

import hashlib
import logging
import re
from typing import Optional

from bs4 import BeautifulSoup, NavigableString

from parsers.encoding_utils import decode_response
from parsers.normalizers import normalize_relator

logger = logging.getLogger(__name__)

# Meses em português, lowercase, sem acentos para tolerância a "março"/"marco".
_MESES = {
    "janeiro": 1, "fevereiro": 2, "marco": 3, "março": 3, "abril": 4,
    "maio": 5, "junho": 6, "julho": 7, "agosto": 8, "setembro": 9,
    "outubro": 10, "novembro": 11, "dezembro": 12,
}

# Variantes da assinatura "Lisboa, ..." encontradas em probes:
#   - "Lisboa, 8 de Maio de 2026" (modern, padrão)
#   - "Lisboa 7 de Fevereiro de 1996" (sem vírgula, pre-1996)
#   - "Lisboa,16 Março de 1993" (sem espaço pós-vírgula, sem "de" entre dia e mês)
#   - "Lisboa, 23.09.2008" (numérico DD.MM.YYYY)
#   - "Lisboa, 1992.10.12" (numérico YYYY.MM.DD ISO-like, anos antigos)
#
# Todos os patterns aceitam: vírgula/ponto opcionais + whitespace opcional.
# Pre-2005 muitos acordaos usam "Lisboa." em vez de "Lisboa,".
_LISBOA_PREFIX = r"Lisboa[,.]?\s*"

_RE_LISBOA_DATE = re.compile(
    _LISBOA_PREFIX
    + r"(\d{1,2})\s+(?:de\s+)?([A-Za-zçÇãáéíóúâêôÁÉÍÓÚÂÊÔÃ]+)\s+(?:de\s+)?(\d{4})",
    re.IGNORECASE,
)
_RE_LISBOA_DATE_NUMERIC = re.compile(
    _LISBOA_PREFIX + r"(\d{1,2})[./\-](\d{1,2})[./\-](\d{4})",
    re.IGNORECASE,
)
_RE_LISBOA_DATE_ISO = re.compile(
    _LISBOA_PREFIX + r"(\d{4})[./\-](\d{1,2})[./\-](\d{1,2})",
    re.IGNORECASE,
)

# "Processo n.º 595/2026" — número e ano do processo.
# `:?` tolera o formato pré-2010 com dois-pontos: "Processo: n.º 189/89".
_RE_PROCESSO = re.compile(
    r"Processo\s*:?\s*(?:n\.?[ºo°]?\.?\s*)?(\d+(?:[\-/]\d+)*)\s*[/\-]?\s*(\d{2,4})?",
    re.IGNORECASE,
)

# "ACÓRDÃO Nº 409/2026" no body / title.
# \s tolera o newline que o BS4 introduz entre "ACÓRDÃO" e "Nº" no get_text.
# `N\.?[º°]?\.?` aceita N, N., Nº, N°, N.º, N.° (modern TC writes "N.º").
# Todo o prefixo é opcional para o formato antigo dos anos 80
# (e.g. <title>Acórdão 170/1986</title>).
_RE_ACORDAO_NUM = re.compile(
    r"AC[ÓO]RD[ÃA]O\s+(?:N\.?[º°]?\.?\s*)?(\d+)\s*/\s*(\d{2,4})",
    re.IGNORECASE | re.DOTALL,
)

# "Relator(a): Conselheir(a) X Y" ou "Relatora: X Y" — captura o nome.
_RE_RELATOR = re.compile(
    r"Relator(?:a)?\s*:\s*(?:Conselheir[oa]\s+)?([^\n\r<]{3,120})",
    re.IGNORECASE,
)

# "Plenário" ou "Nª Secção" perto do header.
_RE_SECCAO = re.compile(
    r"\b(Plen[áa]rio|[123][ªa]\s*Sec[çc][ãa]o)\b",
    re.IGNORECASE,
)


# Tags HTML que representam quebras de parágrafo / linha. BS4
# `get_text(sep)` insere `sep` entre TODOS os text nodes — incluindo
# entre `<span>`/`<b>`/`<i>` inline — partindo frases ao meio
# ("Relator: Conselheiro\nJosé Eduardo Figueiredo Dias"). Marcamos
# explicitamente fronteiras de bloco antes de flatten com espaço.
_BLOCK_TAGS = (
    "p", "div", "h1", "h2", "h3", "h4", "h5", "h6",
    "li", "blockquote", "pre", "tr",
)


def _extract_block_text(block) -> str:
    """Devolve texto preservando fronteiras de parágrafo.

    Páginas TC são HTML exportado do Word ("Microsoft Word 15 (filtered)")
    — Word mete `\\n` literais DENTRO do text content (visual soft-wrap
    do source .docx) e gera muitos `<p class="MsoNormal">` vazios para
    espaço vertical. Estratégia em 3 passes:

    1. `<br>` → `\\n` (mantemos como quebra forçada)
    2. Marcadores `\\n\\n` antes/depois de cada tag de bloco
       (`<p>`, `<div>`, `<li>`, etc.) — usamos 2 para distinguir
       fronteira lógica dos soft-wraps do Word
    3. Pós-processamento: NBSP/tabs/spaces colapsam; `\\n` isolado
       (≠ marcador) → space (era soft-wrap); `\\n{3,}` → `\\n\\n`

    NOTA: muta o `block` (insere NavigableString nas fronteiras). O
    chamador não deve reutilizar o `block` depois desta chamada — usar
    sempre o texto devolvido.
    """
    for br in block.find_all("br"):
        br.replace_with("\n\n")
    for tag in block.find_all(_BLOCK_TAGS):
        tag.insert(0, NavigableString("\n\n"))
        tag.append(NavigableString("\n\n"))
    text = block.get_text(" ", strip=False)
    # NBSP e tabs viram espaço; runs de espaço colapsam.
    text = re.sub(r"[ \t\xa0]+", " ", text)
    # Single `\n` (≠ marcador de bloco) é soft-wrap do Word — vira space.
    # `(?<!\n)\n(?!\n)` casa só com newline isolado (não adjacente a outro).
    text = re.sub(r"(?<!\n)\n(?!\n)", " ", text)
    # Trim whitespace lateral em cada linha.
    text = re.sub(r" *\n *", "\n", text)
    # Colapsar 3+ newlines em 2 (1 linha em branco = separador de parágrafo).
    text = re.sub(r"\n{3,}", "\n\n", text)
    # Colapsar runs de spaces consecutivos resultantes do soft-wrap fix.
    text = re.sub(r" {2,}", " ", text)
    return text.strip()


def _compute_hash(data: dict) -> str:
    """Hash do conteúdo essencial — usado pelo pipeline para detetar updates."""
    parts = [
        data.get("texto_integral", "") or "",
        data.get("processo", "") or "",
        str(data.get("data_sessao") or ""),
    ]
    combined = "|".join(parts)
    return hashlib.sha256(combined.encode("utf-8")).hexdigest()


def _parse_lisboa_date(text: str) -> Optional[str]:
    """Procura a assinatura de data e devolve ISO YYYY-MM-DD.

    Suporta dois formatos:
    - Textual: "Lisboa[,] DD de MES de YYYY" (assinatura padrão pós-2010)
    - Numérico: "Lisboa[,] DD.MM.YYYY" / DD/MM/YYYY / DD-MM-YYYY
      (anos 2007-2009 + esparsos)
    """
    m = _RE_LISBOA_DATE.search(text)
    if m:
        day = int(m.group(1))
        mes_raw = m.group(2).lower()
        # Tolera "março" e "marco"; remove acentos comuns.
        mes_key = (mes_raw
                   .replace("á", "a").replace("é", "e").replace("ç", "c"))
        month = _MESES.get(mes_key)
        if month:
            year = int(m.group(3))
            if 1983 <= year <= 2099 and 1 <= day <= 31:
                return f"{year:04d}-{month:02d}-{day:02d}"

    # Fallback ao formato numérico DD.MM.YYYY (~2007-2009).
    m_num = _RE_LISBOA_DATE_NUMERIC.search(text)
    if m_num:
        day = int(m_num.group(1))
        month = int(m_num.group(2))
        year = int(m_num.group(3))
        if 1983 <= year <= 2099 and 1 <= month <= 12 and 1 <= day <= 31:
            return f"{year:04d}-{month:02d}-{day:02d}"

    # Fallback ao formato ISO YYYY.MM.DD (anos antigos, raro).
    m_iso = _RE_LISBOA_DATE_ISO.search(text)
    if m_iso:
        year = int(m_iso.group(1))
        month = int(m_iso.group(2))
        day = int(m_iso.group(3))
        if 1983 <= year <= 2099 and 1 <= month <= 12 and 1 <= day <= 31:
            return f"{year:04d}-{month:02d}-{day:02d}"

    return None


def parse_tc_acordao(raw_body: bytes, url: str) -> Optional[dict]:
    """Parse um acórdão TC oficial em dict pronto para o pipeline.

    Args:
        raw_body: bytes da resposta HTTP.
        url: URL original (guardada em url_original).

    Returns:
        Dict com os campos do schema acordaos, ou None se a página não
        tiver os essenciais (processo, número de acórdão).
    """
    html = decode_response(raw_body)
    soup = BeautifulSoup(html, "lxml")

    block = soup.find("div", class_="textoacordao")
    if not block:
        logger.warning("TC %s: sem div.textoacordao — saltando.", url)
        return None

    block_text = _extract_block_text(block)

    data = {
        "tribunal": "TC",
        "processo": None,
        "data_sessao": None,
        "data_sessao_precisao": "exact",
        "relator": None,
        "votacao": None,
        "meio_processual": None,
        "decisao_resumo": None,
        "area_tematica": None,
        "seccao": None,
        "n_convencional": None,
        "n_documento": None,
        "privacidade": None,
        "sumario": None,
        "texto_integral": block_text,
        "url_original": url,
        "doc_id": _doc_id_from_url(url),
        "hash_conteudo": None,
        "descritores": [],
        "legislacao_nacional": None,
        "jurisprudencia_nacional": None,
        "legislacao_comunitaria": None,
        "source": "tc_official",
    }

    # Processo: "Processo n.º X/YYYY".
    m_proc = _RE_PROCESSO.search(block_text)
    if m_proc:
        num = m_proc.group(1).strip()
        ano = m_proc.group(2)
        # Normaliza para formato consistente "NNN/YY" que casa com a grid v22.
        if ano:
            ano2 = ano[-2:] if len(ano) >= 2 else ano
            data["processo"] = f"{num}/{ano2}"
        else:
            data["processo"] = num

    # Número do acórdão -> n_documento (semântica equivalente do DGSI).
    # Procura no texto extraído pelo BS4, que normaliza o whitespace entre
    # "ACÓRDÃO" e "Nº" — o raw HTML mete-os em linhas separadas.
    m_ac = _RE_ACORDAO_NUM.search(block_text)
    if m_ac:
        data["n_documento"] = f"{m_ac.group(1)}/{m_ac.group(2)}"

    # Secção / Plenário.
    m_sec = _RE_SECCAO.search(block_text)
    if m_sec:
        data["seccao"] = m_sec.group(1)

    # Relator.
    m_rel = _RE_RELATOR.search(block_text)
    if m_rel:
        relator_raw = m_rel.group(1).strip()
        # O regex pode apanhar texto a mais; corta no primeiro line break ou
        # no início do "Acordam" (que segue tipicamente).
        relator_raw = re.split(r"\s*(?:Acordam|[\n\r])", relator_raw)[0]
        data["relator"] = normalize_relator(relator_raw)

    # Data — assinatura "Lisboa, X de Y de Z" no fim. Vários formatos.
    parsed_date = _parse_lisboa_date(block_text)
    if parsed_date:
        data["data_sessao"] = parsed_date
        data["data_sessao_precisao"] = "exact"
    else:
        # Fallback: pre-2005 alguns acordaos não têm signature de data no
        # site. Inferir ano do URL (`/tc/acordaos/YYYYNNNN.html`) e usar
        # YYYY-01-01 com precisão "year_only" — UI mostra "2003" não
        # "01/01/2003" para evitar misrepresentação.
        url_year = _year_from_url(url)
        if url_year:
            data["data_sessao"] = f"{url_year:04d}-01-01"
            data["data_sessao_precisao"] = "year_only"

    data["hash_conteudo"] = _compute_hash(data)

    if not data["processo"] and not data["n_documento"]:
        logger.warning("TC %s: sem processo nem n_documento — saltando.", url)
        return None

    # Se falta o processo mas temos n_documento, usamos o número do acórdão
    # como processo (chave UNIQUE precisa de algo).
    if not data["processo"]:
        data["processo"] = data["n_documento"]

    return data


def _doc_id_from_url(url: str) -> Optional[str]:
    """Extrai 'YYYYNNNN' do URL como doc_id (cabe nos 64 chars do schema)."""
    if not url:
        return None
    m = re.search(r"/(\d{6,8})\.html", url)
    return m.group(1) if m else None


def _year_from_url(url: str) -> Optional[int]:
    """Extrai YYYY do URL `/tc/acordaos/YYYYNNNN.html`. Fallback para
    acordaos pre-2005 sem data específica no texto."""
    if not url:
        return None
    m = re.search(r"/(\d{4})\d{3,4}\.html", url)
    if not m:
        return None
    year = int(m.group(1))
    if 1983 <= year <= 2099:
        return year
    return None
