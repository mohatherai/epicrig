"""The games with FPS estimates, and the store page check for every Steam game."""
from typing import Annotated, Literal

from fastapi import APIRouter, Query
from fastapi.exceptions import RequestValidationError

from ..business import game_list, requirements_check
from .schemas import Games, RequirementPage, Search

router = APIRouter(prefix="/api/v2", tags=["games"])
OptionalName = Annotated[str | None, Query(max_length=100)]
Year = Annotated[int | None, Query(ge=1980, le=2100)]


def _refuse(field, message):
    raise RequestValidationError([{"loc": ("query", field), "msg": message, "type": "value_error"}])


@router.get("/games", response_model=Games)
def games():
    found = [vars(game) for game in game_list.games().values()]
    return {"count": len(found), "games": found}


@router.get("/requirements", response_model=RequirementPage)
def requirements(q: Search = "", gpu: OptionalName = None, cpu: OptionalName = None,
                 ram_gb: Annotated[int | None, Query(ge=1, le=256)] = None,
                 status: Literal["recommended", "minimum", "below", "cannot_tell"] | None = None,
                 year_from: Year = None, year_to: Year = None, measured: bool | None = None,
                 sort: Literal["popular", "name", "newest"] = "popular",
                 page: Annotated[int, Query(ge=1, le=10000)] = 1, page_size: Annotated[int, Query(ge=1, le=50)] = 24):
    if (gpu is None) != (cpu is None):
        _refuse("gpu", "Send both gpu and cpu, or neither.")
    if status and gpu is None:
        _refuse("status", "The status filter needs gpu and cpu.")
    return requirements_check.search(gpu, cpu, ram_gb, q, status, year_from, year_to, measured, sort, page, page_size)
