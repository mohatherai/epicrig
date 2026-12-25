"""Shops and their devices, as a visitor sees them. Accounts are in routes_accounts.py, reservations in routes_reservations.py."""
from typing import Annotated

from fastapi import APIRouter, Path
from pydantic import BeforeValidator

from ..business import shop_pages
from .schemas import Listing, ListingFps, Resolution, Setting, Shop, ShopCard

router = APIRouter(prefix="/api/v2", tags=["shops"])
Slug = Annotated[str, Path(max_length=80, pattern="^[a-z0-9]+(-[a-z0-9]+)*$")]
# In an address every value is text: "1080" becomes the number 1080 before the list of allowed values is checked.
ResolutionInAddress = Annotated[Resolution, BeforeValidator(lambda text: int(text) if str(text).isdigit() else text)]
ListingId = Annotated[int, Path(ge=1, le=2**31 - 1)]


@router.get("/shops", response_model=list[ShopCard])
def shops():
    return shop_pages.shops()


@router.get("/shops/{slug}", response_model=Shop)
def shop(slug: Slug):
    return shop_pages.shop(slug)


@router.get("/listings", response_model=list[Listing])
def private_listings():
    """Laptops of private sellers, featured first. Those of shops are at /shops/{slug}."""
    return shop_pages.private_listings()


@router.get("/listings/{listing_id}", response_model=Listing)
def listing(listing_id: ListingId):
    return shop_pages.listing(listing_id)


@router.get("/listings/{listing_id}/fps", response_model=ListingFps)
def listing_fps(listing_id: ListingId, resolution: ResolutionInAddress = 1080, setting: Setting = "med"):
    return shop_pages.listing_fps(listing_id, resolution, setting)
