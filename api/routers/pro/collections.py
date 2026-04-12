from fastapi import APIRouter, Depends

from dependencies import require_pro

router = APIRouter()


@router.get("")
async def list_collections(user: dict = Depends(require_pro)) -> list[dict]:
    """List collections for the current Pro user."""
    # TODO: implement
    return []


@router.post("", status_code=201)
async def create_collection(user: dict = Depends(require_pro)) -> dict:
    """Create a collection for the current Pro user."""
    # TODO: implement
    return {"message": "Not yet implemented"}


@router.get("/{collection_id}")
async def get_collection(
    collection_id: int, user: dict = Depends(require_pro)
) -> dict:
    """Get a specific collection with its acordaos."""
    # TODO: implement
    return {"message": "Not yet implemented"}


@router.put("/{collection_id}")
async def update_collection(
    collection_id: int, user: dict = Depends(require_pro)
) -> dict:
    """Update a collection."""
    # TODO: implement
    return {"message": "Not yet implemented"}


@router.delete("/{collection_id}", status_code=204)
async def delete_collection(
    collection_id: int, user: dict = Depends(require_pro)
) -> None:
    """Delete a collection."""
    # TODO: implement
    pass


@router.post("/{collection_id}/acordaos/{acordao_id}", status_code=201)
async def add_acordao_to_collection(
    collection_id: int,
    acordao_id: int,
    user: dict = Depends(require_pro),
) -> dict:
    """Add an acordao to a collection."""
    # TODO: implement
    return {"message": "Not yet implemented"}


@router.delete("/{collection_id}/acordaos/{acordao_id}", status_code=204)
async def remove_acordao_from_collection(
    collection_id: int,
    acordao_id: int,
    user: dict = Depends(require_pro),
) -> None:
    """Remove an acordao from a collection."""
    # TODO: implement
    pass
