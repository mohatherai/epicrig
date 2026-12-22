const NETWORK_MESSAGE = "Could not reach the server. Is it running?";
export class ApiError extends Error {
    constructor(kind, message, 
    // The sentence the server sent for a choice it rejected (HTTP 422), if any.
    detail) {
        super(message);
        this.kind = kind;
        this.detail = detail;
    }
}
async function request(path, init, fallback) {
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
        throw new ApiError("http", fallback, code === "unknown_value" && typeof message === "string" ? message : undefined);
    }
    return (await res.json());
}
const post = (body) => ({
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
});
// ---- /api/v1 (docs/API.md), turned into the shapes the components already use ----
const V1 = "/api/v1";
export async function getOptions() {
    const failed = "Could not load options from the server.";
    const [gpus, cpus, menu] = await Promise.all([
        request(`${V1}/gpus?limit=1000`, undefined, failed),
        request(`${V1}/cpus?limit=1000`, undefined, failed),
        request(`${V1}/options`, undefined, failed),
    ]);
    // The games list needs the database.
    const games = await request(`${V1}/games`, undefined, failed);
    return {
        gpus: gpus.items.map((g) => g.name).sort(),
        cpus: cpus.items.map((c) => c.name).sort(),
        games: games.games.map((g) => ({ key: g.game_key, name: g.name })).sort((a, b) => a.name.localeCompare(b.name)),
        resolutions: menu.resolutions,
        settings: menu.settings,
    };
}
const ask = (body) => request(`${V1}/predict`, post(body), "Please check your choices.");
export async function predict(req) {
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
    const [prediction, list] = await Promise.all([
        ask(req),
        request(`${V1}/games`, undefined, "Could not load the games catalog."),
    ]);
    const info = new Map(list.games.map((g) => [g.game_key, g]));
    const cards = prediction.results.map((r) => {
        const game = info.get(r.game_key);
        return {
            game_key: r.game_key, display_name: r.game_name, steam_release_year: game?.steam_release_year ?? null,
            genre: game?.genre ?? null, genre_reliable: game?.genre_reliable ?? false, description: game?.description ?? null, age_rating: game?.age_rating ?? null,
            status: "ok", fps_low: r.fps_low, fps_mid: r.fps_mid, fps_high: r.fps_high,
            likely_low: r.likely_low, likely_high: r.likely_high, game_sample_count: r.game_sample_count, verdict: r.verdict,
            verdict_label: r.verdict_label, sample_count: r.sample_count, confidence: r.confidence,
            estimate_label: r.label, ram_warning: r.ram_note,
        };
    });
    return { cards, warnings: [...new Set(prediction.results.flatMap((r) => r.details))] };
}
export const getSettings = (req) => request(`${V1}/settings`, post(req), "Could not load the best settings.");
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
/** True when the server says it has no performance number for this graphics card. */
export const hasNoPerformanceData = (err) => err instanceof ApiError && (err.detail?.startsWith("No performance number") ?? false);
