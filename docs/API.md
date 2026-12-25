# EpicRig API v1

Base address: `http://localhost:8000/api/v1`. JSON in and out. No key or login.
Every example below is a real response from the running server, captured by a script; long lists are cut to their first items.
The same shapes can be explored at `/docs` (OpenAPI schema at `/openapi.json`); both are off in production.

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
| `GET /requirements` | Search about 155,000 Steam games and compare a computer with their store-page requirements. **Not an FPS prediction** |
| `/full/...` | Every measured game and card, with a confidence level. **Off by default**, see "Full coverage" |

Names sent to `/predict` and `/settings` must be exact `name` / `game_key` values from the search and games endpoints.

## Full coverage (off by default)

These routes exist only when the server runs with `EPICRIG_FULL_MODEL=on`; otherwise they answer `404`. They use their own
names, so take the names from these lists, not from `/gpus` and `/games`.

| Method and path | What it gives |
|---|---|
| `GET /full/games?q=&limit=` | Measured games |
| `GET /full/gpus?q=&limit=`, `GET /full/cpus?q=&limit=` | Search graphics cards and processors |
| `GET /full/steam-games?q=&limit=` | Other Steam games: `steam_appid`, `name`, `steam_release_year`. They only get a low-confidence estimate |
| `POST /full/predict` | `gpu`, `cpu`, `resolution` (720, 1080, 1440, 2160), `setting` (low, med, high, max), and `game` or `steam_appid`. All measured games when both are left out |

Always show `label`, `confidence_label` and `reason`. What each `confidence` contains:

| `confidence` | `fps_low`, `fps_high` | `fps_likely` | Show as |
|---|---|---|---|
| `high` | yes | yes | Range and the likely FPS |
| `medium` | yes | `null` | Range, marked as an estimate |
| `low` | yes | `null` | Range, marked as a rough guess |
| `none` | `null` | `null` | The `reason`, no number |

`tests_of_card_in_game`, `tests_of_card` and `tests_of_game` count independent videos.

The site's own pages use `GET /full/site/options` and `POST /full/site/predict`, which accept the site's names as well as the
names above. With the flag on, `GET /options` also has `"full_model": true`; with the flag off that field does not exist.

## Game details

`steam_release_year`, `genre`, `age_rating` and `description` can each be `null`. They come from a Steam data set for the
7 games it could be linked to. `steam_release_year` is the year the game appeared **on Steam**, which can be later than its
first release: label it "On Steam". `genre` comes with `genre_reliable: false` and should not be shown: it is "Action"
for every game that has one. `age_rating` is filled only where Steam states a minimum age. There are no descriptions.
Changes to the contract are listed in [CHANGELOG.md](../CHANGELOG.md).

## A result

| Field | Meaning |
|---|---|
| `fps_low`, `fps_mid`, `fps_high` | Estimated full range: about 8 in 10 results fall inside. Show the range, not only the middle. |
| `likely_low`, `likely_high` | The "most likely" band inside it: about half of the results. Tested on dedicated cards; **not confirmed for integrated graphics** (only 5 chips to test on). `null` when `model` is `old`. Show it together with the full range |
| `verdict` | `smooth` (low end 60+), `playable` (30+), `borderline` (20+), `unknown`, `poor` |
| `verdict_label` | Text for the verdict |
| `confidence` | `low` or `medium`. Never higher: nothing has been checked on a real laptop. |
| `sample_count` | Trusted measurements for this card, game, resolution and setting. `0` = none; `null` = database unavailable. |
| `gpu_sample_count` | Trusted measurements for this card, any game |
| `game_sample_count` | Trusted measurements for this card in this game, any resolution and setting. The page says "Measured data" only when this is above 0 |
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

## Requirements check

`GET /requirements` compares a graphics card, processor and RAM with the ones named on a game's Steam page.
It never returns an FPS number. Always show `label` with the answers.

