// Everything that talks to the server lives here, so the rest of the page never calls fetch().
// Every failure becomes one ApiError, and userMessage() is the one place that words it.
import type {
  CatalogRequest, CatalogResponse, Estimate, Game, GameArt, Options, PredictRequest, RequirementPage, RequirementQuery,
} from "./types.js";

const NETWORK_MESSAGE = "Could not reach the server. Is it running?";
const SERVER_MESSAGE = "The server had a problem. Your choices are fine: try again in a moment.";
/** Codes with a general sentence of our own. Any other code comes with a sentence written for the visitor. */
const GENERAL = new Set(["validation_error", "unknown_value", "not_found", "method_not_allowed", "request_error", "rate_limited", "payload_too_large"]);
const BUSY_MESSAGE = "Too many requests. Wait a minute, then try again.";

export class ApiError extends Error {
  constructor(
    readonly kind: "network" | "http",
    message: string,
    // The sentence the server sent for a choice it rejected (HTTP 422), if any.
    readonly detail?: string,
    readonly code?: string,
  ) {
    super(message);
  }
}

export async function request<T>(path: string, init: RequestInit | undefined, fallback: string): Promise<T> {
  let res: Response;
  try {
    res = await fetch(path, init);
  } catch {
    throw new ApiError("network", NETWORK_MESSAGE);
  }
  if (!res.ok) {
    const body = (await res.json().catch(() => null)) as { error?: { code?: string; message?: unknown } } | null;
    const { code, message } = body?.error ?? {};
    const spoken = res.status < 500 && code && !GENERAL.has(code) && typeof message === "string" ? message : null;
    throw new ApiError("http", spoken ?? (res.status === 429 ? BUSY_MESSAGE : res.status >= 500 ? SERVER_MESSAGE : fallback),
      code === "unknown_value" && typeof message === "string" ? message : undefined, code);
  }
  return (res.status === 204 ? undefined : await res.json()) as T;
}

export const post = (body: object): RequestInit => ({
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(body),
});

// ---- the backend (docs/ARCHITECTURE.md) ----
export const API = "/api/v2";

interface Named { items: string[] }

let gameList: Promise<Game[]> | null = null;

/** The list of games is asked for once and shared; a failure is forgotten, so "Try again" asks again. */
export function getGames(): Promise<Game[]> {
  gameList ??= request<{ games: Game[] }>(`${API}/games`, undefined, "Could not load the games list.")
    .then((answer) => answer.games)
    .catch((err: unknown) => { gameList = null; throw err; });
  return gameList;
}

const OPTIONS_FAILED = "Could not load options from the server.";

export async function getHardware(): Promise<{ gpus: string[]; cpus: string[] }> {
  const [gpus, cpus] = await Promise.all([request<Named>(`${API}/gpus?limit=5000`, undefined, OPTIONS_FAILED), request<Named>(`${API}/cpus?limit=5000`, undefined, OPTIONS_FAILED)]);
  return { gpus: gpus.items.sort(), cpus: cpus.items.sort() };
}

export async function getOptions(): Promise<Options> {
  const [hardware, menu, games] = await Promise.all([
    getHardware(),
    request<{ resolutions: number[]; settings: string[] }>(`${API}/options`, undefined, OPTIONS_FAILED),
    getGames(),
  ]);
  return {
    ...hardware, resolutions: menu.resolutions, settings: menu.settings,
    games: games.map(({ key, name, steam_appid }) => ({ key, name, steam_appid })).sort((a, b) => a.name.localeCompare(b.name)),
  };
}

const ask = async (body: CatalogRequest | PredictRequest): Promise<Estimate[]> =>
  (await request<{ results: Estimate[] }>(`${API}/fps`, post(body), "Please check your choices.")).results;

export async function predict(req: PredictRequest): Promise<Estimate> {
  const [answer] = await ask(req);
  if (!answer) throw new ApiError("http", "Please check your choices.");
  return answer;
}

/** Every game on one laptop, best first; games without an estimate come last. */
export async function getCatalog(req: CatalogRequest): Promise<CatalogResponse> {
  const [answers] = await Promise.all([ask(req), getGames()]);
  return addGameInfo(answers);
}

/** The year and the Steam number of each game, for its card. */
export async function addGameInfo(answers: Estimate[]): Promise<CatalogResponse> {
  const info = new Map((await getGames()).map((g) => [g.key, g]));
  return answers.map((r) => ({ ...r, year: info.get(r.game_key)?.year ?? null, steam_appid: info.get(r.game_key)?.steam_appid ?? null }));
}

export function getRequirements(query: RequirementQuery): Promise<RequirementPage> {
  const q = new URLSearchParams();
  for (const [name, value] of Object.entries(query)) if (value !== undefined && value !== "") q.set(name, String(value));
  return request<RequirementPage>(`${API}/requirements?${q}`, undefined, "Could not load the games list.");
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

/** True when the server refused a name it does not know (not a network or server problem). */
export const wasRejected = (err: unknown): boolean => err instanceof ApiError && err.detail !== undefined;
