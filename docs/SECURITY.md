# Security review

State on 2026-12-23. VERIFIED = tested against the running site or read in the code. INFERRED = judged, not tested.
The site has no accounts, no passwords, no uploads and stores nothing about visitors, so the main risks are the
database account, overload, and putting it online with development settings.

## Fixed

| Finding | Severity | What was done | Status |
|---|---|---|---|
| No security headers | Medium | Content-Security-Policy without `unsafe-inline`, nosniff, no framing, referrer and permissions policy; HSTS in production | VERIFIED |
| No limit on requests | Medium | 300 API requests a minute per address, then 429 with `Retry-After` (`EPICRIG_RATE_LIMIT`) | VERIFIED |
| A 5 MB request body was read in full | Medium | 413 above 16 KB, also when the size is not stated | VERIFIED |
| Heavy Steam search could keep the database busy for 10 seconds and fail | Medium | Searches in memory; at most 8 words. Slowest of 24 heavy requests, 4 at a time: 0.3 s | VERIFIED |
| Any web page on the local network could call the API | Low | Only this computer, plus addresses named in `.env` | VERIFIED |
| Any `Host` name accepted | Low | Production needs `EPICRIG_ALLOWED_HOSTS` and refuses to start without it | VERIFIED |
| `/docs` open to everybody | Low | Off in production | VERIFIED |
| Loose package versions | Low | Exact versions in `requirements.txt` | VERIFIED |

## Already good

| Checked | Status |
|---|---|
| SQL injection: values are always passed as parameters; search text no longer reaches SQL at all | VERIFIED |
| `.env`, sources, `node_modules`, path tricks such as `../` answer 404 | VERIFIED |
| `.env` was never committed, and holds no password (Windows authentication) | VERIFIED |
| Errors never show internal details | VERIFIED |
| Private benchmark scores are not in any answer, and `models/v2/` and `data/raw/` are not in git | VERIFIED |

## Still open

| Finding | Severity | What to do | Status |
|---|---|---|---|
| The site connects as an **administrator** of the whole SQL Server | **High** (before going online) | Run it under its own Windows account that can only read four objects: `sql/setup/readonly_login.sql`. Needs an administrator | VERIFIED |
| No HTTPS yet | **High** (before going online) | Put a reverse proxy (Caddy, nginx or IIS) in front, and set `EPICRIG_ENV=production` | VERIFIED |
| Installed `anyio` 4.13.0, `idna` 3.11, `pillow` 12.2.0 have known problems | Medium | `pip install -r requirements.txt`, best in a virtual environment. INFERRED: the site does not use the affected parts | VERIFIED (versions) |
| The rate limit counts per process and per direct address | Medium (online) | Behind a proxy, limit there too, and start uvicorn with `--proxy-headers` for that proxy only; otherwise all visitors share one limit | INFERRED |
| Backups are on the same disk (first one made on 2026-12-23, `scripts/backup_db.py`) | Medium | Keep one copy on another disk | VERIFIED |
| SQL Server has about 300 MB of memory | Low | Raise its limit if the computer has room | VERIFIED |
| Logs have no request number and no rotation | Low | Add when the site is online | VERIFIED |
| Steam pictures load from Steam, so Steam sees the visitor's address | Low | Say so on the page, or store the pictures here if the license allows | VERIFIED |

A shop feature adds accounts, uploads and money decisions, and with them most of the risk: see [SHOP_DESIGN.md](SHOP_DESIGN.md).
