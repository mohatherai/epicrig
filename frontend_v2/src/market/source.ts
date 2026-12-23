// The market is closed: every question is answered with "nothing". Later this file calls /api/v1/market/*.
import type { MarketSource } from "./types.js";

export const source: MarketSource = {
  open: false,
  laptops: () => Promise.resolve({ total: 0, items: [] }),
  laptop: () => Promise.resolve(null),
  saleCode: () => Promise.resolve(null),
};

/** Every address of the market in one place, so pages can move without a hunt for links. */
export const routes = {
  market: (): string => "shops.html",
  shop: (id: string): string => `shop.html?id=${encodeURIComponent(id)}`,
  laptop: (id: string): string => `laptop.html?id=${encodeURIComponent(id)}`,
  dashboard: (): string => "dashboard.html",
};
