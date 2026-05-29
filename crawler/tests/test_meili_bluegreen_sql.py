"""Guard rail: bluegreen SQL deve emitir todos os campos que `transform_row`
consome, senão o payload Meili fica com NULL silencioso.

Bug histórico (2026-05-29): `meili_bluegreen.py` tinha query SQL própria
que omitia `a.criado_em`. Como `transform_row` faz `row.get("criado_em")`
(fallback None), o reindex completo populou criado_em=NULL em 411k docs.
O filtro `criado_em >= since_ts` do digest matcha 0 hits, neutralizando
todo o fix.
"""

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

import meili_bluegreen  # noqa: E402


REQUIRED_COLUMNS = {
    "id",
    "tribunal",
    "processo",
    "data_sessao",
    "data_sessao_precisao",
    "criado_em",
}


def _extract_select_columns(source: str) -> set[str]:
    """Find `a.<col>` references inside the SQL string in `populate_v2`.

    Não é parser SQL — é heurística suficiente para apanhar as colunas
    qualificadas com o alias `a.`.
    """
    return set(re.findall(r"\ba\.([a-z_]+)", source))


def test_bluegreen_select_includes_required_columns():
    source = Path(meili_bluegreen.__file__).read_text(encoding="utf-8")
    selected = _extract_select_columns(source)
    missing = REQUIRED_COLUMNS - selected
    assert not missing, (
        f"meili_bluegreen.py SQL não inclui: {missing}. "
        f"transform_row vai emitir NULL para estes campos no payload Meili, "
        f"o que neutraliza filtros dependentes (ex: digest de alertas)."
    )
