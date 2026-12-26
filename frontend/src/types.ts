// Shapes of what the backend sends and receives (docs/ARCHITECTURE.md),
// plus the page's own state types. If the backend changes a field, change it here
// first: the compiler then points to every place that needs updating.

export type Verdict = "smooth" | "playable" | "borderline" | "unknown" | "poor";
export type Confidence = "high" | "medium" | "low" | "none";

export interface Options {
  gpus: string[];
  cpus: string[];
  games: { key: string; name: string; steam_appid: number | null }[];
  resolutions: number[];
  settings: string[];
}

export interface PredictRequest {
  gpu: string;
  cpu: string;
  game: string;
  resolution: number;
  setting: string;
  ram_gb?: number;
}

// The catalog asks for every game, so it sends everything except the game.
export type CatalogRequest = Omit<PredictRequest, "game">;

/** One answer. Without an estimate (confidence "none") the three FPS fields and the verdict are null and details says why. */
export interface Estimate {
  game_key: string;
  game_name: string;
  confidence: Confidence;
  fps_low: number | null;
  fps_high: number | null;
  fps_likely: number | null;         // one single number, only with high confidence
  verdict: Verdict | null;
  tests_of_card_in_game: number;     // independent tests of this graphics card in this game, any settings
  tests_of_card: number;             // the same in all games
  details: string[];                 // what the server says about this answer
  ram_note: string | null;
}
/** An answer that has numbers. */
export type Given = Estimate & { fps_low: number; fps_high: number; verdict: Verdict };
export const isGiven = <T extends Estimate>(r: T): r is T & Given => r.fps_low !== null && r.fps_high !== null && r.verdict !== null;

export interface Game { key: string; name: string; steam_appid: number | null; year: number | null }
export type GameCard = Estimate & { year: number | null; steam_appid: number | null };
export type CatalogResponse = GameCard[];

// public/assets/game-art.json: which picture belongs to which game, and where it came from.
export interface GameArtEntry {
  image: string | null;
  width?: number;
  height?: number;
  steam_app_id: number | null;
  source: string | null;
  credit: string | null;
  reason: string | null;
}
export type GameArt = Record<string, GameArtEntry>;

// ---- requirements check (GET /requirements): never an FPS number ----
export type CheckStatus = "recommended" | "minimum" | "below" | "cannot_tell";
export interface RequirementPart {
  part: "gpu" | "cpu" | "ram";
  yours: string | null;
  minimum: string | null;
  recommended: string | null;
  minimum_ok: boolean | null;              // null = cannot tell
  recommended_ok: boolean | null;
}
export interface RequirementGame {
  steam_appid: number;
  name: string;
  steam_release_year: number | null;
  fps_game_key: string | null;           // set when the Check page has an estimate for it
  status: CheckStatus | null;
  status_label: string | null;
  reason: string | null;
  tier: "light" | "medium_or_heavier" | null;   // estimated from the requirements, never measured
  tier_label: string | null;
  parts: RequirementPart[];
}
export interface RequirementPage {
  label: string;
  total: number;
  page: number;
  page_size: number;
  pages: number;
  items: RequirementGame[];
}
export interface RequirementQuery {
  gpu?: string;
  cpu?: string;
  ram_gb?: number;
  q?: string;
  status?: string;
  year_from?: number;
  measured?: boolean;
  sort?: string;
  page?: number;
  page_size?: number;
}

// ---- page state ----
export type Remote<T> =
  | { status: "idle" }
  | { status: "loading" }
  | { status: "ready"; data: T }
  | { status: "error"; message: string };

export type Tone = "hot" | "best" | "good" | "warn" | "fail" | "neutral";

export interface ToastMessage {
  id: number;
  tone: Tone;
  message: string;
}

export interface AppState {
  busy: boolean;
  slow: boolean;                           // the work is taking longer than usual
  lastChoice: PredictRequest | null;       // what "Try again" repeats
  toast: ToastMessage | null;
  estimate: Remote<Estimate>;
  catalog: Remote<CatalogResponse>;
  art: GameArt;
  needs: Record<string, RequirementGame>;   // store-page requirements of the measured games, by game_key
}
