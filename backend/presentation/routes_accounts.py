"""Sign-in, the invite link and the admin's screens (docs/ACCOUNTS.md).

Every change is a POST that must come from our own pages: the browser's Origin header has to name this site."""
from typing import Annotated
from urllib.parse import urlsplit

from fastapi import APIRouter, Depends, Path, Request, Response

from ..business import accounts, shop_ending, shop_joining
from ..business.problems import Problem
from ..config import PRODUCTION
from . import schemas

COOKIE = "epicrig_session"


def from_our_pages(request: Request):
    if request.method == "POST" and urlsplit(request.headers.get("origin", "")).netloc != request.headers.get("host"):
        raise Problem("not_allowed")


def cookie(request: Request):
    return request.cookies.get(COOKIE)


def the_admin(code: Annotated[str | None, Depends(cookie)]):
    return accounts.admin(code)["user_id"]


def address(request: Request):
    return request.client.host if request.client else "unknown"


Code, Admin, Address = Annotated[str | None, Depends(cookie)], Annotated[int, Depends(the_admin)], Annotated[str, Depends(address)]
RowId = Annotated[int, Path(ge=1, le=2**31 - 1)]
router = APIRouter(prefix="/api/v2", tags=["accounts"], dependencies=[Depends(from_our_pages)])


def remember(response, code):
    # HttpOnly: no script can read it. Secure: only over HTTPS on the public site; on this computer there is no HTTPS.
    response.set_cookie(COOKIE, code, max_age=accounts.SESSION_HOURS * 3600, httponly=True, secure=PRODUCTION, samesite="lax")


@router.get("/account/me", response_model=schemas.Me)
def me(code: Code):
    return accounts.me(code)


@router.post("/account/sign-in", response_model=schemas.Me)
def sign_in(body: schemas.SignIn, old: Code, where: Address, response: Response):
    code = accounts.sign_in(body.phone, body.password, where)
    accounts.sign_out(old)
    remember(response, code)
    return accounts.me(code)


@router.post("/account/sign-out", status_code=204)
def sign_out(code: Code, response: Response):
    accounts.sign_out(code)
    response.delete_cookie(COOKIE, httponly=True, secure=PRODUCTION, samesite="lax")


@router.post("/account/password", status_code=204)
def change_password(body: schemas.NewPassword, code: Code):
    accounts.change_password(code, body.current, body.new)


@router.post("/account/end-agreement", status_code=204)
def end_agreement(_body: schemas.Sure, code: Code):
    shop_ending.by_shop(code)


# ---- the invite link. Its code is sent in the body, never in an address, so it stands in no log.
@router.post("/invites/open", response_model=schemas.OpenInvite)
def open_invite(body: schemas.InviteCode, where: Address):
    return shop_joining.open_invite(body.code, where)


@router.post("/invites/accept", response_model=schemas.Me)
def accept_invite(body: schemas.Registration, where: Address, response: Response):
    shop = {"name": body.shop_name, "city": body.city, "address": body.address}
    code = shop_joining.register(body.code, where, body.owner_name, shop, body.password, body.terms_version, body.language)
    remember(response, code)
    return accounts.me(code)


# ---- the admin
@router.get("/admin/overview", response_model=schemas.Overview)
def overview(_admin: Admin):
    return shop_joining.overview()


@router.post("/admin/invites", response_model=schemas.NewInvite)
def make_invite(body: schemas.InviteRequest, admin: Admin):
    return shop_joining.invite(admin, body.shop_name, body.whatsapp, body.plan, body.monthly_fee_iqd)


@router.post("/admin/invites/{row}/cancel", status_code=204)
def cancel_invite(row: RowId, admin: Admin):
    shop_joining.cancel_invite(admin, row)


@router.post("/admin/shops/{row}/activate", status_code=204)
def activate(row: RowId, admin: Admin):
    shop_joining.activate(admin, row)


@router.post("/admin/shops/{row}/block", status_code=204)
def block(row: RowId, admin: Admin):
    shop_joining.block(admin, row)


@router.post("/admin/shops/{row}/end-agreement", status_code=204)
def end_shop_agreement(row: RowId, _body: schemas.Sure, admin: Admin):
    shop_ending.by_admin(admin, row)


@router.get("/admin/settings", response_model=schemas.Settings)
def settings(_admin: Admin):
    return shop_joining.settings()


@router.post("/admin/settings/commission", response_model=schemas.Settings)
def set_commission(body: schemas.CommissionSettings, admin: Admin):
    shop_joining.set_commission(admin, [(band.max_price_iqd, band.commission_iqd) for band in body.bands])
    return shop_joining.settings()


@router.post("/admin/settings/terms", response_model=schemas.Settings)
def publish_terms(body: schemas.TermsText, admin: Admin):
    shop_joining.publish_terms(admin, body.text_en, body.text_ar)
    return shop_joining.settings()