| Parameter | Meaning |
|---|---|
| `gpu`, `cpu` | Exact names from the search endpoints. Send both, or neither (then you get a plain list and `status` is `null`) |
| `ram_gb` | 1-256. Without it a game that states a RAM minimum can only be `below` or `cannot_tell` |
| `q` | Words that must all be in the name (the first 8 count) |
| `status` | `recommended`, `minimum`, `below` or `cannot_tell`; needs `gpu` and `cpu` |
| `year_from`, `year_to` | Year on Steam |
| `measured` | `true` = only games that `/predict` can also estimate; their key is in `measured_game_key` |
| `sort` | `popular` (most Steam reviews, default), `newest`, `name` |
| `page`, `page_size` | From 1; `page_size` 1-50, default 24. The answer has `total` and `pages` |

| `status` | Rule |
|---|---|
| `below` | At least one part is below the stated minimum |
| `cannot_tell` | Nothing is below, but at least one part cannot be compared: the page names no model ("2 GHz", "DirectX 9 card"), or we have no score for your part |
| `minimum` | All three reach the minimum |
| `recommended` | All three also reach the recommended level |

Items that are not games (add-ons, demos, prologues, bundles, soundtracks, tools, films) are hidden by a rule of thumb, because our
Steam data has no type field: the name, Steam's genre, no achievements, or "Parent - Something" from the company of a game that sells DLC.
It is not perfect: in a random sample of 100 remaining items about 8 were still add-ons, and a few real games may be hidden.

`tier` is `light`, `medium_or_heavier` or `null`: how demanding the game itself is, not whether it suits the computer. Always show
`tier_label` ("Estimated from requirements, not measured") with it, and treat it as low confidence. It comes mostly from the RAM the
page asks for, and was right for 12 of 15 measured games when each was left out. It is `null` for games `/predict` can estimate, when
the page names no graphics card or RAM, and outside the range of requirements we could test. There is no FPS number for these games:
that model failed our test (`docs/EVALUATION_PLAN.md`).

In `parts`, `minimum_ok` and `recommended_ok` are `true`, `false` or `null` (cannot tell). When a page names several
models, reaching the weakest one is enough. A part within 5% of the named model counts as equal (our choice).
The benchmark scores behind the comparison are private and are never returned.

**How good is it?** Checked with `scripts/eval_requirement_check.py` on the 7 of our 15 measured games that have a usable
Steam page (graphics card and processor only; the FPS data has no RAM):

- *Reaches the minimum* is reliable: fewer than 1% of those measured results were under 30 FPS on low or medium settings.
- *Below the minimum* is **not** a sign that a game will not run: 94% of those results still reached 30 FPS. Almost all
  had a separate graphics card; built-in graphics gave 31 results, 77% at 30 FPS or more.
- Overall agreement with measured 30 FPS is 71%, worse than always answering "it runs" (98%).
- Against this site's own cautious verdicts (400 random computers, 1080p low) agreement is 86%. Both use the same
  benchmark scores, so this is not independent evidence.

Limits: today's store-page text is compared with FPS measured years ago, and "Counter-Strike: Global Offensive"
carries the requirements of its successor, because Steam replaced the page.

## Errors

All `/api/v1` errors look like `{"error": {"code", "message", "fields"?}}`.

| Status | `code` | When |
|---|---|---|
| 404 | `not_found` | No such path |
| 405 | `method_not_allowed` | The path exists but not for this method; the `Allow` header names the right one |
| 413 | `payload_too_large` | The request body is over 16 KB |
| 422 | `validation_error` | Missing, unknown or out-of-range field; `fields` lists them |
| 422 | `unknown_value` | A GPU, CPU, game or setting that does not exist |
| 429 | `rate_limited` | More than 300 requests in a minute from one address; `Retry-After` says how many seconds to wait |
| 500 | `internal_error` | Unexpected; details stay in the server log |
| 503 | `unavailable` | Best settings or the requirements check cannot be computed right now |

If the database is down, `/predict` and `/games` still answer: sample counts are `null`, `/games` has
`details_available: false` with keys as names, and `/health` says `"database": "unavailable"`.

## Browser access (CORS)

