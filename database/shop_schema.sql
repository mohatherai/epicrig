-- EpicRig shops: accounts, shops, listings, reservations and the money owed to EpicRig. Empty until phase 5.
-- Prices are whole Iraqi dinars. Payment happens outside the site; nothing here moves money.
-- FPS is never stored: it is always calculated from gpu_id and cpu_id by the same estimator as the Check page.

CREATE SCHEMA shop;

-- The rules the owner decided on 2026-12-25. One row; change a number here, not in code.
CREATE TABLE shop.rules (
    only_row              boolean PRIMARY KEY DEFAULT true CHECK (only_row),
    late_grace_days       integer NOT NULL DEFAULT 7 CHECK (late_grace_days >= 0),
    private_listing_limit integer NOT NULL DEFAULT 3 CHECK (private_listing_limit > 0),
    private_listing_days  integer NOT NULL DEFAULT 30 CHECK (private_listing_days > 0),
    reservation_days      integer NOT NULL DEFAULT 7 CHECK (reservation_days > 0)
);
INSERT INTO shop.rules DEFAULT VALUES;

CREATE TABLE shop.users (
    user_id           integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name              text NOT NULL CHECK (name <> ''),
    phone             text NOT NULL UNIQUE CHECK (phone ~ '^[0-9]{10,15}$'),
    whatsapp          text CHECK (whatsapp ~ '^[0-9]{10,15}$'),
    password_hash     text NOT NULL,
    is_admin          boolean NOT NULL DEFAULT false,
    status            text NOT NULL DEFAULT 'waiting' CHECK (status IN ('waiting', 'active', 'blocked')),
    phone_verified_at timestamptz,              -- set by the admin after a WhatsApp message; no SMS
    phone_verified_by integer REFERENCES shop.users,
    created_at        timestamptz NOT NULL DEFAULT now(),
    CHECK (status <> 'active' OR phone_verified_at IS NOT NULL)
);

