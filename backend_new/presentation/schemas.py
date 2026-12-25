"""The shape of every request and answer. Wrong types are refused before our code runs."""
from datetime import date, datetime
from typing import Annotated, Literal

from fastapi import Query
from pydantic import BaseModel, ConfigDict, Field, StringConstraints

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
Search = Annotated[str, Query(max_length=100)]
Resolution = Literal[720, 1080, 1440, 2160]
Setting = Literal["low", "med", "high", "max"]
Confidence = Literal["high", "medium", "low", "none"]
Verdict = Literal["smooth", "playable", "borderline", "unknown", "poor"]


# ---- lists
class Health(BaseModel):
    status: Literal["ok", "unavailable"]
    database: Literal["ok", "unavailable"]


class Options(BaseModel):
    resolutions: list[int]
    settings: list[str]


class Names(BaseModel):
    total: int
    items: list[str]


class Game(BaseModel):
    key: str
    name: str
    steam_appid: int | None
    year: int | None                 # the year on Steam, not always the first release
    min_ram_gb: float | None         # null = unknown


class Games(BaseModel):
    count: int
    games: list[Game]


# ---- FPS
class FpsRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    gpu: Name
    cpu: Name
    resolution: Resolution
    setting: Setting
    game: Name | None = None         # a game key; leave out for every game
    ram_gb: Annotated[int, Field(ge=1, le=256)] | None = None


class FpsResult(BaseModel):
    game_key: str
    game_name: str
    confidence: Confidence           # always show it
    fps_low: int | None              # null only when confidence is none
    fps_high: int | None
    fps_likely: int | None           # only for high confidence
    verdict: Verdict | None
    tests_of_card_in_game: int       # independent videos
    tests_of_card: int
    details: list[str]               # what to know about this answer, or why there is none
    ram_note: str | None


class FpsAnswer(BaseModel):
    label: str                       # always show it
    count: int
    results: list[FpsResult]


# ---- store page requirements
class RequirementPart(BaseModel):
    part: Literal["gpu", "cpu", "ram"]
    yours: str | None
    minimum: str | None              # null = the store page names nothing we can compare
    recommended: str | None
    minimum_ok: bool | None          # null = cannot tell
    recommended_ok: bool | None


class RequirementGame(BaseModel):
    steam_appid: int
    name: str
    steam_release_year: int | None
    fps_game_key: str | None         # set when this game also has an FPS estimate
    status: Literal["recommended", "minimum", "below", "cannot_tell"] | None     # null when no computer was given
    status_label: str | None
    reason: str | None
    tier: Literal["light", "medium_or_heavier"] | None
    tier_label: str | None           # show it with the tier
    parts: list[RequirementPart]


class RequirementPage(BaseModel):
    label: str                       # always show it
    total: int
    page: int
    page_size: int
    pages: int
    items: list[RequirementGame]


# ---- shops
class ShopCard(BaseModel):
    slug: str
    name: str
    city: str
    logo_path: str | None


class PrivateSeller(BaseModel):
    name: str
    city: str | None
    whatsapp: str | None             # only on the laptop's own page, not in the list


class Listing(BaseModel):
    listing_id: int
    device_type: Literal["laptop", "pc", "mini_pc"]
    condition: Literal["new", "used"]
    title: str
    brand: str | None
    model: str | None
    gpu_name: str
    cpu_name: str
    gpu_power_w: int | None
    ram_gb: int
    ram_type: str | None
    ram_sticks: int | None
    storage_gb: int | None
    storage_type: str | None
    screen_inches: float | None
    screen_resolution: str | None
    refresh_hz: int | None
    battery_wh: float | None
    weight_kg: float | None
    os: str | None
    description: str | None
    warranty_months: int | None
    price_iqd: int
    price_updated_at: datetime
    quantity: int
    games_at_30: int | None          # games whose low end reaches 30 FPS at 720p Low; null = no estimate
    games_estimated: int
    shop_slug: str | None            # null = a private seller
    shop_name: str | None
    seller: PrivateSeller | None     # null = a shop
    featured: bool
    photos: list[str]


class Shop(ShopCard):
    owner_name: str
    address: str | None
    phone: str | None
    whatsapp: str
    buyer_reward: str | None         # what the shop gives a buyer who confirms
    listings: list[Listing]


class ListingFps(BaseModel):
    label: str
    note: str | None                 # why there is no estimate
    games_at_30: int | None          # games whose low end reaches 30 FPS
    games_estimated: int
    results: list[FpsResult]


# ---- accounts, invites and the admin
class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


Phone = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=30)]
Password = Annotated[str, StringConstraints(min_length=1, max_length=128)]           # the least length is a rule of business/passwords.py
SecretCode = Annotated[str, StringConstraints(min_length=20, max_length=100)]
Money = Annotated[int, Field(gt=0, le=1_000_000_000)]
LongText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=20_000)]
Plan = Literal["subscription", "commission"]


class SignIn(Strict):
    phone: Phone
    password: Password


class NewPassword(Strict):
    current: Password
    new: Password


