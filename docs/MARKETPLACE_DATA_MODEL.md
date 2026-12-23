# Marketplace data model

**Design only. No table exists and nothing was run.** It details the "Data" part of [SHOP_DESIGN.md](SHOP_DESIGN.md), whose rules stay
valid: a separate database `EpicRigShops`, payment only in the shop, and no buyer name or phone number stored.

```mermaid
erDiagram
  shops ||--o{ users : has
  shops ||--o{ laptops : lists
  laptops ||--o{ laptop_prices : "price over time"
  laptops ||--o{ photos : shows
  laptops ||--o{ sale_codes : "asked about"
  sale_codes ||--o{ orders_log : "every change"
  users ||--o{ sessions : "signs in"
  shops ||--o{ audit_log : "who did what"
```

## Tables

Every id is a `BIGINT IDENTITY` key used inside only. Addresses use `slug` or `public_id`, so nobody can count shops or laptops.
Times are `DATETIME2(0)` in UTC. Texts are `NVARCHAR`, because names can be Arabic.

| Table | Columns | Rules held by the database |
|---|---|---|
| `shops` | `shop_id`, `slug`, `name`, `city`, `area`, `whatsapp`, `status`, `created_at` | `slug` unique; `whatsapp` digits only, 10 to 15; `status` in (active, blocked) |
| `users` | `user_id`, `shop_id` (empty for EpicRig staff), `email`, `password_hash`, `role`, `disabled_at` | `email` unique; `role` in (owner, seller, admin); an owner or seller must have a shop |
| `sessions` | `token_hash`, `user_id`, `created_at`, `expires_at` | `token_hash` is the key; `expires_at` after `created_at` |
| `laptops` | `laptop_id`, `public_id`, `shop_id`, `title`, `gpu_name`, `cpu_name`, `ram_gb`, `storage_gb`, `screen`, `condition`, `quantity`, `status`, `created_at`, `updated_at`, `row_version` | `public_id` unique; `ram_gb` 1 to 256; `quantity` 0 or more; `condition` in (new, used, refurbished); `status` in (draft, live, hidden, sold_out) |
| `laptop_prices` | `price_id`, `laptop_id`, `price_iqd`, `valid_from`, `valid_to`, `set_by` | `price_iqd` above 0, whole dinars; only one row per laptop with an empty `valid_to` |
| `photos` | `photo_id`, `laptop_id`, `file_name`, `position` | `file_name` unique and made by us; (`laptop_id`, `position`) unique |
| `sale_codes` | `code_id`, `code`, `laptop_id`, `shop_id`, `price_iqd`, `status`, `created_at`, `expires_at`, `closed_at`, `closed_by` | `code` unique, 7 characters; `status` in (open, sold, cancelled, expired); `closed_at` is filled exactly when the code is not open |
| `orders_log` | `log_id`, `code_id`, `event`, `price_iqd`, `user_id`, `at` | Rows are only added; `event` in (created, sold, cancelled, expired, corrected) |
| `audit_log` | `audit_id`, `at`, `user_id`, `shop_id`, `action`, `entity`, `entity_id`, `old_json`, `new_json` | Rows are only added; both JSON columns checked with `ISJSON` |

## Decisions and why

1. **Prices have their own table.** The page can say "price set on 3 May", and an old code still shows what the buyer was told.
   `sale_codes.price_iqd` copies the price at that moment and never changes.
2. **`orders_log` is a history, not a shopping order.** EpicRig does not sell; it records that a code was created and how it ended.
   `sale_codes.status` is the present state, `orders_log` is how it got there. Both are written in one transaction.
3. **`orders_log` and `audit_log` cannot be edited.** The site's account gets INSERT and SELECT on them, never UPDATE or DELETE.
4. **No FPS is stored with a laptop.** It is worked out from `gpu_name` and `cpu_name` when shown, so it follows the current model.
   A database link to EpicRigData is not possible across databases, so the names are checked by the server when a laptop is saved.
5. **`shop_id` is repeated in `sale_codes`.** A link on (`laptop_id`, `shop_id`) to `laptops` keeps the two equal, and each query of the
   panel can filter by shop directly.
6. **`row_version`** stops two sellers from silently overwriting each other.

## Selling once, never twice

```sql
UPDATE dbo.sale_codes SET status = 'sold', closed_at = SYSUTCDATETIME(), closed_by = @user
WHERE code = @code AND shop_id = @shop AND status = 'open' AND expires_at > SYSUTCDATETIME();
-- exactly 1 row changed: take 1 from laptops.quantity WHERE quantity > 0, add to orders_log, commit
-- anything else: roll back and tell the seller why
```

## Indexes for the known pages

| Page | Index |
|---|---|
| Listing, newest first | `laptops (status, created_at DESC)` include `shop_id`, `gpu_name`, `cpu_name` |
| One shop | `laptops (shop_id, status)` |
| Present price, price filter | `laptop_prices (laptop_id) INCLUDE (price_iqd) WHERE valid_to IS NULL`, unique |
| Codes of a shop | `sale_codes (shop_id, status, created_at DESC)` |
| Closing old codes | `sale_codes (expires_at) WHERE status = 'open'` |
| History of one item | `audit_log (entity, entity_id, at)` |

"Runs this game" and "best FPS for the price" need the model. The estimate depends only on the pair of parts, the game and the settings, so the server
can work it out once per pair and keep it in memory, as it does for the Check page today.

## How the new site is ready for it

`frontend_v2/src/market/types.ts` holds these shapes and one interface, `MarketSource`. The pages ask that interface and never fetch
by themselves. Today it answers "closed" and the pages say "coming soon". When the API exists, one file changes: `src/market/source.ts`.

| Needed later | Address |
|---|---|
| Listing with filters | `GET /api/v1/laptops?max_price=&game=&city=&sort=&page=` |
| One laptop | `GET /api/v1/laptops/{public_id}` |
| One shop | `GET /api/v1/shops/{slug}` |
| Create a code | `POST /api/v1/laptops/{public_id}/codes` |
| Shop panel | `/api/panel/…`, needs sign-in |

## Not decided yet

The five questions at the end of [SHOP_DESIGN.md](SHOP_DESIGN.md), and: how long to keep closed codes and `audit_log` (suggestion: 2 years).
