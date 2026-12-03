// Everything that talks to the server lives here, so the rest of the page never calls fetch().
// Every failure becomes one ApiError, and userMessage() is the one place that words it.
import type {
  CatalogRequest, CatalogResponse, GameArt, OptionRow, Options, PredictRequest, PredictResponse,
  SettingsRequest, SettingsResponse,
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
    const body = (await res.json().catch(() => null)) as { detail?: unknown } | null;
    throw new ApiError("http", fallback, typeof body?.detail === "string" ? body.detail : undefined);
  }
  return (await res.json()) as T;
}

const post = (body: object): RequestInit => ({
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(body),
});

export const getOptions = () =>
  request<Options>("/api/options", undefined, "Could not load options from the server.");

export const predict = (req: PredictRequest) =>
  request<PredictResponse>("/api/predict", post(req), "Please check your choices.");

export function getCatalog(req: CatalogRequest): Promise<CatalogResponse> {
  const query = new URLSearchParams({
    gpu: req.gpu, cpu: req.cpu, resolution: String(req.resolution), setting: req.setting,
  });
  return request<CatalogResponse>(`/api/catalog?${query}`, undefined, "Could not load the games catalog.");
}

export const getSettings = (req: SettingsRequest) =>
  request<SettingsResponse>("/api/settings", post(req), "Could not load the best settings.");

export const getSettingOptions = (req: SettingsRequest) =>
  request<OptionRow[]>("/api/settings/options", post(req), "Could not load the option table.");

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
