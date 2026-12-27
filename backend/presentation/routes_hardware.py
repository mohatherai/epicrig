"""The graphics cards and processors a visitor can pick."""
from typing import Annotated

from fastapi import APIRouter, Query

from ..business import hardware_search
from .schemas import Names, Search

router = APIRouter(prefix="/api/v2", tags=["hardware"])
Limit = Annotated[int, Query(ge=1, le=5000)]


@router.get("/gpus", response_model=Names)
def gpus(q: Search = "", limit: Limit = 20):
    total, items = hardware_search.search(hardware_search.graphics_cards(), q, limit)
    return {"total": total, "items": items}


@router.get("/cpus", response_model=Names)
def cpus(q: Search = "", limit: Limit = 20):
    total, items = hardware_search.search(hardware_search.processors(), q, limit)
    return {"total": total, "items": items}
