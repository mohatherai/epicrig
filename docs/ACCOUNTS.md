# Accounts, invites and the agreement

Only the new site (port 8002) has them. Not built yet: listings, private sellers, reservations and money.

## First steps, once

1. Make your admin account. The password is typed without being shown:

       python -I scripts/account.py admin

2. Open http://127.0.0.1:8002/login.html and sign in. You land on the admin page.
3. **Settings, the agreement:** read the draft, decide the point between `[[` and `]]`, then publish. A local lawyer should read it first.
4. **Settings, commission amounts:** only needed for shops that pay a commission. Nothing is filled in.

Somebody forgot a password: `python -I scripts/account.py password`.

## How a shop joins

1. **Invites:** write the shop's name, the owner's WhatsApp number and the plan. The link is shown once; send it yourself.
2. The owner opens `join.html`, fills in the form, reads the agreement, ticks the box and registers. The link is then used up.
3. The shop waits. Compare its details with the person you invited, then press **Activate**. The plan starts on that day.

A link made on 127.0.0.1 opens only on this computer. Real shops can join when the site has a public address with HTTPS.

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
| A shop's page takes the shop from the sign-in, never from the request | `/account/me` |
| Changes only from our own pages (Origin header) | `presentation/routes_accounts.py` |

Tables: `shop.sessions`, `shop.invites`, `shop.terms`, `shop.agreements`; every decision of the admin also leaves a line in `shop.audit_log`.

## Addresses (`/api/v2`)

| Address | Who |
|---|---|
| `POST /account/sign-in`, `/account/sign-out`, `/account/password`, `GET /account/me` | Everyone with an account |
| `POST /invites/open`, `/invites/accept` | Whoever holds the link |
| `GET /admin/overview`, `/admin/settings`; `POST /admin/invites`, `/admin/invites/{id}/cancel`, `/admin/shops/{id}/activate`, `/admin/shops/{id}/block`, `/admin/settings/commission`, `/admin/settings/terms` | The admin |

## Not there yet

- A shop accepting a new agreement or another plan: until then it stays on the one it accepted.
- Behind a proxy, the limits on tries need the visitor's real address; set that up together with the hosting.
