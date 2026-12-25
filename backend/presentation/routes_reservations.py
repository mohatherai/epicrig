"""Reservation codes: the buyer (a private link, no account), the shop (its sign-in) and the admin's page of sales and money."""
from fastapi import APIRouter, Depends

from ..business import fees, reservations
from . import schemas
from .routes_accounts import Address, Admin, Code, RowId, from_our_pages

router = APIRouter(prefix="/api/v2", tags=["reservations"], dependencies=[Depends(from_our_pages)])


# ---- the buyer. The link's code is sent in the body, never in an address, so it stands in no log.
@router.post("/reservations", response_model=schemas.ReservationLink)
def reserve(body: schemas.ReservationRequest, where: Address):
    return reservations.reserve(body.listing_id, body.phone, body.price_iqd, where)


@router.post("/reservations/open", response_model=schemas.BuyerReservation)
def open_link(body: schemas.ReservationLink, where: Address):
    return reservations.open_link(body.link, where)


@router.post("/reservations/answer", response_model=schemas.BuyerReservation)
def buyer_answers(body: schemas.BuyerAnswer, where: Address):
    return reservations.buyer_answers(body.link, where, body.bought)


# ---- the shop
@router.get("/account/reservations", response_model=schemas.ShopReservations)
def shop_list(code: Code):
    return reservations.shop_list(code)


@router.post("/account/reservations/sold", response_model=schemas.ShopReservations)
def shop_sold(body: schemas.BuyerCode, code: Code):
    return reservations.shop_sold(code, body.code)


@router.post("/account/reservations/{row}/not-sold", response_model=schemas.ShopReservations)
def shop_not_sold(row: RowId, code: Code):
    return reservations.shop_not_sold(code, row)


@router.post("/account/reservations/{row}/reward", response_model=schemas.ShopReservations)
def reward_given(row: RowId, code: Code):
    return reservations.reward_given(code, row)


@router.post("/account/reward", status_code=204)
def set_reward(body: schemas.Reward, code: Code):
    reservations.set_reward(code, body.reward)


# ---- the admin
@router.post("/admin/fees/{row}", response_model=schemas.Sales)
def set_fee(row: RowId, body: schemas.FeeCounts, admin: Admin):
    fees.set_counts(admin, row, body.counts)
    return reservations.overview()


@router.get("/admin/sales", response_model=schemas.Sales)
def sales(_admin: Admin):
    return reservations.overview()


@router.post("/admin/reservations/{row}/settle", response_model=schemas.Sales)
def settle(row: RowId, body: schemas.Decision, admin: Admin):
    reservations.settle(admin, row, body.sold)
    return reservations.overview()


@router.post("/admin/shops/{row}/payments", response_model=schemas.Sales)
def record_payment(row: RowId, body: schemas.PaymentInput, admin: Admin):
    reservations.record_payment(admin, row, body.amount_iqd, body.method, body.received_on, body.receipt_no)
    return reservations.overview()


@router.post("/admin/payments/{row}/undo", response_model=schemas.Sales)
def undo_payment(row: RowId, admin: Admin):
    reservations.undo_payment(admin, row)
    return reservations.overview()
