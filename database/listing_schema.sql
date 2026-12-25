-- What visitors may see of the shops, and how an agreement ends (docs/ACCOUNTS.md). Can be run again without harm.
-- Run by load_data.py after account_schema.sql. Alone, on a loaded database: python -I database/load_data.py --shops

ALTER TABLE shop.rules ADD COLUMN IF NOT EXISTS ending_notice_days integer NOT NULL DEFAULT 15 CHECK (ending_notice_days > 0);

-- Notice that the agreement ends. The date is fixed when the notice is given; nothing has to run on that day.
CREATE TABLE IF NOT EXISTS shop.endings (
    shop_id    integer PRIMARY KEY REFERENCES shop.shops,
    given_by   text NOT NULL CHECK (given_by IN ('shop', 'epicrig')),
    user_id    integer NOT NULL REFERENCES shop.users,
    given_at   timestamptz NOT NULL DEFAULT now(),
    ends_at    timestamptz NOT NULL CHECK (ends_at > given_at)
);

-- Shops with a public page.
CREATE OR REPLACE VIEW shop.open_shops AS
SELECT s.* FROM shop.shops s
WHERE s.status = 'active' AND NOT EXISTS (SELECT 1 FROM shop.endings e WHERE e.shop_id = s.shop_id AND e.ends_at <= now());

-- Listings visitors may see. A shop whose subscription is unpaid after the grace days is hidden, never deleted.
CREATE OR REPLACE VIEW shop.visible_listings AS
SELECT l.*
FROM shop.listings l
JOIN shop.users u USING (user_id)
CROSS JOIN shop.rules r
WHERE l.status = 'active' AND l.quantity > 0 AND u.status = 'active'
  AND (l.expires_on IS NULL OR l.expires_on >= current_date)
  AND (l.shop_id IS NULL OR EXISTS (SELECT 1 FROM shop.open_shops s WHERE s.shop_id = l.shop_id))
  AND NOT EXISTS (SELECT 1 FROM shop.charge_balances b
                  WHERE b.shop_id = l.shop_id AND b.kind = 'subscription' AND b.owed_iqd > 0
                    AND b.due_on + r.late_grace_days < current_date);
