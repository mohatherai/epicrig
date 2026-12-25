"""Private sellers: a free account, sending a laptop for approval, asking for "featured", and the admin's page for all of it."""
from fastapi import APIRouter, Depends, Response

from ..business import accounts, private_sellers
from . import schemas
from .routes_accounts import Address, Admin, Code, RowId, from_our_pages, remember

router = APIRouter(prefix="/api/v2", tags=["private sellers"], dependencies=[Depends(from_our_pages)])


@router.post("/sellers", response_model=schemas.Me)
def register(body: schemas.SellerRegistration, old: Code, where: Address, response: Response):
    code = private_sellers.register(body.name, body.city, body.phone, body.password, where)
    accounts.sign_out(old)
    remember(response, code)
    return accounts.me(code)


# ---- the seller's own laptop. Adding, editing and photos are in routes_laptops.py, the same as for a shop.
@router.post("/account/private/{row}/send", response_model=schemas.OwnLaptop)
def send(row: RowId, code: Code):
    return private_sellers.send(code, row)


@router.post("/account/private/{row}/off", response_model=schemas.OwnLaptop)
def take_off(row: RowId, body: schemas.Decision, code: Code):
    return private_sellers.take_off(code, row, body.sold)


@router.post("/account/private/{row}/featured", response_model=schemas.OwnLaptop)
def ask_featured(row: RowId, code: Code):
    return private_sellers.ask_featured(code, row)


@router.post("/account/private/{row}/featured/cancel", response_model=schemas.OwnLaptop)
def cancel_featured(row: RowId, code: Code):
    return private_sellers.cancel_featured(code, row)


# ---- the admin
@router.get("/admin/sellers", response_model=schemas.Sellers)
def overview(_admin: Admin):
    return private_sellers.overview()


@router.post("/admin/sellers/{row}/checked", response_model=schemas.Sellers)
def phone_checked(row: RowId, admin: Admin):
    private_sellers.phone_checked(admin, row)
    return private_sellers.overview()


@router.post("/admin/sellers/{row}/remove", response_model=schemas.Sellers)
def remove(row: RowId, admin: Admin):
    private_sellers.remove(admin, row)
    return private_sellers.overview()


@router.post("/admin/sellers/{row}/block", response_model=schemas.Sellers)
def block(row: RowId, admin: Admin):
    private_sellers.block(admin, row, True)
    return private_sellers.overview()


@router.post("/admin/sellers/{row}/unblock", response_model=schemas.Sellers)
def unblock(row: RowId, admin: Admin):
    private_sellers.block(admin, row, False)
    return private_sellers.overview()


@router.post("/admin/listings/{row}/approve", response_model=schemas.Sellers)
def approve(row: RowId, body: schemas.Approval, admin: Admin):
    private_sellers.approve(admin, row, body.changed_at)
    return private_sellers.overview()


@router.post("/admin/listings/{row}/refuse", response_model=schemas.Sellers)
def refuse(row: RowId, body: schemas.Refusal, admin: Admin):
    private_sellers.refuse(admin, row, body.reason)
    return private_sellers.overview()


@router.post("/admin/featured/{row}/paid", response_model=schemas.Sellers)
def featured_paid(row: RowId, body: schemas.PaidHow, admin: Admin):
    private_sellers.featured_paid(admin, row, body.method, body.received_on, body.receipt_no)
    return private_sellers.overview()


@router.post("/admin/settings/featured", response_model=schemas.Sellers)
def set_featured(body: schemas.FeaturedSettings, admin: Admin):
    private_sellers.set_featured(admin, body.price_iqd, body.days)
    return private_sellers.overview()
