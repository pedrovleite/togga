from fastapi import APIRouter, Depends

from dependencies import require_pro

router = APIRouter()


@router.get("")
async def list_notes(user: dict = Depends(require_pro)) -> list[dict]:
    """List notes for the current Pro user."""
    # TODO: implement
    return []


@router.post("", status_code=201)
async def create_note(user: dict = Depends(require_pro)) -> dict:
    """Create a note for the current Pro user."""
    # TODO: implement
    return {"message": "Not yet implemented"}


@router.get("/{note_id}")
async def get_note(note_id: int, user: dict = Depends(require_pro)) -> dict:
    """Get a specific note."""
    # TODO: implement
    return {"message": "Not yet implemented"}


@router.put("/{note_id}")
async def update_note(note_id: int, user: dict = Depends(require_pro)) -> dict:
    """Update a note."""
    # TODO: implement
    return {"message": "Not yet implemented"}


@router.delete("/{note_id}", status_code=204)
async def delete_note(note_id: int, user: dict = Depends(require_pro)) -> None:
    """Delete a note."""
    # TODO: implement
    pass
