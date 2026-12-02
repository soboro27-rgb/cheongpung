import { getAnonymousKey } from "@apps-in-toss/web-framework";
import { applicationPayload, estimatePayload, type Application, type Contact, type Estimate, type Item, type Shipping } from "./model";

const BASE = (import.meta.env.VITE_API_BASE as string | undefined) ?? "https://mgit-platform.onrender.com";

export class ApiError extends Error {}

let key: string | null = null;

async function anonKey(): Promise<string> {
  if (key) return key;
  const result = await getAnonymousKey();
  if (!result || typeof result === "string") throw new ApiError("토스 앱에서 다시 열어 주세요.");
  key = result.hash;
  return key;
}

async function request<T>(path: string, body?: unknown, auth = false): Promise<T> {
  const headers: Record<string, string> = {};
  if (body !== undefined) headers["Content-Type"] = "application/json";
  if (auth) headers["X-Anon-Key"] = await anonKey();
  let res: Response;
  try {
    res = await fetch(`${BASE}/api/m${path}`, {
      method: body === undefined ? "GET" : "POST",
      headers,
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new ApiError("서버에 연결할 수 없어요. 잠시 후 다시 시도해 주세요.");
  }
  const data = await res.json().catch(() => null);
  if (!res.ok || data === null) {
    throw new ApiError((data as { error?: string } | null)?.error ?? "요청에 실패했어요. 잠시 후 다시 시도해 주세요.");
  }
  return data as T;
}

export const api = {
  bodies: (q: string) => request<string[]>(`/bodies?${new URLSearchParams({ q })}`),
  cpus: (category: string, q: string) =>
    request<{ name: string; group: string }[]>(`/cpus?${new URLSearchParams({ category, q })}`),
  estimate: (items: Item[]) =>
    request<{ results: Estimate[] }>("/estimate", { items: items.map(estimatePayload) }).then((r) => r.results),
  submit: (items: Item[], contact: Contact) =>
    request<Application>(
      "/applications",
      {
        consent: true,
        contact_name: contact.name.trim(),
        contact_phone: contact.phone.trim(),
        bank_name: contact.bank,
        bank_account: contact.account,
        bank_holder: contact.holder.trim() || contact.name.trim(),
        delivery_method: contact.delivery,
        pickup_address: contact.delivery === "pickup" ? contact.address.trim() : "",
        memo: contact.memo.trim(),
        items: items.map(applicationPayload),
      },
      true,
    ),
  applications: () => request<Application[]>("/applications", undefined, true),
  shipping: () => request<Shipping>("/shipping"),
  confirmPrice: (id: number, amount: number) =>
    request<Application>(`/applications/${id}/confirm-price`, { amount }, true),
};
