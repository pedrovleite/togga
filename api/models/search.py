from datetime import date
from typing import Annotated

from pydantic import BaseModel, Field


class SearchQuery(BaseModel):
    """Search query parameters as a Pydantic model."""

    q: Annotated[str, Field(min_length=1, max_length=500)]
    tribunal: list[str] | None = None
    area_tematica: str | None = None
    relator: str | None = None
    meio_processual: str | None = None
    data_de: date | None = None
    data_ate: date | None = None
    page: Annotated[int, Field(ge=1)] = 1
    per_page: Annotated[int, Field(ge=1, le=100)] = 20
    sort: str = "relevance"
