// The account part of the API (docs/ACCOUNTS.md). The browser holds the sign-in as a cookie that no script can read.
import { API, ApiError, post, request } from "../api.js";
import type { Reserved } from "../market/api.js";
import "./text.js";
import "../market/text.js";

export interface Band { min_price_iqd: number; max_price_iqd: number | null; commission_iqd: number }
export interface PlanAmounts { plan: "subscription" | "commission"; monthly_fee_iqd: number | null; commission_bands: Band[] | null }
export type ShopStatus = "waiting" | "active" | "blocked";
/** ends_at: null while nobody gave notice. */
export interface Ending { ends_at: string | null; ended_by: "shop" | "epicrig" | null; ended: boolean; owed_iqd: number }
export interface MyShop extends PlanAmounts, Ending {
  slug: string; name: string; owner_name: string; city: string; address: string | null; whatsapp: string; status: ShopStatus;
  terms_version: number; accepted_at: string; text_en: string; text_ar: string; buyer_reward: string | null;
}
/** featured_price_iqd: null while no price is decided; then nobody can ask. */
export interface SellerRules { listing_limit: number; listing_days: number; featured_price_iqd: number | null; featured_days: number | null }
export interface Seller extends SellerRules { city: string | null; status: ShopStatus; phone_code: string | null }
export interface Me { name: string; phone: string; is_admin: boolean; shop: MyShop | null; seller: Seller | null; notice_days: number }
export interface Terms { version: number; text_en: string; text_ar: string; valid_from: string }
export interface OpenInvite extends PlanAmounts { shop_name: string; whatsapp: string; expires_at: string; terms: Terms }
export interface Registration {
  code: string; shop_name: string; owner_name: string; city: string; address?: string; password: string; terms_version: number; language: string; accepted: boolean;
}
export interface InviteRow extends PlanAmounts { invite_id: number; shop_name: string; whatsapp: string; created_at: string; expires_at: string; status: "open" | "used" | "cancelled" | "expired" }
export interface ShopRow extends PlanAmounts, Ending {
  shop_id: number; name: string; invited_name: string; owner_name: string; city: string; address: string | null; whatsapp: string; status: ShopStatus;
  created_at: string; terms_version: number; accepted_at: string; buyer_reward: string | null;
}
/** ends_on: null while it is not paid yet. */
export interface Featured { price_iqd: number; days: number; ends_on: string | null }
export interface OwnLaptop {
  listing_id: number; title: string; condition: "new" | "used"; gpu_name: string; cpu_name: string; ram_gb: number; storage_gb: number | null; storage_type: string | null;
  screen_inches: number | null; screen_resolution: string | null; refresh_hz: number | null; warranty_months: number | null; description: string | null; price_iqd: number;
  status: "draft" | "waiting" | "active" | "rejected" | "hidden" | "sold" | "expired"; has_estimate: boolean; photos: { photo_id: number; file_path: string }[];
  reject_reason: string | null; expires_on: string | null; featured: Featured | null;
}
export type LaptopInput = Omit<OwnLaptop, "listing_id" | "status" | "has_estimate" | "photos" | "reject_reason" | "expires_on" | "featured">;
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
export const overview = (): Promise<{ shops: ShopRow[]; invites: InviteRow[]; notice_days: number }> => get("/admin/overview");
export const endAgreement = (): Promise<void> => send("/account/end-agreement", { sure: true });
export const endShopAgreement = (id: number): Promise<void> => send(`/admin/shops/${id}/end-agreement`, { sure: true });

const LAPTOPS = "/account/laptops";
export const laptops = (): Promise<OwnLaptop[]> => get(LAPTOPS);
export const saveLaptop = (id: number | null, form: LaptopInput): Promise<OwnLaptop> => send(id === null ? LAPTOPS : `${LAPTOPS}/${id}`, form);
export const showLaptop = (id: number, visible: boolean): Promise<OwnLaptop> => send(`${LAPTOPS}/${id}/${visible ? "show" : "hide"}`);
/** The file itself is the request; the server draws the photo again and gives it a new name. */
export const addPhoto = (id: number, file: File): Promise<OwnLaptop> =>
  request(`${API}${LAPTOPS}/${id}/photos`, { method: "POST", headers: { "Content-Type": "application/octet-stream" }, body: file }, FAILED);
export const photo = (id: number, photoId: number, what: "remove" | "first"): Promise<OwnLaptop> => send(`${LAPTOPS}/${id}/photos/${photoId}/${what}`);
export const invite = (form: { shop_name: string; whatsapp: string; plan: string; monthly_fee_iqd?: number }): Promise<NewInvite> => send("/admin/invites", form);
export const cancelInvite = (id: number): Promise<void> => send(`/admin/invites/${id}/cancel`);
export const activate = (id: number): Promise<void> => send(`/admin/shops/${id}/activate`);
export const block = (id: number): Promise<void> => send(`/admin/shops/${id}/block`);
export const settings = (): Promise<Settings> => get("/admin/settings");
export const saveCommission = (bands: { max_price_iqd: number | null; commission_iqd: number }[]): Promise<Settings> => send("/admin/settings/commission", { bands });
export const publishTerms = (text_en: string, text_ar: string): Promise<Settings> => send("/admin/settings/terms", { text_en, text_ar });

