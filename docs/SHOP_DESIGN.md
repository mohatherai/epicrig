# Shop feature: design proposal

This is the first design. Most of it is built, some parts in another way: [ACCOUNTS.md](ACCOUNTS.md), [RESERVATIONS.md](RESERVATIONS.md) and [SELLERS.md](SELLERS.md)
say how the site really works.

## What it does

1. A visitor opens the shop's page (link or QR code on the counter) and sees the shop's laptops: photo, specs, price, and an FPS
   range marked "Estimate, not measured".
2. "Ask on WhatsApp" gives the visitor a short code and opens WhatsApp with a ready message holding the laptop and the code.
3. The visitor buys **in the shop**. The seller types the code in the shop panel and presses "Sold".

No online payment, no delivery, no buyer account, no buyer name or phone number stored.

## Pages

| Page | For | Holds |
|---|---|---|
| `/s/{shop}` | Everyone | Shop name, area, opening hours, laptops, filter by game ("runs this game") |
| `/s/{shop}/{laptop}` | Everyone | Photos, specs, price, FPS ranges per game, WhatsApp button |
| `/panel` | The shop | Sign in, enter a code, laptops (add, edit, hide), numbers for the month |
| `/join/{code}` | An invited shop | Register and accept the agreement, once ([below](#how-a-shop-registers)) |
| `/panel/admin` | EpicRig | Send or cancel an invite, activate or block a shop, see who accepted what and when |

The panel is made for a phone: the first thing on it is one large field for the code.

## How a shop registers

Decided and built 2026-12-25; how to use it: [ACCOUNTS.md](ACCOUNTS.md). A shop never needs to visit: everything happens through one link. There is no public sign-up page.

1. **EpicRig prepares the invite.** On `admin.html`: shop name, owner's WhatsApp number, and the plan with its amounts
   (monthly fee, or the commission bands).
2. **EpicRig sends the link** to that WhatsApp number by hand. Reaching the owner there is also how the number is checked: no SMS.
3. **The owner opens the link** and fills in the shop's name, owner's name, city, contacts and a password.
4. **The owner reads and accepts the agreement:** their plan with its amounts, and EpicRig's terms. The box is not ticked
   beforehand, and without it no account is made.
5. **The shop waits** until EpicRig presses "Activate". Only then are its page and laptops visible.

### The invite link

| Rule | Why |
|---|---|
| Works once; using it closes it in the same database step that makes the account | Two people cannot use one link |
| Expires after 7 days (one number in `shop.rules`) | A forgotten link is useless later |
| A long random code; only its hash is stored | Reading the database does not give anyone a link |
| Opening the link does not use it up; only sending the finished form does | WhatsApp opens links by itself to show a preview |
| Made for one shop and one plan, which the form cannot change | The owner cannot pick another price |
| EpicRig can cancel it, or send a new one, which cancels the old one | Wrong number, lost message |
| A used, cancelled, expired or invented link shows the same message | Nobody learns which links exist |
| The page is not indexed, sends no referrer and has a limit on tries per address | The link does not leak or get guessed |

The link reaches whoever holds the phone. "Activate" is the second check: EpicRig compares the form with the person it invited.

### The agreement

- **What is saved:** the shop, the user who accepted, the plan and amounts, the version and full text of the terms as shown, and the
  date and time from the server. The row is never changed or deleted.
- **The owner gets a copy:** the same text and date stay readable in the panel.
- **New terms or a new plan** need a new acceptance, saved as a new row. The old one stays. Until it is accepted, the old plan applies.
- **The terms should cover:** plan and amounts, when payment is due, the 7 days of grace and hiding afterwards, how sales are
  confirmed, the reward the shop gives buyers, honest listings and own photos, how either side ends it, and what data is kept.
- A local lawyer should check the text before the first shop accepts it.

### Its tables

| Table | Main columns |
|---|---|
| `shop.invites` | token_hash (unique), shop_name, whatsapp, plan, monthly_fee_iqd or commission bands, created_by, expires_at, used_at, cancelled_at, shop_id once used |
| `shop.terms` | version, full text, valid_from. Never changed; new terms are a new version |
| `shop.agreements` | shop_id, user_id, terms version, plan and amounts as shown, accepted_at. Rows are only added |

They are in `database/account_schema.sql`, with `shop.sessions` for sign-in. Not built yet: accepting a new agreement or plan.

## Where it fits

```mermaid
flowchart LR
  B[Buyer] --> P[Shop pages] --> API[/api/v1/shops: read, create code/]
  K[Shopkeeper] --> D[Panel] --> PA[/api/panel: needs sign-in/]
  API & PA --> SV[backend/shops/service.py<br/>rules] --> ST[store.py] --> DB[(EpicRigShops<br/>new database)]
  SV --> FPS[Existing FPS estimate, unchanged]
  B -->|wa.me link| W[WhatsApp of the shop]
```

- **A second database, `EpicRigShops`.** The FPS data stays read-only for the site. The shop part gets its own login that can
  read and write only its own tables. A mistake there cannot damage the FPS data.
- New code lives in `backend/shops/` (`routes`, `panel_routes`, `service`, `store`, `auth`). `/api/v1` answers of today do not change.
- FPS is worked out when the page is shown, never typed by the shop, so it always follows the current model.

## Data

| Table | Main columns |
|---|---|
| `shops` | `shop_id`, `slug` (unique), `name`, `area`, `whatsapp` (international form), `status` (active, blocked) |
| `users` | `user_id`, `shop_id` (empty for EpicRig staff), `email` (unique), `password_hash`, `role` (owner, seller, admin), `disabled_at` |
| `sessions` | `token_hash`, `user_id`, `created_at`, `expires_at` |
| `laptops` | `laptop_id`, `shop_id`, `title`, `gpu`, `cpu`, `ram_gb`, `storage`, `condition` (new, used), `price_iqd` (whole number), `quantity`, `status` (draft, live, hidden, sold out) |
| `photos` | `photo_id`, `laptop_id`, `file_name` (random), `position` |
| `codes` | `code` (unique), `laptop_id`, `shop_id`, `price_iqd` (copied at that moment), `status`, `created_at`, `expires_at`, `closed_at`, `closed_by` |
| `audit` | who, what, when, old and new value. Rows are only added |

`gpu` and `cpu` must be names the estimator knows, picked from the same list as on the home page. If a processor is missing, the
laptop can still be listed, and the page says "No estimate for this laptop".

## The code

- 7 characters, for example `K7M-4QXP`, from 32 letters and digits without the look-alikes I, L, O and U. Made by a secure random
  generator: about 34 billion possibilities, so guessing is pointless when tries are limited.
- States: `open`, then exactly one of `sold`, `cancelled`, `expired` (after 7 days). A closed code never opens again.
- "Sold" is one database step: *set sold where code = X and shop = mine and status = open and not expired*, and take one from
  `quantity`. Two people pressing at once cannot sell it twice.
- A mistake is undone with a new `audit` row by the owner, not by deleting.
- **What a code proves:** that a visitor came from EpicRig and the shop said it sold. A shop can forget or avoid entering it. If
  money (a commission) will depend on it, the buyer needs a reason to show the code, such as a small discount or gift.

## WhatsApp and QR

- A plain link: `https://wa.me/<shop number>?text=<message with laptop, price and code>`. No WhatsApp account for developers, no cost.
- The number comes from our table, never from the address of the page. The message is encoded, so a laptop title cannot change the link.
- The QR code is made on our server as a picture of the shop's link. No outside service.

## Security

| Risk | Protection |
|---|---|
| Stolen or guessed password | Accounts only by invitation; argon2id; at least 12 characters; slower answers after 5 wrong tries, per account and per address |
| Stolen session | Random token, only its hash is stored; cookie `HttpOnly`, `Secure`, `SameSite=Lax`; ends after 12 hours or on sign-out; new token at sign-in |
| Another site pressing buttons for the seller (CSRF) | Changes only by POST with JSON, and the `Origin` header must be ours |
| **A shop seeing or changing another shop's data** | The shop always comes from the session, never from the request; every query has `shop_id = mine`; a test for each panel route tries it with a second shop |
| Harmful file as a photo | JPEG, PNG or WebP, at most 5 MB and 25 megapixels; opened and saved again by us (also removes the location inside the photo); random name; outside the code folder |
| Script inside a laptop title | Text is shown as text, never as HTML; the present Content-Security-Policy stays |
| Somebody creating thousands of codes | 10 codes an hour per address; codes expire; the shop sees only the code it types |
| Wrong promise to the buyer | "Estimate, not measured" next to every FPS range; the price says "as entered by the shop, date" |
| Loss of data | Daily backup to another disk, and a restore that was really tried |

**Must be ready first:** HTTPS, the read-only database account, and a server that is always on. An address on the home computer is
not suitable for shops.

## Order of building

1. Hosting, HTTPS, database accounts, backup.
2. Shops and laptops, entered by EpicRig; public pages and WhatsApp button without a code. Useful for one shop already.
3. Codes and a panel with sign-in and one button, "Sold".
4. The shop adds its own laptops and photos.
5. Numbers for the month. Only then more shops.

One shop should use step 3 for two weeks before step 4 is built.

## Questions to answer first

1. How many shops at the start? (Recommended: one.)
2. Is payment only in the shop? (Assumed: yes. Online payment changes the design and the duties by law.)
3. Will EpicRig take a commission per sale? If yes, what does the buyer get for showing the code?
4. Prices in dinar only, or dollar too?
5. Who types in the laptops at the start: EpicRig or the shop?
