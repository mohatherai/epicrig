"""Request and response shapes. Pydantic rejects wrong types before our code runs."""
from pydantic import BaseModel


class PredictRequest(BaseModel):
    gpu: str
    cpu: str
    game: str
    resolution: int
    setting: str


class PredictResponse(BaseModel):
    fps_low: int
    fps_mid: int
    fps_high: int
    verdict: str            # smooth | playable | borderline | poor
    verdict_label: str
    warnings: list[str]
    is_estimate: bool = True


class GameCard(BaseModel):
    game_key: str
    display_name: str
    release_year: int | None
    genre: str | None
    description: str | None
    age_rating: str | None
    status: str             # ok | no_estimate
    fps_low: int | None     # the FPS and verdict fields are null for no_estimate
    fps_mid: int | None
    fps_high: int | None
    verdict: str | None
    verdict_label: str | None


class CatalogResponse(BaseModel):
    cards: list[GameCard]
    warnings: list[str]     # shared by all cards, each one listed once


class Options(BaseModel):
    gpus: list[str]
    cpus: list[str]
    games: list[str]
    resolutions: list[int]
    settings: list[str]


class SettingsRequest(BaseModel):
    gpu: str
    cpu: str
    game: str


class SettingsResponse(BaseModel):
    status: str                      # ok | approximate | no_solution
    resolution: int | None           # these four are null for no_solution
    setting: str | None
    guaranteed_fps: float | None
    middle_fps: float | None
    website_low_fps: int | None      # low end of the website's model at the recommended setting
    pso_point: dict[str, float]      # PSO's continuous answer: resolution, setting, guaranteed_fps
    fits_agreeing: int
    fits_total: int
    notes: list[str]
    is_estimate: bool = True


class OptionRow(BaseModel):          # one menu option, for display only
    resolution: int
    setting: str
    equation_low_fps: float
    equation_ok: bool
    website_low_fps: int
    website_ok: bool
