# EpicRig API v1

Base address: `http://localhost:8000/api/v1`. JSON in and out. No key or login.
Every example below is a real response from the running server, captured by a script; long lists are cut to their first items.
The same shapes can be explored at `/docs` (OpenAPI schema at `/openapi.json`).

**Stability.** Inside `/api/v1` fields are only added, never renamed or removed (renames made before the first
outside client are in [CHANGELOG.md](../CHANGELOG.md)). Ignore fields you do not know.
A breaking change would go to `/api/v2`. The routes without `/v1` are older and are not part of this contract.

## Endpoints

| Method and path | What it gives |
|---|---|
| `GET /health` | Server, model in use, database state |
| `GET /options` | Allowed resolutions and settings |
| `GET /games` | The games that can be estimated |
| `GET /gpus?q=&limit=` | Search graphics cards (every word must match; `limit` 1-1000, default 20) |
| `GET /cpus?q=&limit=` | Search processors |
| `POST /predict` | FPS ranges for one game, or for all games when `game` is left out |
| `POST /settings` | Best picture settings that keep 30 FPS, for one game |
| `POST /settings/options` | All 12 settings for one game, best picture first |

Names sent to `/predict` and `/settings` must be exact `name` / `game_key` values from the search and games endpoints.

## Game details

`steam_release_year`, `genre`, `age_rating` and `description` can each be `null`. They come from a Steam data set for the
7 games it could be linked to. `steam_release_year` is the year the game appeared **on Steam**, which can be later than its
first release: label it "On Steam". `genre` comes with `genre_reliable: false` and should not be shown: it is "Action"
for every game that has one. `age_rating` is filled only where Steam states a minimum age. There are no descriptions.
Changes to the contract are listed in [CHANGELOG.md](../CHANGELOG.md).

## A result

| Field | Meaning |
|---|---|
| `fps_low`, `fps_mid`, `fps_high` | Estimated FPS range. Show the range, not only the middle. |
| `verdict` | `smooth` (low end 60+), `playable` (30+), `borderline` (20+), `unknown`, `poor` |
| `verdict_label` | Text for the verdict |
| `confidence` | `low` or `medium`. Never higher: nothing has been checked on a real laptop. |
| `sample_count` | Trusted measurements for this card, game, resolution and setting. `0` = none; `null` = database unavailable. |
| `gpu_sample_count` | Trusted measurements for this card, any game |
| `label` | `Estimate, not measured` or `Estimate` |
| `flags.estimate` | Always `true` |
| `flags.low_confidence` | The card was sold in variants with other memory or clocks |
| `flags.ram_warning` | `ram_gb` is below the game's store-page minimum. **A rule, not a measured effect**; the FPS range does not change. |
| `note` | Plain-language sentence, ready to show |
| `details`, `ram_note` | Longer warnings; the RAM sentence or `null` |
| `model` | `v2`, or `old` when the hardware has no benchmark score (also when `EPICRIG_MODEL=old`) |

`unknown` means: integrated graphics, or no trusted measurements of the card, the low end is under 20 FPS but the high end is not.
`poor` is then used only when the whole range is below 20. Do not show `unknown` as "not playable".

`/predict` results are sorted by verdict (`smooth`, `playable`, `borderline`, `unknown`, `poor`), then by `fps_low`, highest first.

## Best settings fields

`status` is `ok`, `approximate` or `no_solution`; `resolution`, `setting` and the FPS numbers are `null` for `no_solution`.
`fps_low_estimate` is the low estimate of the second, simpler settings model (not a guarantee). `website_low_fps` is
the low end that `/predict` gives for the same choice. `pso_point` is diagnostic; do not build on it.

## Errors

All `/api/v1` errors look like `{"error": {"code", "message", "fields"?}}`.

| Status | `code` | When |
|---|---|---|
| 404 | `not_found` | No such path |
| 405 | `method_not_allowed` | The path exists but not for this method; the `Allow` header names the right one |
| 422 | `validation_error` | Missing, unknown or out-of-range field; `fields` lists them |
| 422 | `unknown_value` | A GPU, CPU, game or setting that does not exist |
| 500 | `internal_error` | Unexpected; details stay in the server log |
| 503 | `unavailable` | Best settings cannot be computed right now |

If the database is down, `/predict` and `/games` still answer: sample counts are `null`, `/games` has
`details_available: false` with keys as names, and `/health` says `"database": "unavailable"`.