CREATE TABLE shop.shops (
    shop_id      integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    slug         text NOT NULL UNIQUE CHECK (slug ~ '^[a-z0-9]+(-[a-z0-9]+)*$'),
    name         text NOT NULL CHECK (name <> ''),
    owner_name   text NOT NULL,
    city         text NOT NULL,
    address      text,
    phone        text CHECK (phone ~ '^[0-9]{10,15}$'),
    whatsapp     text NOT NULL CHECK (whatsapp ~ '^[0-9]{10,15}$'),
    logo_path    text,
    is_partner   boolean NOT NULL DEFAULT false,     -- may check and sell devices left by private sellers
    buyer_reward text,                               -- what the shop agreed to give a buyer who confirms
    status       text NOT NULL DEFAULT 'waiting' CHECK (status IN ('waiting', 'active', 'blocked')),
    created_at   timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE shop.shop_members (
    shop_id integer NOT NULL REFERENCES shop.shops,
    user_id integer NOT NULL REFERENCES shop.users,
    role    text NOT NULL CHECK (role IN ('owner', 'staff')),
    PRIMARY KEY (shop_id, user_id)
);
CREATE INDEX shop_members_user ON shop.shop_members (user_id);

CREATE TABLE shop.shop_plans (
    plan_id         integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    shop_id         integer NOT NULL REFERENCES shop.shops,
    plan            text NOT NULL CHECK (plan IN ('subscription', 'commission')),
    monthly_fee_iqd bigint CHECK (monthly_fee_iqd > 0),
    starts_on       date NOT NULL,
    ends_on         date,
    CHECK (ends_on >= starts_on),
    CHECK ((plan = 'subscription') = (monthly_fee_iqd IS NOT NULL))
);
CREATE UNIQUE INDEX shop_plans_one_open ON shop.shop_plans (shop_id) WHERE ends_on IS NULL;

-- Fixed commission by price: from min_price_iqd up to, but not including, max_price_iqd (empty = no upper limit).
CREATE TABLE shop.commission_bands (
    band_id        integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    min_price_iqd  bigint NOT NULL CHECK (min_price_iqd >= 0),
    max_price_iqd  bigint CHECK (max_price_iqd > min_price_iqd),
    commission_iqd bigint NOT NULL CHECK (commission_iqd > 0),
    is_active      boolean NOT NULL DEFAULT true,
    CONSTRAINT commission_bands_no_overlap EXCLUDE USING gist (int8range(min_price_iqd, max_price_iqd) WITH &&) WHERE (is_active)
);

CREATE TABLE shop.listings (
    listing_id        integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    shop_id           integer REFERENCES shop.shops,      -- empty for a private seller
    user_id           integer NOT NULL REFERENCES shop.users,
    device_type       text NOT NULL CHECK (device_type IN ('laptop', 'pc', 'mini_pc')),
    condition         text NOT NULL CHECK (condition IN ('new', 'used')),
    title             text NOT NULL CHECK (title <> ''),
    brand             text,
    model             text,
    gpu_id            integer REFERENCES gpus,            -- empty = no estimate for this device
    cpu_id            integer REFERENCES cpus,
    gpu_name          text NOT NULL,
    cpu_name          text NOT NULL,
    gpu_power_w       integer CHECK (gpu_power_w > 0),
    ram_gb            integer NOT NULL CHECK (ram_gb > 0),
    ram_type          text,
    ram_sticks        integer CHECK (ram_sticks > 0),
    storage_gb        integer CHECK (storage_gb > 0),
    storage_type      text CHECK (storage_type IN ('ssd', 'hdd', 'both')),
    screen_inches     numeric CHECK (screen_inches > 0),
    screen_resolution text,
    refresh_hz        integer CHECK (refresh_hz > 0),
    battery_wh        numeric CHECK (battery_wh > 0),
    weight_kg         numeric CHECK (weight_kg > 0),
    os                text,
    description       text,
    serial_number     text,                               -- seen only by the admin
    warranty_months   integer CHECK (warranty_months >= 0),
    price_iqd         bigint NOT NULL CHECK (price_iqd > 0),
    price_updated_at  timestamptz NOT NULL DEFAULT now(),
    quantity          integer NOT NULL DEFAULT 1 CHECK (quantity >= 0),
    status            text NOT NULL DEFAULT 'draft'
                      CHECK (status IN ('draft', 'waiting', 'active', 'rejected', 'hidden', 'sold', 'expired')),
    reject_reason     text,
    approved_by       integer REFERENCES shop.users,
    approved_at       timestamptz,
    expires_on        date,
    created_at        timestamptz NOT NULL DEFAULT now(),
    CHECK (status <> 'rejected' OR reject_reason IS NOT NULL),
    CHECK (shop_id IS NOT NULL OR quantity <= 1),
    CONSTRAINT private_needs_approval
        CHECK (shop_id IS NOT NULL OR status <> 'active' OR (approved_by IS NOT NULL AND approved_at IS NOT NULL AND expires_on IS NOT NULL))
);
CREATE INDEX listings_shop ON shop.listings (shop_id, status);
CREATE INDEX listings_user ON shop.listings (user_id, status);

CREATE TABLE shop.listing_photos (
    photo_id   integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    listing_id integer NOT NULL REFERENCES shop.listings,
    file_path  text NOT NULL UNIQUE CHECK (file_path ~ '^listings/[0-9]+/[a-z0-9]+\.webp$'),   -- inside media/
    position   integer NOT NULL CHECK (position > 0),
    UNIQUE (listing_id, position)
);

CREATE TABLE shop.featured_periods (
    featured_id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    listing_id  integer NOT NULL REFERENCES shop.listings,
    price_iqd   bigint NOT NULL CHECK (price_iqd > 0),
    starts_on   date,                                     -- empty until it is paid
    ends_on     date,
    CHECK ((starts_on IS NULL) = (ends_on IS NULL)),
    CHECK (ends_on >= starts_on)
);
CREATE INDEX featured_periods_listing ON shop.featured_periods (listing_id);

CREATE TABLE shop.reservations (
    reservation_id     integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    code               text NOT NULL UNIQUE CHECK (code ~ '^[A-HJ-NP-Z2-9]{7}$'),   -- no I, O, 0 or 1
    buyer_link_hash    text NOT NULL UNIQUE,              -- only the hash of the buyer's private link
    listing_id         integer NOT NULL REFERENCES shop.listings,
    shop_id            integer NOT NULL REFERENCES shop.shops,
    buyer_phone        text CHECK (buyer_phone ~ '^[0-9]{10,15}$'),                -- removed after 90 days
    price_iqd          bigint NOT NULL CHECK (price_iqd > 0),                       -- copied when reserved: later
    commission_iqd     bigint NOT NULL CHECK (commission_iqd >= 0),                 -- changes never touch an old deal
    buyer_reward       text,
    shop_answer        text CHECK (shop_answer IN ('sold', 'not_sold')),
    shop_answered_at   timestamptz,
    buyer_answer       text CHECK (buyer_answer IN ('bought', 'not_bought')),
    buyer_answered_at  timestamptz,
    reward_given_at    timestamptz,
    outcome            text NOT NULL DEFAULT 'open' CHECK (outcome IN ('open', 'sold', 'not_sold', 'dispute', 'cancelled', 'expired')),
    settled_by         integer REFERENCES shop.users,     -- the admin who settled a dispute
    created_at         timestamptz NOT NULL DEFAULT now(),
    expires_at         timestamptz NOT NULL,
    CHECK (expires_at > created_at),
    CHECK (outcome <> 'open' OR buyer_phone IS NOT NULL),
    CHECK ((shop_answer IS NULL) = (shop_answered_at IS NULL)),
    CHECK ((buyer_answer IS NULL) = (buyer_answered_at IS NULL)),
    CHECK (reward_given_at IS NULL OR coalesce(buyer_answer = 'bought', false)),
    CONSTRAINT sold_needs_both
        CHECK (outcome <> 'sold' OR settled_by IS NOT NULL OR coalesce(shop_answer = 'sold' AND buyer_answer = 'bought', false))
);
CREATE UNIQUE INDEX reservations_one_open ON shop.reservations (listing_id, buyer_phone) WHERE outcome = 'open';
CREATE INDEX reservations_shop ON shop.reservations (shop_id, outcome);

-- A private device left with a partner shop. The shop pays the seller and owes EpicRig its share.
CREATE TABLE shop.consignments (
    consignment_id    integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    listing_id        integer NOT NULL REFERENCES shop.listings,
    partner_shop_id   integer NOT NULL REFERENCES shop.shops,
    minimum_price_iqd bigint NOT NULL CHECK (minimum_price_iqd > 0),     -- the seller accepts no less
    my_share_iqd      bigint NOT NULL CHECK (my_share_iqd >= 0),
    shop_share_iqd    bigint NOT NULL CHECK (shop_share_iqd >= 0),
    status            text NOT NULL DEFAULT 'offered'
                      CHECK (status IN ('offered', 'received', 'checked', 'refused', 'sold', 'returned')),
    received_at       timestamptz,
    check_result      text,
    sold_price_iqd    bigint,
    sold_at           timestamptz,
    seller_paid_at    timestamptz,
    created_at        timestamptz NOT NULL DEFAULT now(),
    CHECK (sold_price_iqd >= minimum_price_iqd),
    CHECK (my_share_iqd + shop_share_iqd < minimum_price_iqd),
    CHECK ((status = 'sold') = (sold_price_iqd IS NOT NULL AND sold_at IS NOT NULL)),
    CHECK (status NOT IN ('checked', 'refused', 'sold') OR check_result IS NOT NULL),
    CHECK (seller_paid_at IS NULL OR status = 'sold')
);
CREATE UNIQUE INDEX consignments_one_open ON shop.consignments (listing_id) WHERE status IN ('offered', 'received', 'checked');

-- ---- money. A charge is what someone owes EpicRig, a payment is what was received.
CREATE TABLE shop.charges (
    charge_id          integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    shop_id            integer REFERENCES shop.shops,
    user_id            integer REFERENCES shop.users,       -- a private seller
    kind               text NOT NULL CHECK (kind IN ('subscription', 'commission', 'featured', 'consignment')),
    amount_iqd         bigint NOT NULL CHECK (amount_iqd <> 0),
    due_on             date NOT NULL,
    plan_id            integer REFERENCES shop.shop_plans,
    period_start       date,
    reservation_id     integer REFERENCES shop.reservations,
    featured_id        integer REFERENCES shop.featured_periods,
    consignment_id     integer REFERENCES shop.consignments,
    corrects_charge_id integer REFERENCES shop.charges,     -- a mistake gets a second row, never an edit
    note               text,
    created_at         timestamptz NOT NULL DEFAULT now(),
    CHECK (num_nonnulls(shop_id, user_id) = 1),
    CHECK (amount_iqd > 0 OR corrects_charge_id IS NOT NULL),
    CHECK (corrects_charge_id IS NULL OR note IS NOT NULL),
    CONSTRAINT charge_names_its_reason CHECK (corrects_charge_id IS NOT NULL OR CASE kind
        WHEN 'subscription' THEN plan_id IS NOT NULL AND period_start IS NOT NULL
        WHEN 'commission' THEN reservation_id IS NOT NULL
        WHEN 'featured' THEN featured_id IS NOT NULL
        WHEN 'consignment' THEN consignment_id IS NOT NULL END)
);
-- nobody is charged twice for the same thing
CREATE UNIQUE INDEX charges_one_per_month ON shop.charges (plan_id, period_start) WHERE corrects_charge_id IS NULL AND kind = 'subscription';
CREATE UNIQUE INDEX charges_one_per_reservation ON shop.charges (reservation_id) WHERE corrects_charge_id IS NULL;
CREATE UNIQUE INDEX charges_one_per_featured ON shop.charges (featured_id) WHERE corrects_charge_id IS NULL;
CREATE UNIQUE INDEX charges_one_per_consignment ON shop.charges (consignment_id) WHERE corrects_charge_id IS NULL;
CREATE INDEX charges_shop ON shop.charges (shop_id);

CREATE TABLE shop.payments (
    payment_id          integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    charge_id           integer NOT NULL REFERENCES shop.charges,
    amount_iqd          bigint NOT NULL CHECK (amount_iqd <> 0),
    method              text NOT NULL,
    received_on         date NOT NULL,
    receipt_no          text,
    corrects_payment_id integer REFERENCES shop.payments,
    note                text,
    recorded_by         integer NOT NULL REFERENCES shop.users,
    created_at          timestamptz NOT NULL DEFAULT now(),
    CHECK (amount_iqd > 0 OR corrects_payment_id IS NOT NULL),
    CHECK (corrects_payment_id IS NULL OR note IS NOT NULL)
);
CREATE INDEX payments_charge ON shop.payments (charge_id);

CREATE TABLE shop.reports (
    report_id   integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    listing_id  integer NOT NULL REFERENCES shop.listings,
    reason      text NOT NULL,
    details     text,
    status      text NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'closed')),
    created_at  timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE shop.audit_log (
    entry_id   bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_id    integer REFERENCES shop.users,               -- empty for a visitor or the site itself
    action     text NOT NULL,
    table_name text NOT NULL,
    row_id     bigint NOT NULL,
    old_value  jsonb,
    new_value  jsonb,
    happened_at timestamptz NOT NULL DEFAULT now()
);

