// Everything that talks to the server lives here, so the rest of the page never calls fetch().
// Every failure becomes one ApiError, and userMessage() is the one place that words it.
import type {
  CatalogRequest, CatalogResponse, Confidence, GameArt, OptionRow, Options, PredictRequest, PredictResponse,
  RequirementPage, RequirementQuery, SettingsRequest, SettingsResponse, Verdict,
} from "./types.js";

const NETWORK_MESSAGE = "Could not reach the server. Is it running?";

export class ApiError extends Error {
  constructor(
    readonly kind: "network" | "http",
    message: string,
    // The sentence the server sent for a choice it rejected (HTTP 422), if any.
    readonly detail?: string,
  ) {
    super(message);
  }
}

async function request<T>(path: string, init: RequestInit | undefined, fallback: string): Promise<T> {
  let res: Response;
  try {
    res = await fetch(path, init);
  } catch {
    throw new ApiError("network", NETWORK_MESSAGE);
  }
  if (!res.ok) {
    const body = (await res.json().catch(() => null)) as { error?: { code?: string; message?: unknown } } | null;
    const { code, message } = body?.error ?? {};
    throw new ApiError("http", fallback,
      code === "unknown_value" && typeof message === "string" ? message : undefined);
  }
  return (await res.json()) as T;
}

const post = (body: object): RequestInit => ({
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(body),
});

// ---- /api/v1 (docs/API.md), turned into the shapes the components already use ----
const V1 = "/api/v1";

interface ApiGame {
  game_key: string; name: string; steam_release_year: number | null; genre: string | null; genre_reliable: boolean;
  description: string | null; age_rating: string | null;
}
interface ApiResult {
  game_key: string; game_name: string; fps_low: number; fps_mid: number; fps_high: number;
  verdict: Verdict; verdict_label: string; confidence: Confidence; sample_count: number | null;
  likely_low: number | null; likely_high: number | null; game_sample_count: number | null;
  gpu_sample_count: number | null; label: string; model: "old" | "v2"; details: string[]; ram_note: string | null;
}
interface ApiPrediction { results: ApiResult[] }
interface Named { items: { name: string }[] }

export async function getOptions(): Promise<Options> {
  const failed = "Could not load options from the server.";
  const [gpus, cpus, menu] = await Promise.all([
    request<Named>(`${V1}/gpus?limit=1000`, undefined, failed),
    request<Named>(`${V1}/cpus?limit=1000`, undefined, failed),
    request<{ resolutions: number[]; settings: string[] }>(`${V1}/options`, undefined, failed),
  ]);
  // The games list needs the database.
  const games = await request<{ games: ApiGame[] }>(`${V1}/games`, undefined, failed);
  return {
    gpus: gpus.items.map((g) => g.name).sort(),
    cpus: cpus.items.map((c) => c.name).sort(),
    games: games.games.map((g) => ({ key: g.game_key, name: g.name })).sort((a, b) => a.name.localeCompare(b.name)),
    resolutions: menu.resolutions,
    settings: menu.settings,
  };
}

const ask = (body: CatalogRequest | PredictRequest): Promise<ApiPrediction> =>
  request<ApiPrediction>(`${V1}/predict`, post(body), "Please check your choices.");

export async function predict(req: PredictRequest): Promise<PredictResponse> {
  const r = (await ask(req)).results[0];
  if (!r) throw new ApiError("http", "Please check your choices.");
  return {
    fps_low: r.fps_low, fps_mid: r.fps_mid, fps_high: r.fps_high,
    likely_low: r.likely_low, likely_high: r.likely_high, game_sample_count: r.game_sample_count, verdict: r.verdict,
    verdict_label: r.verdict_label, warnings: r.details, sample_count: r.sample_count,
    gpu_sample_count: r.gpu_sample_count, confidence: r.confidence, estimate_label: r.label,
    model: r.model, ram_warning: r.ram_note, is_estimate: true,
  };
}

export async function getCatalog(req: CatalogRequest): Promise<CatalogResponse> {
  const [prediction, list] = await Promise.all([
    ask(req),
    request<{ games: ApiGame[] }>(`${V1}/games`, undefined, "Could not load the games catalog."),
  ]);
  const info = new Map(list.games.map((g) => [g.game_key, g]));
  const cards = prediction.results.map((r) => {
    const game = info.get(r.game_key);
    return {
      game_key: r.game_key, display_name: r.game_name, steam_release_year: game?.steam_release_year ?? null,
      genre: game?.genre ?? null, genre_reliable: game?.genre_reliable ?? false, description: game?.description ?? null, age_rating: game?.age_rating ?? null,
      status: "ok" as const, fps_low: r.fps_low, fps_mid: r.fps_mid, fps_high: r.fps_high,
    likely_low: r.likely_low, likely_high: r.likely_high, game_sample_count: r.game_sample_count, verdict: r.verdict,
      verdict_label: r.verdict_label, sample_count: r.sample_count, confidence: r.confidence,
      estimate_label: r.label, ram_warning: r.ram_note,
    };
  });
  return { cards, warnings: [...new Set(prediction.results.flatMap((r) => r.details))] };
}

export const getSettings = (req: SettingsRequest) =>
  request<SettingsResponse>(`${V1}/settings`, post(req), "Could not load the best settings.");

export const getSettingOptions = (req: SettingsRequest) =>
  request<OptionRow[]>(`${V1}/settings/options`, post(req), "Could not load the option table.");

export function getRequirements(query: RequirementQuery): Promise<RequirementPage> {
  const q = new URLSearchParams();
  for (const [name, value] of Object.entries(query)) if (value !== undefined && value !== "") q.set(name, String(value));
  return request<RequirementPage>(`${V1}/requirements?${q}`, undefined, "Could not load the games list.");
}

// The pictures are an extra: if the file is missing, every card simply shows its placeholder.
export async function getGameArt(): Promise<GameArt> {
  try {
    const file = await request<{ games: GameArt }>("assets/game-art.json", undefined, "No game art.");
    return file.games;
  } catch {
    return {};
  }
}

/** The sentence to show a person for any failed request. */
export function userMessage(err: unknown): string {
  return err instanceof ApiError ? (err.detail ?? err.message) : "Something went wrong.";
}

/** True when the server says it has no performance number for this graphics card. */
export const hasNoPerformanceData = (err: unknown): boolean =>
  err instanceof ApiError && (err.detail?.startsWith("No performance number") ?? false);
