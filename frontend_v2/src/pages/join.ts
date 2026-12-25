// The invite link: join.html#code. The part after # never reaches a server log; opening the page does not use the link up.
import { openInvite, register, type OpenInvite } from "../account/api.js";
import { mountShow, onSubmit, value, Wrong } from "../account/form.js";
import { date, planRows, termsText } from "../account/parts.js";
import { ApiError, userMessage } from "../api.js";
import { failure } from "../components/message.js";
import { mountShell } from "../components/shell.js";
import { getLang, onLang, t } from "../i18n.js";
import { byId } from "../utils/dom.js";

mountShell();
const code = location.hash.slice(1), form = byId<HTMLFormElement>("join-form"), message = byId("join-message");
let invite: OpenInvite | null = null;

function draw(): void {
  if (!invite) return;
  byId("join-until").textContent = t("jo.until", { date: date(invite.expires_at) });
  byId("join-plan").replaceChildren(...planRows(invite));
  byId("join-terms").textContent = termsText(invite.terms);
  byId("join-version").textContent = t("pl.version", { n: invite.terms.version });
}
onLang(draw);

async function open(): Promise<void> {
  message.replaceChildren();
  try {
    invite = await openInvite(code.padEnd(20, "-"));
    const shop = byId<HTMLInputElement>("shop");
    shop.value ||= invite.shop_name;
    byId<HTMLInputElement>("phone").value = `+${invite.whatsapp}`;
    form.hidden = false;
    draw();
  } catch (err) {
    form.hidden = true;
    if (err instanceof ApiError && (err.code === "link_invalid" || err.code === "validation_error")) byId("join-bad").hidden = false;
    else message.replaceChildren(failure(userMessage(err), () => void open()));
  }
}

mountShow(byId("show"), "new", "again");
onSubmit(form, async () => {
  if (!invite) return;
  const password = byId<HTMLInputElement>("new").value, address = value("address");
  if (password !== byId<HTMLInputElement>("again").value) throw new Wrong("ac.differ");
  try {
    await register({
      code, shop_name: value("shop"), owner_name: value("owner"), city: value("city"), ...(address ? { address } : {}), password,
      terms_version: invite.terms.version, language: getLang(), accepted: byId<HTMLInputElement>("accept").checked,
    });
  } catch (err) {
    if (err instanceof ApiError && err.code === "terms_changed") { byId<HTMLInputElement>("accept").checked = false; void open(); }
    throw err;
  }
  location.replace("dashboard.html");
});
void open();