class Sure(Strict):
    sure: Literal[True]              # a second, deliberate step


class Band(BaseModel):
    min_price_iqd: int
    max_price_iqd: int | None        # null = every higher price
    commission_iqd: int


class PlanAmounts(BaseModel):
    plan: Plan
    monthly_fee_iqd: int | None      # only for a subscription
    commission_bands: list[Band] | None


class Ending(BaseModel):
    ends_at: datetime | None         # null = no notice was given
    ended_by: Literal["shop", "epicrig"] | None
    ended: bool
    owed_iqd: int                    # stays owed after the end


class MyShop(PlanAmounts, Ending):
    slug: str
    name: str
    owner_name: str
    city: str
    address: str | None
    phone: str | None
    whatsapp: str
    status: Literal["waiting", "active", "blocked"]
    terms_version: int
    accepted_at: datetime
    buyer_reward: str | None
    text_en: str
    text_ar: str


class Seller(BaseModel):
    city: str | None
    status: Literal["waiting", "active", "blocked"]
    phone_code: str | None           # the seller tells it to the admin on WhatsApp; null once the phone is checked
    listing_limit: int
    listing_days: int
    featured_price_iqd: int | None   # null = not decided, nobody can ask
    featured_days: int | None


class Me(BaseModel):
    name: str
    phone: str
    is_admin: bool
    shop: MyShop | None
    seller: Seller | None            # a person without a shop who is not the admin
    notice_days: int


class InviteCode(Strict):
    code: SecretCode


class Terms(BaseModel):
    version: int
    text_en: str
    text_ar: str
    valid_from: datetime


class OpenInvite(PlanAmounts):
    shop_name: str
    whatsapp: str
    expires_at: datetime
    terms: Terms


class Registration(Strict):
    code: SecretCode
    shop_name: Name
    owner_name: Name
    city: Name
    address: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)] | None = None
    password: Password
    terms_version: int
    language: Literal["en", "ar"]
    accepted: Literal[True]          # the box must be ticked


class InviteRequest(Strict):
    shop_name: Name
    whatsapp: Phone
    plan: Plan
    monthly_fee_iqd: Money | None = None


class NewInvite(BaseModel):
    invite_id: int
    code: str                        # shown once: only its hash is stored
    whatsapp: str
    expires_at: datetime


class InviteRow(PlanAmounts):
    invite_id: int
    shop_name: str
    whatsapp: str
    created_at: datetime
    expires_at: datetime
    status: Literal["open", "used", "cancelled", "expired"]


class ShopRow(PlanAmounts, Ending):
    shop_id: int
    slug: str
    name: str
    invited_name: str                # what the admin wrote on the invite, to compare
    owner_name: str
    city: str
    address: str | None
    phone: str | None
    whatsapp: str
    status: Literal["waiting", "active", "blocked"]
    created_at: datetime
    buyer_reward: str | None
    terms_version: int
    accepted_at: datetime


class Overview(BaseModel):
    shops: list[ShopRow]
    invites: list[InviteRow]
    notice_days: int


class BandInput(Strict):
    max_price_iqd: Money | None      # null only in the last row
    commission_iqd: Money


class CommissionSettings(Strict):
    bands: Annotated[list[BandInput], Field(min_length=1, max_length=30)]


class TermsText(Strict):
    text_en: LongText
    text_ar: LongText


class Settings(BaseModel):
    commission_bands: list[Band]     # empty = not decided yet
    terms: Terms | None              # null = not published yet
    draft: TermsText | None


# ---- a shop's own laptops
Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]


class LaptopInput(Strict):
    title: Name
    condition: Literal["new", "used"]
    gpu_name: Name                   # a name from /gpus and /cpus gets an estimate; any other name is allowed without one
    cpu_name: Name
    ram_gb: Annotated[int, Field(ge=1, le=256)]
    storage_gb: Annotated[int, Field(ge=1, le=100_000)] | None = None
    storage_type: Literal["ssd", "hdd", "both"] | None = None
    screen_inches: Annotated[float, Field(ge=5, le=30)] | None = None
    screen_resolution: Annotated[str, StringConstraints(pattern=r"^[0-9]{3,4}x[0-9]{3,4}$")] | None = None
    refresh_hz: Annotated[int, Field(ge=24, le=1000)] | None = None
    warranty_months: Annotated[int, Field(ge=0, le=120)] | None = None
    description: Text | None = None
    price_iqd: Money


class Photo(BaseModel):
    photo_id: int
    file_path: str                   # shown at /media/<file_path>


class Featured(BaseModel):
    price_iqd: int
    days: int
    ends_on: date | None             # null = asked for, not paid yet


class OwnLaptop(BaseModel):
    listing_id: int
    title: str
    condition: Literal["new", "used"]
    gpu_name: str
    cpu_name: str
    ram_gb: int
    storage_gb: int | None
    storage_type: str | None
    screen_inches: float | None
    screen_resolution: str | None
    refresh_hz: int | None
    warranty_months: int | None
    description: str | None
    price_iqd: int
    status: Literal["draft", "waiting", "active", "rejected", "hidden", "sold", "expired"]
    reject_reason: str | None
    expires_on: date | None          # only a private seller's
    featured: Featured | None
    has_estimate: bool
    photos: list[Photo]


