"""Request and response shapes. Pydantic rejects wrong types before our code runs."""
from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints

# Limits on what a request may send; unknown names are rejected later with a clear message.
Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
Resolution = Annotated[int, Field(ge=1, le=10000)]
RamGb = Annotated[int, Field(ge=1, le=256)]


class PredictRequest(BaseModel):
    gpu: Name
    cpu: Name
    game: Name
    resolution: Resolution
    setting: Name
    ram_gb: RamGb | None = None     # optional; only used for the rule-based RAM warning


class PredictResponse(BaseModel):
    fps_low: int
    fps_mid: int
    fps_high: int
    likely_low: int | None  # inner band: about half of the results fall here; null for the old model
    likely_high: int | None
    verdict: str            # smooth | playable | borderline | unknown | poor
    verdict_label: str
    warnings: list[str]
    sample_count: int | None        # trusted measurements of this GPU, game and settings; null = unknown
    gpu_sample_count: int | None    # trusted measurements of this GPU in any game
    game_sample_count: int | None   # trusted measurements of this GPU in this game, any settings
    confidence: str                 # low | medium
    estimate_label: str
    model: str                      # old | v2
    ram_warning: str | None
    is_estimate: bool = True


class GameCard(BaseModel):
    game_key: str
    display_name: str
    steam_release_year: int | None
    genre: str | None
    genre_reliable: bool    # false: do not show it
    description: str | None
    age_rating: str | None
    status: str             # ok | no_estimate
    fps_low: int | None     # the FPS and verdict fields are null for no_estimate
    fps_mid: int | None
    fps_high: int | None
    likely_low: int | None
    likely_high: int | None
    verdict: str | None
    verdict_label: str | None
    sample_count: int | None
    game_sample_count: int | None
    confidence: str | None
    estimate_label: str | None
    ram_warning: str | None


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
    gpu: Name
    cpu: Name
    game: Name


class SettingsResponse(BaseModel):
    status: str                      # ok | approximate | no_solution
    resolution: int | None           # these four are null for no_solution
    setting: str | None
    fps_low_estimate: float | None
    middle_fps: float | None
    website_low_fps: int | None      # low end of the website's model at the recommended setting
    pso_point: dict[str, float]      # PSO's continuous answer: resolution, setting, fps_low_estimate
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
