"""A shop's own laptops, and the photos of every laptop. No address takes a shop: it comes from the sign-in."""
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Request
from fastapi.responses import FileResponse

from ..business import shop_laptops
from . import schemas
from .routes_accounts import Code, RowId, from_our_pages

router = APIRouter(prefix="/api/v2/account/laptops", tags=["laptops"], dependencies=[Depends(from_our_pages)])
pictures = APIRouter(tags=["laptops"])


async def file_content(request: Request):
    """The photo is the whole body; its size was limited before it arrived here (security.BodyLimit)."""
    return await request.body()


@router.get("", response_model=list[schemas.OwnLaptop])
def laptops(code: Code):
    return shop_laptops.laptops(code)


@router.post("", response_model=schemas.OwnLaptop)
def add(body: schemas.LaptopInput, code: Code):
    return shop_laptops.add(code, body.model_dump())


@router.post("/{row}", response_model=schemas.OwnLaptop)
def change(row: RowId, body: schemas.LaptopInput, code: Code):
    return shop_laptops.change(code, row, body.model_dump())


@router.post("/{row}/show", response_model=schemas.OwnLaptop)
def show(row: RowId, code: Code):
    return shop_laptops.show(code, row, True)


@router.post("/{row}/hide", response_model=schemas.OwnLaptop)
def hide(row: RowId, code: Code):
    return shop_laptops.show(code, row, False)


@router.post("/{row}/photos", response_model=schemas.OwnLaptop)
def add_photo(row: RowId, code: Code, content: Annotated[bytes, Depends(file_content)]):
    return shop_laptops.add_photo(code, row, content)


@router.post("/{row}/photos/{photo}/remove", response_model=schemas.OwnLaptop)
def remove_photo(row: RowId, photo: RowId, code: Code):
    return shop_laptops.remove_photo(code, row, photo)


@router.post("/{row}/photos/{photo}/first", response_model=schemas.OwnLaptop)
def first_photo(row: RowId, photo: RowId, code: Code):
    return shop_laptops.first_photo(code, row, photo)


@pictures.get("/media/listings/{row}/{name}")
def picture(row: RowId, name: Annotated[str, Path(pattern=r"^[a-z0-9]{1,64}\.webp$")], code: Code):
    file = shop_laptops.photo_file(code, f"listings/{row}/{name}")
    if file is None:
        raise HTTPException(status_code=404)
    # An hour in the visitor's own browser only: a hidden laptop's photos must not live on in a shared cache.
    return FileResponse(file, media_type="image/webp", headers={"Cache-Control": "private, max-age=3600"})