# ---- reservations, sales and money
RowNumber = Annotated[int, Field(ge=1, le=2**31 - 1)]
ReservationState = Literal["open", "wait_buyer", "wait_shop", "sold", "not_sold", "dispute", "cancelled", "expired"]


class ReservationRequest(Strict):
    listing_id: RowNumber
    phone: Phone
    price_iqd: Money                 # the price the buyer saw


class ReservationLink(Strict):
    link: SecretCode                 # private: shown once, only its hash is stored


class BuyerAnswer(ReservationLink):
    bought: bool


class Reserved(BaseModel):
    title: str
    price_iqd: int                   # copied when it was reserved
    state: ReservationState
    created_at: datetime
    expires_at: datetime


class BuyerReservation(Reserved):
    code: str
    listing_id: int
    listed: bool                     # its page can still be opened
    shop_name: str
    shop_slug: str
    city: str
    address: str | None
    whatsapp: str
    can_say_bought: bool
    buyer_reward: str | None
    reward_given: bool


class ShopReservation(Reserved):
    reservation_id: int
    buyer_phone: str | None          # removed after some months
    commission_iqd: int
    buyer_reward: str | None         # as it was when the code was made
    reward_given: bool


class Balance(BaseModel):
    charged_iqd: int
    paid_iqd: int
    owed_iqd: int


class Fee(Balance):
    """One month of a subscription."""
    charge_id: int
    due_on: date
    last_day: date                   # after it the shop's laptops are hidden
    state: Literal["paid", "due", "late", "cancelled"]


class ShopFee(Fee):
    shop_name: str
    whatsapp: str


class ShopReservations(Balance):
    plan: Plan
    fees: list[Fee]
    reservations: list[ShopReservation]


class BuyerCode(Strict):
    code: Annotated[str, StringConstraints(strip_whitespace=True, min_length=7, max_length=20)]


class AdminReservation(ShopReservation):
    code: str
    shop_name: str
    shop_answer: Literal["sold", "not_sold"] | None
    buyer_answer: Literal["bought", "not_bought"] | None
    settled: bool                    # by the admin
    needs_decision: bool


class ShopBalance(Balance):
    shop_id: int
    name: str
    whatsapp: str
    plan: Plan
    monthly_fee_iqd: int | None
    open: int
    sales: int


class Totals(Balance):
    open: int
    sales: int


class Payment(BaseModel):
    payment_id: int
    payer: str                       # a shop or a private seller
    kind: Literal["subscription", "commission", "featured", "consignment"]
    period_start: date | None        # the month of a subscription
    code: str | None                 # only for a commission
    amount_iqd: int
    method: str
    received_on: date
    receipt_no: str | None
    is_undo: bool
    undone: bool


class Sales(BaseModel):
    totals: Totals
    shops: list[ShopBalance]
    fees: list[ShopFee]
    reservations: list[AdminReservation]
    payments: list[Payment]


class Decision(Strict):
    sold: bool


class PaidHow(Strict):
    method: Literal["cash", "transfer", "other"]
    received_on: date
    receipt_no: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=60)] | None = None


class PaymentInput(PaidHow):
    amount_iqd: Money


class Reward(Strict):
    reward: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)] | None


class FeeCounts(Strict):
    counts: bool                     # false takes off what is still unpaid


# ---- private sellers
class SellerRegistration(Strict):
    name: Name
    city: Name
    phone: Phone
    password: Password
    agreed: Literal[True]            # visitors see the name, the city and the number


class SellerRow(BaseModel):
    user_id: int
    name: str
    city: str | None
    phone: str
    status: Literal["waiting", "active", "blocked"]
    phone_code: str | None
    created_at: datetime
    active: int


class WaitingLaptop(BaseModel):
    listing_id: int
    title: str
    condition: Literal["new", "used"]
    gpu_name: str
    cpu_name: str
    ram_gb: int
    storage_gb: int | None
    storage_type: str | None
    screen_inches: float | None
    screen_resolution: str | None
    refresh_hz: int | None
    warranty_months: int | None
    description: str | None
    price_iqd: int
    changed_at: datetime             # sent back with the approval
    seller_name: str
    seller_city: str | None
    phone: str
    photos: list[str]


class FeaturedRow(Featured):
    featured_id: int
    asked_at: datetime
    listing_id: int
    title: str
    seller_name: str
    phone: str


class Sellers(BaseModel):
    listing_limit: int
    listing_days: int
    featured_price_iqd: int | None
    featured_days: int | None
    sellers: list[SellerRow]
    waiting: list[WaitingLaptop]
    featured: list[FeaturedRow]


class Approval(Strict):
    changed_at: datetime


class Refusal(Strict):
    reason: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]


class FeaturedSettings(Strict):
    price_iqd: Money
    days: Annotated[int, Field(ge=1, le=365)]
