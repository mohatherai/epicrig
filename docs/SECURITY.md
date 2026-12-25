# Security review

State on 2026-12-26, after the switch to the new site. VERIFIED = tested against the running site or read in the code. INFERRED = judged, not tested.
The site has accounts for shops, private sellers and the admin, photo uploads, and the phone numbers of sellers and of buyers who
reserve. The main risks are a stolen account, a lost disk, and putting it online with development settings.

## Fixed

| Finding | Severity | What was done | Status |
|---|---|---|---|
| No security headers | Medium | Content-Security-Policy without `unsafe-inline`, nosniff, no framing, referrer and permissions policy; HSTS in production | VERIFIED |
| No limit on requests | Medium | 300 API requests a minute per address, then 429 with `Retry-After` (`EPICRIG_RATE_LIMIT`) | VERIFIED |
| A 5 MB request body was read in full | Medium | 413 above 16 KB, also when the size is not stated | VERIFIED |
| Heavy Steam search could keep the database busy for 10 seconds and fail | Medium | Searches in memory; at most 8 words. Slowest of 24 heavy requests, 4 at a time: 0.3 s | VERIFIED |
| Passwords | High | Stored only as Argon2 hashes; wrong tries are limited | VERIFIED |
| Uploaded files | High | Only real JPEG, PNG or WebP pictures up to 5 MB, saved again as new files without their hidden data | VERIFIED |
| One shop reaching another's data | High | Refused as "not found" for every address; tested | VERIFIED |
| Any web page on the local network could call the API | Low | Only this computer, plus addresses named in `.env` | VERIFIED |
| Any `Host` name accepted | Low | Production needs `EPICRIG_ALLOWED_HOSTS` and refuses to start without it | VERIFIED |
| `/docs` open to everybody | Low | Off in production | VERIFIED |
| Loose package versions | Low | Exact versions in `requirements.txt` | VERIFIED |

## Already good

| Checked | Status |
|---|---|
| SQL injection: values are always passed as parameters; search text no longer reaches SQL at all | VERIFIED |
| `.env`, sources, `node_modules`, path tricks such as `../` answer 404 | VERIFIED |
| `.env` was never committed. It holds the database password | VERIFIED |
| Errors never show internal details | VERIFIED |
| Private benchmark scores are not in any answer, and `models/full/` and `data/raw/` are not in git | VERIFIED |

## Still open

| Finding | Severity | What to do | Status |
|---|---|---|---|
| No HTTPS yet | **High** (before going online) | Put a reverse proxy (Caddy, nginx or IIS) in front, and set `EPICRIG_ENV=production` | VERIFIED |
| Installed `anyio` 4.13.0 and `idna` 3.11 have known problems | Medium | `pip install -r requirements.txt`. INFERRED: the site does not use the affected parts | VERIFIED (versions) |
| The rate limit counts per process and per direct address | Medium (online) | Behind a proxy, limit there too, and start uvicorn with `--proxy-headers` for that proxy only; otherwise all visitors share one limit | INFERRED |
| Backups are on the same disk and are made by hand ([BACKUP.md](BACKUP.md)) | **High** | Keep one copy on another disk | VERIFIED |
| Logs have no request number and no rotation | Low | Add when the site is online | VERIFIED |
| Steam pictures load from Steam, so Steam sees the visitor's address | Low | Say so on the page, or store the pictures here if the license allows | VERIFIED |