// ---- reservations, sales and money (docs/RESERVATIONS.md)
export interface Balance { charged_iqd: number; paid_iqd: number; owed_iqd: number }
export interface ShopReservation extends Reserved { reservation_id: number; buyer_phone: string | null; commission_iqd: number; buyer_reward: string | null; reward_given: boolean }
export interface Fee extends Balance { charge_id: number; due_on: string; last_day: string; state: "paid" | "due" | "late" | "cancelled" }
export interface ShopFee extends Fee { shop_name: string; whatsapp: string }
export interface ShopReservations extends Balance { plan: PlanAmounts["plan"]; fees: Fee[]; reservations: ShopReservation[] }
export interface AdminReservation extends ShopReservation {
  code: string; shop_name: string; shop_answer: "sold" | "not_sold" | null; buyer_answer: "bought" | "not_bought" | null; settled: boolean; needs_decision: boolean;
}
export interface ShopBalance extends Balance { shop_id: number; name: string; whatsapp: string; plan: PlanAmounts["plan"]; monthly_fee_iqd: number | null; open: number; sales: number }
export interface Payment { payment_id: number; payer: string; kind: "subscription" | "commission" | "featured" | "consignment"; period_start: string | null; code: string | null; amount_iqd: number; method: "cash" | "transfer" | "other"; received_on: string; receipt_no: string | null; is_undo: boolean; undone: boolean }
export interface Sales { totals: Balance & { open: number; sales: number }; shops: ShopBalance[]; fees: ShopFee[]; reservations: AdminReservation[]; payments: Payment[] }
export const reservations = (): Promise<ShopReservations> => get("/account/reservations");
export const confirmSale = (code: string): Promise<ShopReservations> => send("/account/reservations/sold", { code });
export const notSold = (id: number): Promise<ShopReservations> => send(`/account/reservations/${id}/not-sold`);
export const giveReward = (id: number): Promise<ShopReservations> => send(`/account/reservations/${id}/reward`);
export const saveReward = (reward: string | null): Promise<void> => send("/account/reward", { reward });
export const setFee = (id: number, counts: boolean): Promise<Sales> => send(`/admin/fees/${id}`, { counts });
export const sales = (): Promise<Sales> => get("/admin/sales");
export const settle = (id: number, sold: boolean): Promise<Sales> => send(`/admin/reservations/${id}/settle`, { sold });
export const recordPayment = (shop: number, form: PaidHow & { amount_iqd: number }): Promise<Sales> => send(`/admin/shops/${shop}/payments`, form);
export const undoPayment = (id: number): Promise<Sales> => send(`/admin/payments/${id}/undo`);

// ---- private sellers (docs/SELLERS.md)
export interface PaidHow { method: string; received_on: string; receipt_no?: string }
export interface SellerRow { user_id: number; name: string; city: string | null; phone: string; status: ShopStatus; phone_code: string | null; created_at: string; active: number }
export interface WaitingLaptop extends LaptopInput { listing_id: number; changed_at: string; seller_name: string; seller_city: string | null; phone: string; photos: string[] }
export interface FeaturedRow extends Featured { featured_id: number; asked_at: string; listing_id: number; title: string; seller_name: string; phone: string }
export interface Sellers extends SellerRules { sellers: SellerRow[]; waiting: WaitingLaptop[]; featured: FeaturedRow[] }
export const registerSeller = (form: { name: string; city: string; phone: string; password: string; agreed: boolean }): Promise<Me> => send("/sellers", form);
const mine = (id: number, what: string, body: object = {}): Promise<OwnLaptop> => send(`/account/private/${id}/${what}`, body);
export const sendPrivate = (id: number): Promise<OwnLaptop> => mine(id, "send");
export const takeOff = (id: number, sold: boolean): Promise<OwnLaptop> => mine(id, "off", { sold });
export const askFeatured = (id: number): Promise<OwnLaptop> => mine(id, "featured");
export const cancelFeatured = (id: number): Promise<OwnLaptop> => mine(id, "featured/cancel");
export const sellers = (): Promise<Sellers> => get("/admin/sellers");
export const onSeller = (id: number, what: "checked" | "remove" | "block" | "unblock"): Promise<Sellers> => send(`/admin/sellers/${id}/${what}`);
/** changed_at: the server refuses when the seller changed something after this was loaded. */
export const approve = (id: number, changed_at: string): Promise<Sellers> => send(`/admin/listings/${id}/approve`, { changed_at });
export const refuse = (id: number, reason: string): Promise<Sellers> => send(`/admin/listings/${id}/refuse`, { reason });
export const featuredPaid = (id: number, how: PaidHow): Promise<Sellers> => send(`/admin/featured/${id}/paid`, how);
export const saveFeatured = (price_iqd: number, days: number): Promise<Sellers> => send("/admin/settings/featured", { price_iqd, days });

/** Not signed in, or the 12 hours are over. */
export const isSignedOut = (err: unknown): boolean => err instanceof ApiError && err.code === "signed_out";
export const homeOf = (who: Me): string => (who.is_admin ? "admin.html" : who.shop ? "dashboard.html" : "seller.html");
