// What happens when the form is sent: three requests start together, each one fills its own state slice.
import { getCatalog, getRequirements, getSettingOptions, getSettings, hasNoPerformanceData, predict, userMessage } from "./api.js";
import { isConsistent } from "./components/settingsPanel.js";
import { getState, notify, setState } from "./state.js";
import type { PredictRequest } from "./types.js";

const SLOW_AFTER_MS = 4000;                      // after this long we tell the person we are still working

async function runEstimate(choice: PredictRequest): Promise<void> {
  try {
    setState({ estimate: { status: "ready", data: await predict(choice) } });
  } catch (err) {
    const message = userMessage(err);
    setState({ estimate: { status: "error", message } });
    notify("fail", message);
  }
}

async function runCatalog({ game: _game, ...machine }: PredictRequest): Promise<void> {
  try {
    setState({ catalog: { status: "ready", data: await getCatalog(machine) } });
  } catch {
    setState({ catalog: { status: "error", message: "Could not load the games list." } });
  }
}

// An extra: store-page requirements for the measured games. Without them the cards simply have no chips.
async function runNeeds({ gpu, cpu, ram_gb }: PredictRequest): Promise<void> {
  try {
    const { items } = await getRequirements({ gpu, cpu, ...(ram_gb ? { ram_gb } : {}), measured: true, page_size: 50 });
    setState({ needs: Object.fromEntries(items.map((game) => [game.measured_game_key, game])) });
  } catch { /* shown without chips */ }
}

// An extra: if it fails, the section is hidden (or says why) and the rest of the page is unaffected.
async function runSettings({ gpu, cpu, game }: PredictRequest): Promise<void> {
  const request = { gpu, cpu, game };
  try {
    const answer = await getSettings(request);
    if (!isConsistent(answer)) {
      setState({ settings: { status: "hidden" } });
      return;
    }
    // The table is only needed when nothing passes; if it cannot be loaded, the card is shown without it.
    const options = answer.status === "no_solution" ? await getSettingOptions(request).catch(() => []) : [];
    setState({ settings: { status: "ready", data: { answer, options } } });
  } catch (err) {
    setState({
      settings: hasNoPerformanceData(err)
        ? { status: "error", message: userMessage(err) }
        : { status: "hidden" },
    });
  }
}

/** All three start at once. The button stays busy until all finish, so old answers can't overwrite new ones. */
export async function runAll(choice: PredictRequest): Promise<void> {
  setState({
    busy: true, slow: false, lastChoice: choice, needs: {},
    estimate: { status: "loading" }, catalog: { status: "loading" }, settings: { status: "loading" },
  });
  const slowTimer = window.setTimeout(() => setState({ slow: true }), SLOW_AFTER_MS);
  await Promise.all([runEstimate(choice), runCatalog(choice), runSettings(choice), runNeeds(choice)]);
  window.clearTimeout(slowTimer);
  setState({ busy: false, slow: false });
}

/** "Try again": repeat the last choice. */
export function retry(): void {
  const { lastChoice, busy } = getState();
  if (lastChoice && !busy) void runAll(lastChoice);
}
