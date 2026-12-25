// The shapes the marketplace will use (docs/MARKETPLACE_DATA_MODEL.md). Nothing here is served yet.
export interface Laptop {
  id: string;
  name: string;
  image: string | null;
  gpu: string;                     // names from /api/v2/gpus and /cpus, so the FPS estimate can be asked for
  cpu: string;
  ram_gb: number;
  storage_gb: number;
  screen: string;
  condition: "new" | "used" | "refurbished";
  price_iqd: number;
  shop: { id: string; name: string; city: string; whatsapp: string | null };
}
export interface LaptopQuery { max_price?: number; game?: string; city?: string; sort?: string; page?: number }
export interface LaptopPage { total: number; items: Laptop[] }

/** The one door to marketplace data. Components never fetch: replace `source` when the API exists. */
export interface MarketSource {
  open: boolean;
  laptops(query: LaptopQuery): Promise<LaptopPage>;
  laptop(id: string): Promise<Laptop | null>;
  saleCode(laptopId: string): Promise<string | null>;
}
