// The public side of the shops (docs/ARCHITECTURE.md).
import { addGameInfo, API, post, request } from "../api.js";
import type { CatalogResponse, Estimate } from "../types.js";
import "./text.js";

export interface Strength { games_at_30: number | null; games_estimated: number }
export interface Listing extends Strength {
  listing_id: number; title: string; condition: "new" | "used"; gpu_name: string; cpu_name: string; ram_gb: number;
  storage_gb: number | null; storage_type: string | null; screen_inches: number | null; screen_resolution: string | null; refresh_hz: number | null;
  warranty_months: number | null; description: string | null; price_iqd: number; price_updated_at: string;
  shop_slug: string | null; shop_name: string | null; photos: string[]; featured: boolean;
  /** Null for a shop's laptop. The number stands only on the laptop's own page. */
  seller: { name: string; city: string | null; whatsapp: string | null } | null;
}
export interface ShopCard { slug: string; name: string; city: string }
export interface Shop extends ShopCard { address: string | null; whatsapp: string; buyer_reward: string | null; listings: Listing[] }

const FAILED = "Could not load this page.";
export const getShops = (): Promise<ShopCard[]> => request(`${API}/shops`, undefined, FAILED);
export const getShop = (slug: string): Promise<Shop> => request(`${API}/shops/${encodeURIComponent(slug)}`, undefined, FAILED);
export const getListing = (id: string): Promise<Listing> => request(`${API}/listings/${encodeURIComponent(id)}`, undefined, FAILED);

export const getPrivate = (): Promise<Listing[]> => request(`${API}/listings`, undefined, FAILED);

/** Everything for sale: featured first, then the newest. The shops answer one by one; a shop that fails is left out. */
export async function getMarket(): Promise<{ shops: ShopCard[]; laptops: Listing[] }> {
  const [shops, own] = await Promise.all([getShops(), getPrivate()]);
  const pages = await Promise.allSettled(shops.map(({ slug }) => getShop(slug)));
  if (shops.length && pages.every((page) => page.status === "rejected")) throw (pages[0] as PromiseRejectedResult).reason;
  const laptops = [...own, ...pages.flatMap((page) => (page.status === "fulfilled" ? page.value.listings : []))];
  return { shops, laptops: laptops.sort((a, b) => Number(b.featured) - Number(a.featured) || b.listing_id - a.listing_id) };
}

export async function getListingFps(id: number, resolution: number, setting: string): Promise<Strength & { games: CatalogResponse }> {
  const answer = await request<Strength & { results: Estimate[] }>(`${API}/listings/${id}/fps?resolution=${resolution}&setting=${setting}`, undefined, FAILED);
  return { ...answer, games: await addGameInfo(answer.results) };
}
export const getQuality = (): Promise<{ resolutions: number[]; settings: string[] }> => request(`${API}/options`, undefined, FAILED);

export type ReservationState = "open" | "wait_buyer" | "wait_shop" | "sold" | "not_sold" | "dispute" | "cancelled" | "expired";
export interface Reserved { title: string; price_iqd: number; state: ReservationState; created_at: string; expires_at: string }
export interface BuyerReservation extends Reserved {
  code: string; listing_id: number; listed: boolean; shop_name: string; shop_slug: string; city: string; address: string | null; whatsapp: string; can_say_bought: boolean; buyer_reward: string | null; reward_given: boolean;
}
export const reserve = (listing_id: number, phone: string, price_iqd: number): Promise<{ link: string }> => request(`${API}/reservations`, post({ listing_id, phone, price_iqd }), FAILED);
export const openReservation = (link: string): Promise<BuyerReservation> => request(`${API}/reservations/open`, post({ link }), FAILED);
export const answerReservation = (link: string, bought: boolean): Promise<BuyerReservation> => request(`${API}/reservations/answer`, post({ link, bought }), FAILED);

// This browser remembers its own reservations, so a buyer who comes back finds the code again. Nothing else is kept.
const KEPT = "epicrig-reservations";
const kept = (): Record<string, string> => { try { return JSON.parse(localStorage.getItem(KEPT) ?? "{}") as Record<string, string>; } catch { return {}; } };
export const myReservation = (listing: number): string | undefined => kept()[listing];
export function keepReservation(listing: number, link: string | null): void {
  const { [listing]: _old, ...others } = kept();
  try { localStorage.setItem(KEPT, JSON.stringify(link ? { ...others, [listing]: link } : others)); } catch { /* private mode: the link in the address still works */ }
}
/** The part after # never reaches a server log. */
export const reservationPage = (link: string): string => `reservation.html#${link}`;

export const photoUrl = (path: string): string => `media/${path}`;
export const shopPage = (slug: string): string => `shop.html?shop=${encodeURIComponent(slug)}`;
export const laptopPage = (id: number): string => `laptop.html?id=${id}`;
