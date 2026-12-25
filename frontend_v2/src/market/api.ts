// The public side of the shops (docs/NEW_BACKEND.md).
import { addGameInfo, API, request } from "../api.js";
import type { CatalogResponse, Estimate } from "../types.js";
import "./text.js";

export interface Strength { games_at_30: number | null; games_estimated: number }
export interface Listing extends Strength {
  listing_id: number; title: string; condition: "new" | "used"; gpu_name: string; cpu_name: string; ram_gb: number;
  storage_gb: number | null; storage_type: string | null; screen_inches: number | null; screen_resolution: string | null; refresh_hz: number | null;
  warranty_months: number | null; description: string | null; price_iqd: number; price_updated_at: string;
  shop_slug: string | null; shop_name: string | null; photos: string[];
}
export interface ShopCard { slug: string; name: string; city: string }
export interface Shop extends ShopCard { address: string | null; whatsapp: string; listings: Listing[] }

const FAILED = "Could not load this page.";
export const getShops = (): Promise<ShopCard[]> => request(`${API}/shops`, undefined, FAILED);
export const getShop = (slug: string): Promise<Shop> => request(`${API}/shops/${encodeURIComponent(slug)}`, undefined, FAILED);
export const getListing = (id: string): Promise<Listing> => request(`${API}/listings/${encodeURIComponent(id)}`, undefined, FAILED);

export async function getListingFps(id: number, resolution: number, setting: string): Promise<Strength & { games: CatalogResponse }> {
  const answer = await request<Strength & { results: Estimate[] }>(`${API}/listings/${id}/fps?resolution=${resolution}&setting=${setting}`, undefined, FAILED);
  return { ...answer, games: await addGameInfo(answer.results) };
}
export const getQuality = (): Promise<{ resolutions: number[]; settings: string[] }> => request(`${API}/options`, undefined, FAILED);

export const photoUrl = (path: string): string => `media/${path}`;
export const shopPage = (slug: string): string => `shop.html?shop=${encodeURIComponent(slug)}`;
export const laptopPage = (id: number): string => `laptop.html?id=${id}`;
