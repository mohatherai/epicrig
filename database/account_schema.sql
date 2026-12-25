-- Sign-in, shop invites and agreements (docs/ACCOUNTS.md). Can be run again without harm.
-- Run by load_data.py after shop_schema.sql. Alone, on a loaded database: python -I database/load_data.py --accounts

ALTER TABLE shop.rules ADD COLUMN IF NOT EXISTS invite_days integer NOT NULL DEFAULT 7 CHECK (invite_days > 0);

-- Only the hash of the browser's code is stored: reading this table lets nobody sign in.
CREATE TABLE IF NOT EXISTS shop.sessions (
    token_hash text PRIMARY KEY,
    user_id    integer NOT NULL REFERENCES shop.users,
    created_at timestamptz NOT NULL DEFAULT now(),
    expires_at timestamptz NOT NULL CHECK (expires_at > created_at)
);
CREATE INDEX IF NOT EXISTS sessions_user ON shop.sessions (user_id);

-- One link for one shop and one plan. The amounts are copied here, so a later change of the settings never touches an invite.
CREATE TABLE IF NOT EXISTS shop.invites (
    invite_id        integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    token_hash       text NOT NULL UNIQUE,
    shop_name        text NOT NULL CHECK (shop_name <> ''),
    whatsapp         text NOT NULL CHECK (whatsapp ~ '^[0-9]{10,15}$'),
    plan             text NOT NULL CHECK (plan IN ('subscription', 'commission')),
    monthly_fee_iqd  bigint CHECK (monthly_fee_iqd > 0),
    commission_bands jsonb,                       -- [{min_price_iqd, max_price_iqd or null, commission_iqd}]
    created_by       integer NOT NULL REFERENCES shop.users,
    created_at       timestamptz NOT NULL DEFAULT now(),
    expires_at       timestamptz NOT NULL CHECK (expires_at > created_at),
    used_at          timestamptz,
    cancelled_at     timestamptz,
    shop_id          integer UNIQUE REFERENCES shop.shops,
    CHECK ((plan = 'subscription') = (monthly_fee_iqd IS NOT NULL)),
    CHECK ((plan = 'commission') = (commission_bands IS NOT NULL)),
    CHECK ((used_at IS NULL) = (shop_id IS NULL)),
    CHECK (used_at IS NULL OR cancelled_at IS NULL)
);
CREATE UNIQUE INDEX IF NOT EXISTS invites_one_open ON shop.invites (whatsapp) WHERE used_at IS NULL AND cancelled_at IS NULL;

-- The text of the agreement. A new text is a new version; an old one is never changed.
CREATE TABLE IF NOT EXISTS shop.terms (
    version    integer PRIMARY KEY CHECK (version > 0),
    text_en    text NOT NULL CHECK (text_en <> ''),
    text_ar    text NOT NULL CHECK (text_ar <> ''),
    created_by integer NOT NULL REFERENCES shop.users,
    valid_from timestamptz NOT NULL DEFAULT now()
);

-- Who accepted what, and when. Rows are only added.
CREATE TABLE IF NOT EXISTS shop.agreements (
    agreement_id     integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    shop_id          integer NOT NULL REFERENCES shop.shops,
    user_id          integer NOT NULL REFERENCES shop.users,
    terms_version    integer NOT NULL REFERENCES shop.terms,
    language         text NOT NULL CHECK (language IN ('en', 'ar')),     -- the language it was read in
    plan             text NOT NULL CHECK (plan IN ('subscription', 'commission')),
    monthly_fee_iqd  bigint,
    commission_bands jsonb,
    accepted_at      timestamptz NOT NULL DEFAULT now(),
    CHECK ((plan = 'subscription') = (monthly_fee_iqd IS NOT NULL)),
    CHECK ((plan = 'commission') = (commission_bands IS NOT NULL))
);
CREATE INDEX IF NOT EXISTS agreements_shop ON shop.agreements (shop_id);

CREATE OR REPLACE TRIGGER keep_terms BEFORE UPDATE OR DELETE OR TRUNCATE ON shop.terms FOR EACH STATEMENT EXECUTE FUNCTION shop.refuse_change();
CREATE OR REPLACE TRIGGER keep_agreements BEFORE UPDATE OR DELETE OR TRUNCATE ON shop.agreements FOR EACH STATEMENT EXECUTE FUNCTION shop.refuse_change();
