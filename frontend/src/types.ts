// Shapes of what the backend sends and receives (docs/API.md),
// plus the page's own state types. If the backend changes a field, change it here
// first: the compiler then points to every place that needs updating.

export type Verdict = "smooth" | "playable" | "borderline" | "unknown" | "poor";
export type Confidence = "low" | "medium" | "high";       // high: only from the full-coverage model
/** Set only on answers of the full-coverage model (full.ts). Then fps_mid is given for high confidence only. */
export interface FullEvidence { tests_of_card: number | null }

export interface Options {
  gpus: string[];
  cpus: string[];
  games: { key: string; name: string }[];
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
// "Best settings" needs the machine and the game only; the target (30 FPS) is fixed.
export type SettingsRequest = Pick<PredictRequest, "gpu" | "cpu" | "game">;

export interface PredictResponse {
  fps_low: number | null;            // null = no estimate; only the full-coverage model answers that
  fps_mid: number | null;
  fps_high: number | null;
  likely_low: number | null;         // the inner band; null when the older model answered
  likely_high: number | null;
  verdict: Verdict | null;
  verdict_label: string;
  warnings: string[];
  sample_count: number | null;       // trusted measurements of this exact setup; null = unknown
  gpu_sample_count: number | null;
  game_sample_count: number | null;  // this graphics card in this game, any settings
  confidence: Confidence | null;
  estimate_label: string;
  model: "old" | "v2" | "full";
  ram_warning: string | null;
  is_estimate: boolean;
  full?: FullEvidence;
}

export interface GameCard {
  game_key: string;
  display_name: string;
  steam_release_year: number | null;
  status: "ok" | "no_estimate";
  fps_low: number | null;
  fps_mid: number | null;
  fps_high: number | null;
  likely_low: number | null;
  likely_high: number | null;
  verdict: Verdict | null;
  verdict_label: string | null;
  sample_count: number | null;
  game_sample_count: number | null;
  confidence: Confidence | null;
  estimate_label: string | null;
  ram_warning: string | null;
  notes: string[];                   // what the server says about this answer
  full?: FullEvidence;
}

export type CatalogResponse = GameCard[];

export interface SettingsResponse {
  status: "ok" | "approximate" | "no_solution";
  resolution: number | null;
  setting: string | null;
  fps_low_estimate: number | null;
  middle_fps: number | null;
  website_low_fps: number | null;
  pso_point: { resolution: number; setting: number; fps_low_estimate: number };
  fits_agreeing: number;
  fits_total: number;
  notes: string[];
  is_estimate: boolean;
}

// One of the 12 menu options and what each model says about it (shown only when none passes both).
export interface OptionRow {
  resolution: number;
  setting: string;
  equation_low_fps: number;
  equation_ok: boolean;
  website_low_fps: number;
  website_ok: boolean;
}

// frontend/assets/game-art.json: which picture belongs to which game, and where it came from.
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
  measured_game_key: string | null;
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
  | { status: "error"; message: string }
  | { status: "hidden" };

export interface SettingsView {
  answer: SettingsResponse;
  options: OptionRow[];
}

export type Tone = "best" | "good" | "warn" | "fail" | "neutral";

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
  estimate: Remote<PredictResponse>;
  catalog: Remote<CatalogResponse>;
  settings: Remote<SettingsView>;
  art: GameArt;
  needs: Record<string, RequirementGame>;   // store-page requirements of the measured games, by game_key
}
