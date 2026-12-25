const NETWORK_MESSAGE = "Could not reach the server. Is it running?";
const SERVER_MESSAGE = "The server had a problem. Your choices are fine: try again in a moment.";
const BUSY_MESSAGE = "Too many requests. Wait a minute, then try again.";
export class ApiError extends Error {
    constructor(kind, message, 
    // The sentence the server sent for a choice it rejected (HTTP 422), if any.
    detail) {
        super(message);
        this.kind = kind;
        this.detail = detail;
    }
}
export async function request(path, init, fallback) {
    let res;
    try {
        res = await fetch(path, init);
    }
    catch {
        throw new ApiError("network", NETWORK_MESSAGE);
    }
    if (!res.ok) {
        const body = (await res.json().catch(() => null));
        const { code, message } = body?.error ?? {};
        throw new ApiError("http", res.status === 429 ? BUSY_MESSAGE : res.status >= 500 ? SERVER_MESSAGE : fallback, code === "unknown_value" && typeof message === "string" ? message : undefined);
    }
    return (await res.json());
}
export const post = (body) => ({
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
});
// ---- /api/v1 (docs/API.md), turned into the shapes the components already use ----
const V1 = "/api/v1";
let gameList = null;
/** The list of games is asked for once and shared; a failure is forgotten, so "Try again" asks again. */
function getGames() {
    gameList ?? (gameList = request(`${V1}/games`, undefined, "Could not load the games list.")
        .then((answer) => answer.games)
        .catch((err) => { gameList = null; throw err; }));
    return gameList;
}
/** The full-coverage model's own requests, loaded only when the server says it is on. Until then null. */
let full = null;
export async function getOptions() {
    const failed = "Could not load options from the server.";
    const [gpus, cpus, menu, games] = await Promise.all([
        request(`${V1}/gpus?limit=1000`, undefined, failed),
        request(`${V1}/cpus?limit=1000`, undefined, failed),
        request(`${V1}/options`, undefined, failed),
        getGames(),
    ]);
    if (menu.full_model) {
        full = await import("./full.js");
        return full.getOptions();
    }
    return {
        gpus: gpus.items.map((g) => g.name).sort(),
        cpus: cpus.items.map((c) => c.name).sort(),
        games: games.map((g) => ({ key: g.game_key, name: g.name })).sort((a, b) => a.name.localeCompare(b.name)),
        resolutions: menu.resolutions,
        settings: menu.settings,
    };
}
const ask = (body) => request(`${V1}/predict`, post(body), "Please check your choices.");
export async function predict(req) {
    if (full)
        return full.predict(req);
    const r = (await ask(req)).results[0];
    if (!r)
        throw new ApiError("http", "Please check your choices.");
    return {
        fps_low: r.fps_low, fps_mid: r.fps_mid, fps_high: r.fps_high,
        likely_low: r.likely_low, likely_high: r.likely_high, game_sample_count: r.game_sample_count, verdict: r.verdict,
        verdict_label: r.verdict_label, warnings: r.details, sample_count: r.sample_count,
        gpu_sample_count: r.gpu_sample_count, confidence: r.confidence, estimate_label: r.label,
        model: r.model, ram_warning: r.ram_note, is_estimate: true,
    };
}
export async function getCatalog(req) {
    if (full)
        return full.getCatalog(req);
    const [prediction, list] = await Promise.all([
        ask(req),
        getGames(),
    ]);
    const info = new Map(list.map((g) => [g.game_key, g]));
    return prediction.results.map((r) => ({
        game_key: r.game_key, display_name: r.game_name, steam_release_year: info.get(r.game_key)?.steam_release_year ?? null,
        status: "ok", fps_low: r.fps_low, fps_mid: r.fps_mid, fps_high: r.fps_high,
        likely_low: r.likely_low, likely_high: r.likely_high, game_sample_count: r.game_sample_count, verdict: r.verdict,
        verdict_label: r.verdict_label, sample_count: r.sample_count, confidence: r.confidence,
        estimate_label: r.label, ram_warning: r.ram_note, notes: r.details,
    }));
}
export async function getSettings(req) {
    const answer = await request(`${V1}/settings`, post(req), "Could not load the best settings.");
    return full ? full.reword(answer) : answer;
}
export const getSettingOptions = (req) => request(`${V1}/settings/options`, post(req), "Could not load the option table.");
export function getRequirements(query) {
    const q = new URLSearchParams();
    for (const [name, value] of Object.entries(query))
        if (value !== undefined && value !== "")
            q.set(name, String(value));
    return request(`${V1}/requirements?${q}`, undefined, "Could not load the games list.");
}
// The pictures are an extra: if the file is missing, every card simply shows its placeholder.
export async function getGameArt() {
    try {
        const file = await request("assets/game-art.json", undefined, "No game art.");
        return file.games;
    }
    catch {
        return {};
    }
}
/** The sentence to show a person for any failed request. */
export function userMessage(err) {
    return err instanceof ApiError ? (err.detail ?? err.message) : "Something went wrong.";
}
/** True when the server refused a name it does not know (not a network or server problem). */
export const wasRejected = (err) => err instanceof ApiError && err.detail !== undefined;
/** True when the server says it has no performance number for this graphics card. */
export const hasNoPerformanceData = (err) => err instanceof ApiError && (err.detail?.startsWith("No performance number") ?? false);