## Browser access (CORS)

Pages on `localhost` or `127.0.0.1` (any port) may call the API. For a frontend hosted elsewhere, set
`EPICRIG_CORS_ORIGINS=https://your.site` in `.env` (comma separated) and restart. Methods: GET and POST.

## Examples

### Health

```http
GET /api/v1/health
```

Response `200`:

```json
{
  "status": "ok",
  "api_version": "1",
  "model": "v2",
  "database": "ok"
}
```

### Options

```http
GET /api/v1/options
```

Response `200`:

```json
{
  "resolutions": [
    720,
    1080,
    1440
  ],
  "settings": [
    "low",
    "med",
    "high",
    "max"
  ]
}
```

### Games

```http
GET /api/v1/games
```

Response `200`:

```json
{
  "details_available": true,
  "count": 15,
  "games": [
    {
      "game_key": "apexLegends",
      "name": "Apex Legends",
      "steam_release_year": 2020,
      "genre": "Action",
      "genre_reliable": false,
      "description": null,
      "age_rating": null,
      "min_ram_gb": 6.0
    },
    {
      "game_key": "arkSurvivalEvolved",
      "name": "ARK: Survival Evolved",
      "steam_release_year": 2017,
      "genre": "Action",
      "genre_reliable": false,
      "description": null,
      "age_rating": null,
      "min_ram_gb": 8.0
    }
  ]
}
```

### GPU search

```http
GET /api/v1/gpus?q=hd%20520&limit=5
```

Response `200`:

```json
{
  "total": 2,
  "items": [
    {
      "name": "ATI Radeon HD 4520",
      "integrated": false,
      "low_confidence": false,
      "trusted_samples": 0
    },
    {
      "name": "Intel HD Graphics 520",
      "integrated": true,
      "low_confidence": false,
      "trusted_samples": 0
    }
  ]
}
```

### CPU search

```http
GET /api/v1/cpus?q=6200u
```

Response `200`:

```json
{
  "total": 1,
  "items": [
    {
      "name": "Intel Core i5-6200U",
      "added_laptop_cpu": true
    }
  ]
}
```

### Predict one game (integrated laptop, little RAM)

```http
POST /api/v1/predict
```

Request body:

```json
{
  "gpu": "Intel HD Graphics 520",
  "cpu": "Intel Core i5-6200U",
  "game": "rust",
  "resolution": 720,
  "setting": "low",
  "ram_gb": 8
}
```

Response `200`:

```json
{
  "input": {
    "gpu": "Intel HD Graphics 520",
    "cpu": "Intel Core i5-6200U",
    "resolution": 720,
    "setting": "low",
    "game": "rust",
    "ram_gb": 8
  },
  "count": 1,
  "results": [
    {
      "game_key": "rust",
      "game_name": "Rust",
      "fps_low": 6,
      "fps_mid": 33,
      "fps_high": 78,
      "verdict": "unknown",
      "verdict_label": "Unknown - not enough data",
      "confidence": "low",
      "sample_count": 0,
      "gpu_sample_count": 0,
      "label": "Estimate, not measured",
      "model": "v2",
      "flags": {
        "estimate": true,
        "low_confidence": false,
        "ram_warning": true
      },
      "note": "Estimate, not measured. Expect about 6 to 78 FPS. We do not have enough data to say whether it runs well. Your RAM is below this game's stated minimum.",
      "details": [
        "This is an estimate from similar devices, not a measurement.",
        "We have no trusted measurements for this graphics card: the range is widened.",
        "Our data has no measurements with this laptop processor; it is rated by a processor benchmark score and the range is widened.",
        "Integrated graphics are underrepresented in our data, so the estimate is less certain.",
        "Integrated graphics share the computer's memory; real FPS depends on RAM size and channels, which our data does not contain."
      ],
      "ram_note": "Below the game's minimum RAM (12 GB). This is a rule from its store page, not a measured effect; the FPS range does not account for it."
    }
  ]
}
```

### Predict every game

```http
POST /api/v1/predict
```

Request body:

```json
{
  "gpu": "NVIDIA GeForce GTX 1070 GDDR5X",
  "cpu": "Intel Core i5-6500",
  "resolution": 1080,
  "setting": "high"
}
```

Response `200`:

```json
{
  "input": {
    "gpu": "NVIDIA GeForce GTX 1070 GDDR5X",
    "cpu": "Intel Core i5-6500",
    "resolution": 1080,
    "setting": "high",
    "game": null,
    "ram_gb": null
  },
  "count": 15,
  "results": [
    {
      "game_key": "counterStrikeGlobalOffensive",
      "game_name": "Counter-Strike: Global Offensive",
      "fps_low": 94,
      "fps_mid": 189,
      "fps_high": 306,
      "verdict": "smooth",
      "verdict_label": "Smooth (60+ FPS expected)",
      "confidence": "low",
      "sample_count": 643,
      "gpu_sample_count": 28835,
      "label": "Estimate, not measured",
      "model": "v2",
      "flags": {
        "estimate": true,
        "low_confidence": true,
        "ram_warning": false
      },
      "note": "Estimate, not measured. Expect about 94 to 306 FPS. Likely smooth.",
      "details": [
        "This is an estimate from similar devices, not a measurement.",
        "This graphics card was sold in versions with different memory or clocks: the range is widened."
      ],
      "ram_note": null
    },
    {
      "game_key": "rocketLeague",
      "game_name": "Rocket League",
      "fps_low": 81,
      "fps_mid": 155,
      "fps_high": 280,
      "verdict": "smooth",
      "verdict_label": "Smooth (60+ FPS expected)",
      "confidence": "low",
      "sample_count": 12,
      "gpu_sample_count": 28835,
      "label": "Estimate, not measured",
      "model": "v2",
      "flags": {
        "estimate": true,
        "low_confidence": true,
        "ram_warning": false
      },
      "note": "Estimate, not measured. Expect about 81 to 280 FPS. Likely smooth.",
      "details": [
        "This is an estimate from similar devices, not a measurement.",
        "This graphics card was sold in versions with different memory or clocks: the range is widened."
      ],
      "ram_note": null
    }
  ]
}
```

### Best settings

```http
POST /api/v1/settings
```

Request body:

```json
{
  "gpu": "NVIDIA GeForce RTX 2080 Ti",
  "cpu": "Intel Core i7-8700K",
  "game": "rust"
}
```

Response `200`:

```json
{
  "status": "ok",
  "resolution": 1440,
  "setting": "max",
  "fps_low_estimate": 49.8,
  "middle_fps": 92.9,
  "website_low_fps": 57,
  "pso_point": {
    "resolution": 1440.0,
    "setting": 3.0,
    "fps_low_estimate": 49.79455995327772
  },
  "fits_agreeing": 15,
  "fits_total": 15,
  "notes": [
    "Estimate from a simple model; the effect of settings is weak in our data.",
    "A setting is recommended only if this model and the FPS estimate on this page both put its low end at 30 FPS or more."
  ],
  "is_estimate": true
}
```

### All settings for a game

```http
POST /api/v1/settings/options
```

Request body:

```json
{
  "gpu": "Intel HD Graphics 520",
  "cpu": "Intel Core i5-6200U",
  "game": "rust"
}
```

Response `200`:

```json
[
  {
    "resolution": 720,
    "setting": "low",
    "equation_low_fps": 8.2,
    "equation_ok": false,
    "website_low_fps": 6,
    "website_ok": false
  },
  {
    "resolution": 720,
    "setting": "med",
    "equation_low_fps": 7.3,
    "equation_ok": false,
    "website_low_fps": 6,
    "website_ok": false
  }
]
```

### Unknown name

```http
POST /api/v1/predict
```

Request body:

```json
{
  "gpu": "x",
  "cpu": "Intel Core i5-6200U",
  "resolution": 720,
  "setting": "low"
}
```

Response `422`:

```json
{
  "error": {
    "code": "unknown_value",
    "message": "Unknown GPU: 'x'"
  }
}
```

### Invalid values

```http
POST /api/v1/predict
```

Request body:

```json
{
  "gpu": "Intel HD Graphics 520",
  "cpu": "Intel Core i5-6200U",
  "resolution": 720,
  "setting": "low",
  "ram_gb": 0
}
```

Response `422`:

```json
{
  "error": {
    "code": "validation_error",
    "message": "Some values are missing or not allowed.",
    "fields": [
      {
        "field": "ram_gb",
        "message": "Input should be greater than or equal to 1"
      }
    ]
  }
}
```

### Wrong method

```http
GET /api/v1/predict
```

Response `405` (header `Allow: POST`):

```json
{
  "error": {
    "code": "method_not_allowed",
    "message": "Use POST for this path."
  }
}
```
