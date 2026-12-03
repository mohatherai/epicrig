// Entry point: build the components, then load the lists and the game pictures.
import { retry, runAll } from "./actions.js";
import { getGameArt, getOptions, userMessage } from "./api.js";
import { mountCatalog } from "./components/catalog.js";
import { mountEstimateForm } from "./components/estimateForm.js";
import { mountHero } from "./components/hero.js";
import { mountResultCard } from "./components/resultCard.js";
import { mountSettings } from "./components/settingsPanel.js";
import { mountToasts } from "./components/toast.js";
import { mountIcons } from "./icons.js";
import { getState, notify, setState } from "./state.js";
mountIcons();
mountHero();
mountToasts();
const form = mountEstimateForm(runAll);
function loadOptions() {
    getOptions()
        .then((options) => {
        form.fill(options);
        if (getState().estimate.status === "error")
            setState({ estimate: { status: "idle" } }); // the lists are back
    })
        .catch((err) => {
        const message = userMessage(err);
        setState({ estimate: { status: "error", message } });
        notify("fail", message);
    });
}
// "Try again" repeats the last estimate, or reloads the lists if they never arrived.
const tryAgain = () => (getState().lastChoice ? retry() : loadOptions());
mountResultCard(tryAgain);
mountCatalog(tryAgain);
mountSettings(tryAgain);
loadOptions();
getGameArt().then((art) => setState({ art }));
