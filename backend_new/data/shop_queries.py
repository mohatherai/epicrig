"""Shops and the devices they sell. Only what a visitor may see: shop.visible_listings leaves out hidden, sold, expired and
unapproved listings and shops that are late with their subscription. Serial numbers are never read here."""
from .database import query

LISTING = """
    SELECT l.listing_id, l.device_type, l.condition, l.title, l.brand, l.model, l.gpu_id, l.cpu_id, l.gpu_name, l.cpu_name,
           l.gpu_power_w, l.ram_gb, l.ram_type, l.ram_sticks, l.storage_gb, l.storage_type, l.screen_inches::float AS screen_inches,
           l.screen_resolution, l.refresh_hz, l.battery_wh::float AS battery_wh, l.weight_kg::float AS weight_kg, l.os, l.description,
           l.warranty_months, l.price_iqd, l.price_updated_at, l.quantity, s.slug AS shop_slug, s.name AS shop_name,
           coalesce(p.photos, '{}') AS photos
    FROM shop.visible_listings l
    LEFT JOIN shop.shops s USING (shop_id)
    LEFT JOIN LATERAL (SELECT array_agg(file_path ORDER BY position) AS photos
                       FROM shop.listing_photos WHERE listing_id = l.listing_id) p ON true"""


def active_shops():
    return query("SELECT slug, name, city, logo_path FROM shop.shops WHERE status = 'active' ORDER BY name")


def shop(slug):
    rows = query("""SELECT slug, name, owner_name, city, address, phone, whatsapp, logo_path
                    FROM shop.shops WHERE slug = %(slug)s AND status = 'active'""", slug=slug)
    return rows[0] if rows else None


def listings_of(slug):
    return query(f"{LISTING} WHERE s.slug = %(slug)s ORDER BY l.created_at DESC, l.listing_id DESC", slug=slug)


def listing(listing_id):
    rows = query(f"{LISTING} WHERE l.listing_id = %(id)s", id=listing_id)
    return rows[0] if rows else None
