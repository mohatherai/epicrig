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
        throw new ApiError("http", fallback, typeof body?.detail === "string" ? body.detail : undefined);
    }
    return (await res.json());
}
const post = (body) => ({
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
});
export const getOptions = () => request("/api/options", undefined, "Could not load options from the server.");
export const predict = (req) => request("/api/predict", post(req), "Please check your choices.");
export function getCatalog(req) {
    const query = new URLSearchParams({
        gpu: req.gpu, cpu: req.cpu, resolution: String(req.resolution), setting: req.setting,
    });
    return request(`/api/catalog?${query}`, undefined, "Could not load the games catalog.");
}
export const getSettings = (req) => request("/api/settings", post(req), "Could not load the best settings.");
export const getSettingOptions = (req) => request("/api/settings/options", post(req), "Could not load the option table.");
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
