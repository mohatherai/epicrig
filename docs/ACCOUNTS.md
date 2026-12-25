# Accounts, invites, the agreement and laptops

Only the new site (port 8002) has them. Reservation codes and money: [RESERVATIONS.md](RESERVATIONS.md). Not built yet: private sellers and monthly fees.

## First steps, once

1. Make your admin account. The password is typed without being shown:

       python -I scripts/account.py admin

2. Open http://127.0.0.1:8002/login.html and sign in. You land on the admin page.
3. **Settings, the agreement:** read the draft, then publish it. A local lawyer should read it first.
4. **Settings, commission amounts:** only needed for shops that pay a commission. Nothing is filled in.

Somebody forgot a password: `python -I scripts/account.py password`.

## How a shop joins

1. **Invites:** write the shop's name, the owner's WhatsApp number and the plan. The link is shown once; send it yourself.
2. The owner opens `join.html`, fills in the form, reads the agreement, ticks the box and registers. The link is then used up.
3. The shop waits. Compare its details with the person you invited, then press **Activate**. The plan starts on that day.

A link made on 127.0.0.1 opens only on this computer. Real shops can join when the site has a public address with HTTPS.

## A shop's laptops

- An active shop adds, edits, shows and hides laptops on `dashboard.html`. Hidden ones are kept; nothing is deleted.
- Graphics card and processor from our lists get FPS estimates. Any other name is kept as written, without an estimate and never matched to a similar one.
- Visitors see `shops.html`, `shop.html?shop=name` and `laptop.html?id=5`. Strength = games whose low end reaches 30 FPS, at 720p Low on the shop's page.
- **Photos:** JPEG, PNG or WebP by what is inside the file; at most 5 MB, 25 megapixels and 8 for each laptop. We draw every photo again as WebP under a random name, so
  hidden code and the place where it was taken are gone. Photos of a hidden laptop are shown only to its shop.
- **Where they are:** the folder `media/` (or `EPICRIG_MEDIA_FOLDER`); the database holds the paths. It is not in git: back it up together with the database.

## Ending an agreement

- The shop (`dashboard.html`) or the admin (`admin.html`) gives notice. The agreement ends 15 days later (`shop.rules.ending_notice_days`).
- Until then nothing changes. From that moment the shop's page and its laptops are hidden by themselves; no program has to run on that day.
- The plan stops on the same day. What was owed before stays owed and is shown to both sides.
- Notice cannot be taken back in the site. Blocking a shop still works at once.

## Rules in the code

| Rule | Where |
|---|---|
| Passwords: argon2id hash, at least 12 characters | `business/passwords.py` |
| Sign-in lasts 12 hours; only the hash of the cookie's code is stored; scripts cannot read the cookie | `business/accounts.py`, `presentation/routes_accounts.py` |
| 5 wrong tries for a number from one address, 20 for an address, 50 for a number, then 15 minutes of waiting. A restart forgets them | `business/accounts.py` |
| Invite: one use, 7 days (`shop.rules.invite_days`), only its hash stored, same message for every bad link | `data/invite_queries.py` |
| No commission invite without amounts, no invite without a published agreement | `business/shop_joining.py` |
| Plan and amounts are copied into the invite and the agreement; a later change of the settings never touches them | `data/invite_queries.py` |
| Agreements and their texts can only be added; the database refuses changes | `database/account_schema.sql` |
| The shop always comes from the sign-in, never from the request; every statement on a laptop names the shop, and another shop's laptop is "not found" | `business/shop_laptops.py`, `data/laptop_queries.py` |
| A photo is checked and drawn again | `business/photos.py` |
| Changes only from our own pages (Origin header) | `presentation/routes_accounts.py` |

Tables: `shop.sessions`, `shop.invites`, `shop.terms`, `shop.agreements`, `shop.endings`, `shop.listings`, `shop.listing_photos`; every decision of the admin also leaves a line in `shop.audit_log`.

## Addresses (`/api/v2`)

| Address | Who |
|---|---|
| `POST /account/sign-in`, `/account/sign-out`, `/account/password`, `GET /account/me` | Everyone with an account |
| `POST /account/end-agreement` | A shop |
| `GET` and `POST /account/laptops`; `POST /account/laptops/{id}`, `/{id}/show`, `/{id}/hide`, `/{id}/photos`, `/{id}/photos/{photo}/first`, `/{id}/photos/{photo}/remove` | An active shop, only its own laptops |
| `GET /media/listings/{id}/{file}` (outside `/api/v2`) | Everyone, for visible laptops |
| `POST /invites/open`, `/invites/accept` | Whoever holds the link |
| `GET /admin/overview`, `/admin/settings`; `POST /admin/invites`, `/admin/invites/{id}/cancel`, `/admin/shops/{id}/activate`, `/admin/shops/{id}/block`, `/admin/shops/{id}/end-agreement`, `/admin/settings/commission`, `/admin/settings/terms` | The admin |

## Not there yet

- A shop accepting a new agreement or another plan: until then it stays on the one it accepted.
- A shop that ended cannot join again with the same number.
- Behind a proxy, the limits on tries need the visitor's real address; set that up together with the hosting.
