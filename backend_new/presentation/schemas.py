"""The shape of every request and answer. Wrong types are refused before our code runs."""
from datetime import datetime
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
    shop_slug: str | None            # null = a private seller
    shop_name: str | None
    photos: list[str]


class Shop(ShopCard):
    owner_name: str
    address: str | None
    phone: str | None
    whatsapp: str
    listings: list[Listing]


class ListingFps(BaseModel):
    label: str
    note: str | None                 # why there is no estimate
    games_at_30: int | None          # games whose low end reaches 30 FPS
    games_estimated: int
    results: list[FpsResult]
