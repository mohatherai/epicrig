// The account part of the API (docs/ACCOUNTS.md). The browser holds the sign-in as a cookie that no script can read.
import { API, ApiError, post, request } from "../api.js";
import "./text.js";

export interface Band { min_price_iqd: number; max_price_iqd: number | null; commission_iqd: number }
export interface PlanAmounts { plan: "subscription" | "commission"; monthly_fee_iqd: number | null; commission_bands: Band[] | null }
export type ShopStatus = "waiting" | "active" | "blocked";
export interface MyShop extends PlanAmounts {
  slug: string; name: string; owner_name: string; city: string; address: string | null; whatsapp: string; status: ShopStatus;
  terms_version: number; accepted_at: string; text_en: string; text_ar: string;
}
export interface Me { name: string; phone: string; is_admin: boolean; shop: MyShop | null }
export interface Terms { version: number; text_en: string; text_ar: string; valid_from: string }
export interface OpenInvite extends PlanAmounts { shop_name: string; whatsapp: string; expires_at: string; terms: Terms }
export interface Registration {
  code: string; shop_name: string; owner_name: string; city: string; address?: string; password: string; terms_version: number; language: string; accepted: boolean;
}
export interface InviteRow extends PlanAmounts { invite_id: number; shop_name: string; whatsapp: string; created_at: string; expires_at: string; status: "open" | "used" | "cancelled" | "expired" }
export interface ShopRow extends PlanAmounts {
  shop_id: number; name: string; invited_name: string; owner_name: string; city: string; address: string | null; whatsapp: string; status: ShopStatus;
  created_at: string; terms_version: number; accepted_at: string;
}
export interface NewInvite { code: string; whatsapp: string; expires_at: string }
export interface Settings { commission_bands: Band[]; terms: Terms | null; draft: { text_en: string; text_ar: string } | null }

const FAILED = "That did not work. Check what you wrote.";
const get = <T>(path: string): Promise<T> => request<T>(`${API}${path}`, undefined, FAILED);
const send = <T = void>(path: string, body: object = {}): Promise<T> => request<T>(`${API}${path}`, post(body), FAILED);

export const me = (): Promise<Me> => get("/account/me");
export const signIn = (phone: string, password: string): Promise<Me> => send("/account/sign-in", { phone, password });
export const signOut = (): Promise<void> => send("/account/sign-out");
export const changePassword = (current: string, next: string): Promise<void> => send("/account/password", { current, new: next });
export const openInvite = (code: string): Promise<OpenInvite> => send("/invites/open", { code });
export const register = (form: Registration): Promise<Me> => send("/invites/accept", form);
export const overview = (): Promise<{ shops: ShopRow[]; invites: InviteRow[] }> => get("/admin/overview");
export const invite = (form: { shop_name: string; whatsapp: string; plan: string; monthly_fee_iqd?: number }): Promise<NewInvite> => send("/admin/invites", form);
export const cancelInvite = (id: number): Promise<void> => send(`/admin/invites/${id}/cancel`);
export const activate = (id: number): Promise<void> => send(`/admin/shops/${id}/activate`);
export const block = (id: number): Promise<void> => send(`/admin/shops/${id}/block`);
export const settings = (): Promise<Settings> => get("/admin/settings");
export const saveCommission = (bands: { max_price_iqd: number | null; commission_iqd: number }[]): Promise<Settings> => send("/admin/settings/commission", { bands });
export const publishTerms = (text_en: string, text_ar: string): Promise<Settings> => send("/admin/settings/terms", { text_en, text_ar });

/** Not signed in, or the 12 hours are over. */
export const isSignedOut = (err: unknown): boolean => err instanceof ApiError && err.code === "signed_out";
export const homeOf = (who: Me): string => (who.is_admin ? "admin.html" : "dashboard.html");