Pages on `localhost` or `127.0.0.1` (any port) may call the API, except in production. For a frontend hosted elsewhere, set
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
      "fps_mid": 35,
      "fps_high": 84,
      "likely_low": 8,
      "likely_high": 56,
      "verdict": "unknown",
      "verdict_label": "Unknown - not enough data",
      "confidence": "low",
      "sample_count": 0,
      "gpu_sample_count": 0,
      "game_sample_count": 0,
      "label": "Estimate, not measured",
      "model": "v2",
      "flags": {
        "estimate": true,
        "low_confidence": false,
        "ram_warning": true
      },
      "note": "Estimate, not measured. Expect about 6 to 84 FPS, most likely 8 to 56. We do not have enough data to say whether it runs well. Your RAM is below this game's stated minimum.",
      "details": [
        "This is an estimate from similar devices, not a measurement.",
        "We have no trusted measurements for this graphics card: the range is widened.",
        "Our data has no measurements with this laptop processor; it is rated by a processor benchmark score and the range is widened.",
        "Integrated graphics are underrepresented in our data, so the estimate is less certain.",
        "Integrated graphics share the computer's memory; real FPS depends on RAM size and channels, which our data does not contain.",
        "The most likely band is not confirmed for built-in graphics: we could test it on only 5 chips."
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
      "fps_low": 92,
      "fps_mid": 190,
      "fps_high": 310,
      "likely_low": 132,
      "likely_high": 253,
      "verdict": "smooth",
      "verdict_label": "Smooth (60+ FPS expected)",
      "confidence": "low",
      "sample_count": 643,
      "gpu_sample_count": 28835,
      "game_sample_count": 9467,
      "label": "Estimate, not measured",
      "model": "v2",
      "flags": {
        "estimate": true,
        "low_confidence": true,
        "ram_warning": false
      },
      "note": "Estimate, not measured. Expect about 92 to 310 FPS, most likely 132 to 253. Likely smooth.",
      "details": [
        "This is an estimate from similar devices, not a measurement.",
        "This graphics card was sold in versions with different memory or clocks: the range is widened."
      ],
      "ram_note": null
    },
    {
      "game_key": "leagueOfLegends",
      "game_name": "League of Legends",
      "fps_low": 83,
      "fps_mid": 152,
      "fps_high": 318,
      "likely_low": 106,
      "likely_high": 220,
      "verdict": "smooth",
      "verdict_label": "Smooth (60+ FPS expected)",
      "confidence": "low",
      "sample_count": 33,
      "gpu_sample_count": 28835,
      "game_sample_count": 1300,
      "label": "Estimate, not measured",
      "model": "v2",
      "flags": {
        "estimate": true,
        "low_confidence": true,
        "ram_warning": false
      },
      "note": "Estimate, not measured. Expect about 83 to 318 FPS, most likely 106 to 220. Likely smooth.",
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
  "website_low_fps": 59,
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

### Requirements check

```http
GET /api/v1/requirements?gpu=NVIDIA%20GeForce%20MX130&cpu=Intel%20Core%20i5-8250U&ram_gb=8&q=stellaris&page_size=1
```

Response `200`:

```json
{
  "label": "Requirements check, not an FPS prediction",
  "total": 2,
  "page": 1,
  "page_size": 1,
  "pages": 2,
  "items": [
    {
      "steam_appid": 281990,
      "name": "Stellaris",
      "steam_release_year": 2016,
      "measured_game_key": null,
      "status": "minimum",
      "status_label": "Meets minimum",
      "reason": "Reaches the minimum. Below the recommended level: graphics card.",
      "tier": "light",
      "tier_label": "Estimated from requirements, not measured",
      "parts": [
        {
          "part": "gpu",
          "yours": "NVIDIA GeForce MX130",
          "minimum": "Intel HD 4600",
          "recommended": "GeForce GTX 560 Ti",
          "minimum_ok": true,
          "recommended_ok": false
        },
        {
          "part": "cpu",
          "yours": "Intel Core i5-8250U",
          "minimum": "Intel Core i3 530",
          "recommended": "Intel Core i5-3570K",
          "minimum_ok": true,
          "recommended_ok": true
        },
        {
          "part": "ram",
          "yours": "8 GB",
          "minimum": "4 GB",
          "recommended": "4 GB",
          "minimum_ok": true,
          "recommended_ok": true
        }
      ]
    }
  ]
}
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
