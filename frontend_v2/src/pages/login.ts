import { homeOf, me, signIn } from "../account/api.js";
import { mountShow, onSubmit, value } from "../account/form.js";
import { mountShell } from "../components/shell.js";
import { byId } from "../utils/dom.js";

mountShell();
mountShow(byId("show"), "password");
onSubmit(byId("login-form"), async () => {
  location.replace(homeOf(await signIn(value("phone"), byId<HTMLInputElement>("password").value)));
});
void me().then((who) => location.replace(homeOf(who))).catch(() => undefined);      // already signed in
