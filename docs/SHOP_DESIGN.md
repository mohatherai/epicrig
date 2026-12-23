# Shop feature: design proposal

**Nothing here is built.** It is a proposal to agree on first. All of it is a recommendation (INFERRED), not a tested result.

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
| `/panel/admin` | EpicRig | Add a shop, invite a user, block a shop |

The panel is made for a phone: the first thing on it is one large field for the code.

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
