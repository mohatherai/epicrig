-- Reservation codes (docs/RESERVATIONS.md): the limits and one name for the state of a reservation. Can be run again without harm.
-- Run by load_data.py after listing_schema.sql. Alone, on a loaded database: python -I database/load_data.py --shops

ALTER TABLE shop.rules ADD COLUMN IF NOT EXISTS buyer_open_limit integer NOT NULL DEFAULT 3 CHECK (buyer_open_limit > 0);     -- open codes for one number
ALTER TABLE shop.rules ADD COLUMN IF NOT EXISTS buyer_daily_limit integer NOT NULL DEFAULT 5 CHECK (buyer_daily_limit > 0);   -- new codes for one number in 24 hours
ALTER TABLE shop.rules ADD COLUMN IF NOT EXISTS buyer_phone_days integer NOT NULL DEFAULT 90 CHECK (buyer_phone_days > 0);    -- then the number is removed

-- "expired" is worked out here, so no program has to run on that day.
CREATE OR REPLACE VIEW shop.reservation_states AS
SELECT r.*,
       CASE WHEN r.outcome <> 'open' THEN r.outcome
            WHEN r.shop_answer = 'sold' THEN 'wait_buyer'
            WHEN r.buyer_answer = 'bought' THEN 'wait_shop'
            WHEN r.expires_at <= now() THEN 'expired'
            ELSE 'open' END AS state,
       -- the two sides differ, or one of them stayed silent until the last day
       r.outcome = 'dispute' OR (r.outcome = 'open' AND r.expires_at <= now() AND num_nonnulls(r.shop_answer, r.buyer_answer) > 0) AS needs_decision
FROM shop.reservations r;