-- ---- rules the database keeps by itself
CREATE FUNCTION shop.refuse_change() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION '% rows are never changed or deleted; add a correcting row', TG_TABLE_NAME;
END $$;
CREATE TRIGGER keep_charges BEFORE UPDATE OR DELETE OR TRUNCATE ON shop.charges FOR EACH STATEMENT EXECUTE FUNCTION shop.refuse_change();
CREATE TRIGGER keep_payments BEFORE UPDATE OR DELETE OR TRUNCATE ON shop.payments FOR EACH STATEMENT EXECUTE FUNCTION shop.refuse_change();
CREATE TRIGGER keep_audit_log BEFORE UPDATE OR DELETE OR TRUNCATE ON shop.audit_log FOR EACH STATEMENT EXECUTE FUNCTION shop.refuse_change();

CREATE FUNCTION shop.check_private_limit() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    PERFORM 1 FROM shop.users WHERE user_id = NEW.user_id FOR UPDATE;       -- two approvals at once wait for each other
    IF (SELECT count(*) FROM shop.listings WHERE user_id = NEW.user_id AND shop_id IS NULL AND status = 'active'
            AND expires_on >= current_date AND listing_id <> NEW.listing_id)
       >= (SELECT private_listing_limit FROM shop.rules) THEN
        RAISE EXCEPTION 'this seller already has the most active private listings allowed';
    END IF;
    RETURN NEW;
