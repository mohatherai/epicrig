// A private seller makes a free account. EpicRig checks the phone before anything can be added.
import { homeOf, me, registerSeller } from "../account/api.js";
import { mark, mountShow, onSubmit, value, Wrong } from "../account/form.js";
import { mountShell } from "../components/shell.js";
import { byId } from "../utils/dom.js";

mountShell();
mountShow(byId("show"), "new", "again");
const first = byId<HTMLInputElement>("new"), again = byId<HTMLInputElement>("again");
onSubmit(byId("sell-form"), async () => {
  if (first.value !== again.value) { mark(again, true); throw new Wrong("ac.differ"); }
  location.replace(homeOf(await registerSeller({ name: value("name"), city: value("city"), phone: value("phone"), password: first.value, agreed: byId<HTMLInputElement>("agreed").checked })));
});
void me().then((who) => { if (who.seller) location.replace(homeOf(who)); }).catch(() => undefined);      // already registered
