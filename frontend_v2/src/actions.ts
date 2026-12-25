// What happens when the form is sent: three requests start together, each one fills its own state slice.
import { getCatalog, getRequirements, predict, userMessage } from "./api.js";
import { getState, setState } from "./state.js";
import type { PredictRequest, RequirementPage } from "./types.js";

const SLOW_AFTER_MS = 4000;                      // after this long we tell the person we are still working

async function runEstimate(choice: PredictRequest): Promise<void> {
  try {
    setState({ estimate: { status: "ready", data: await predict(choice) } });
  } catch (err) {
    setState({ estimate: { status: "error", message: userMessage(err) } });
  }
}

async function runCatalog({ game: _game, ...machine }: PredictRequest): Promise<void> {
  try {
    setState({ catalog: { status: "ready", data: await getCatalog(machine) } });
  } catch (err) {
    setState({ catalog: { status: "error", message: userMessage(err) } });
  }
}

// An extra: store-page requirements for the games with an estimate. Without them the cards simply have no chips.
async function runNeeds({ gpu, cpu, ram_gb }: PredictRequest): Promise<void> {
  try {
    const page = (n: number): Promise<RequirementPage> => getRequirements({ gpu, cpu, ...(ram_gb ? { ram_gb } : {}), measured: true, page_size: 50, page: n });
    const first = await page(1), rest = await Promise.all(Array.from({ length: Math.max(0, first.pages - 1) }, (_, i) => page(i + 2)));
    setState({ needs: Object.fromEntries([first, ...rest].flatMap(({ items }) => items).map((game) => [game.fps_game_key, game])) });
  } catch { /* shown without chips */ }
}

/** All three start at once. The button stays busy until all finish, so old answers can't overwrite new ones. */
export async function runAll(choice: PredictRequest): Promise<void> {
  setState({
    busy: true, slow: false, lastChoice: choice, needs: {},
    estimate: { status: "loading" }, catalog: { status: "loading" },
  });
  const slowTimer = window.setTimeout(() => setState({ slow: true }), SLOW_AFTER_MS);
  await Promise.all([runEstimate(choice), runCatalog(choice), runNeeds(choice)]);
  window.clearTimeout(slowTimer);
  setState({ busy: false, slow: false });
}

/** "Try again": repeat the last choice. */
export function retry(): void {
  const { lastChoice, busy } = getState();
  if (lastChoice && !busy) void runAll(lastChoice);
}