END $$;
CREATE TRIGGER private_limit BEFORE INSERT OR UPDATE ON shop.listings
    FOR EACH ROW WHEN (NEW.shop_id IS NULL AND NEW.status = 'active') EXECUTE FUNCTION shop.check_private_limit();

-- ---- what the screens read
CREATE VIEW shop.charge_balances AS
SELECT c.charge_id, c.shop_id, c.user_id, c.kind, c.due_on, c.amount_iqd + coalesce(fix.amount, 0) AS charged_iqd,
       coalesce(paid.amount, 0) AS received_iqd,
       c.amount_iqd + coalesce(fix.amount, 0) - coalesce(paid.amount, 0) AS owed_iqd
FROM shop.charges c
LEFT JOIN LATERAL (SELECT sum(amount_iqd) AS amount FROM shop.charges f WHERE f.corrects_charge_id = c.charge_id) fix ON true
LEFT JOIN LATERAL (SELECT sum(amount_iqd) AS amount FROM shop.payments p WHERE p.charge_id = c.charge_id) paid ON true
WHERE c.corrects_charge_id IS NULL;

-- Listings visitors may see. A shop whose subscription is unpaid after the grace days is hidden, never deleted.
CREATE VIEW shop.visible_listings AS
SELECT l.*
FROM shop.listings l
JOIN shop.users u USING (user_id)
LEFT JOIN shop.shops s USING (shop_id)
CROSS JOIN shop.rules r
WHERE l.status = 'active' AND l.quantity > 0 AND u.status = 'active'
  AND (l.expires_on IS NULL OR l.expires_on >= current_date)
  AND (l.shop_id IS NULL OR s.status = 'active')
  AND NOT EXISTS (SELECT 1 FROM shop.charge_balances b
                  WHERE b.shop_id = l.shop_id AND b.kind = 'subscription' AND b.owed_iqd > 0
                    AND b.due_on + r.late_grace_days < current_date);
