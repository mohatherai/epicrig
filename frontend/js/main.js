// Entry point: build the components, then load the lists and the game pictures.
import { retry, runAll } from "./actions.js";
import { getGameArt, getOptions, userMessage } from "./api.js";
import { mountCatalog } from "./components/catalog.js";
import { mountCompare } from "./components/compare.js";
import { mountEstimateForm } from "./components/estimateForm.js";
import { mountExample } from "./components/example.js";
import { mountHero } from "./components/hero.js";
import { mountLibrary } from "./components/library.js";
import { mountResultCard } from "./components/resultCard.js";
import { mountSettings } from "./components/settingsPanel.js";
import { mountTerms } from "./components/term.js";
import { mountToasts } from "./components/toast.js";
import { mountLanguage } from "./i18n.js";
import { mountIcons } from "./icons.js";
import { readLink, writeLink } from "./share.js";
import { getState, notify, setState } from "./state.js";
mountIcons();
mountLanguage(document.getElementById("lang"));
mountHero();
mountToasts();
mountTerms();
const compare = mountCompare();
const form = mountEstimateForm((choice) => {
    writeLink(choice, compare.other());
    void runAll(choice);
});
function loadOptions() {
    getOptions()
        .then((options) => {
        form.fill(options);
        compare.fill(options.gpus, options.cpus);
        if (!getState().lastChoice) { // a shared link repeats its check once
            const link = readLink();
            if (link.other)
                compare.start(link.other);
            form.use(link.choice);
        }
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
mountLibrary();
mountExample();
loadOptions();
getGameArt().then((art) => setState({ art }));
