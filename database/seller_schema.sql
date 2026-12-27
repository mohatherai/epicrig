-- Private sellers and paid featured listings (docs/SELLERS.md). Can be run again without harm.
-- Run by load_data.py after reservation_schema.sql. Alone, on a loaded database: python -I database/load_data.py --shops

-- Empty = not decided yet: nobody can ask for a featured listing.
ALTER TABLE shop.rules ADD COLUMN IF NOT EXISTS featured_price_iqd bigint CHECK (featured_price_iqd > 0);
ALTER TABLE shop.rules ADD COLUMN IF NOT EXISTS featured_days integer CHECK (featured_days > 0);

ALTER TABLE shop.users ADD COLUMN IF NOT EXISTS city text;
ALTER TABLE shop.users ADD COLUMN IF NOT EXISTS phone_code text;      -- the seller sees it and tells it to the admin on WhatsApp; removed once checked

ALTER TABLE shop.listings ADD COLUMN IF NOT EXISTS changed_at timestamptz NOT NULL DEFAULT now();     -- the admin approves exactly what was seen

-- Price and days are copied when the seller asks. The days start when the admin writes down the payment.
ALTER TABLE shop.featured_periods ADD COLUMN IF NOT EXISTS days integer NOT NULL CHECK (days > 0);
ALTER TABLE shop.featured_periods ADD COLUMN IF NOT EXISTS asked_at timestamptz NOT NULL DEFAULT now();
ALTER TABLE shop.featured_periods ADD COLUMN IF NOT EXISTS cancelled_at timestamptz;
CREATE UNIQUE INDEX IF NOT EXISTS featured_one_open ON shop.featured_periods (listing_id) WHERE starts_on IS NULL AND cancelled_at IS NULL;
