from fastapi import APIRouter, Depends

from dependencies import require_pro

router = APIRouter()


@router.get("")
async def list_saved_searches(user: dict = Depends(require_pro)) -> list[dict]:
    """List saved searches for the current Pro user."""
    # TODO: implement
    return []


@router.post("", status_code=201)
async def create_saved_search(user: dict = Depends(require_pro)) -> dict:
    """Save a search for the current Pro user."""
    # TODO: implement
    return {"message": "Not yet implemented"}


@router.delete("/{search_id}", status_code=204)
async def delete_saved_search(
    search_id: int,
    user: dict = Depends(require_pro),
) -> None:
    """Delete a saved search."""
    # TODO: implement
    pass
