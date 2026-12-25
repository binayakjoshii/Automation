export const API = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
export type Contractor = {
  id: number; name: string; company: string; category: "truck" | "rail"; phone: string; email: string;
  city: string; state: string; vehicle_type: string; service_type: string; website: string;
  source_url: string; status: "Pending" | "Verified" | "Invalid"; is_sample: boolean; created_at: string;
};
export async function api<T>(path: string, method = "GET", body?: unknown): Promise<T> {
  const res = await fetch(API + path, { method, headers: { "Content-Type": "application/json" }, body: body ? JSON.stringify(body) : undefined });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(typeof data.detail === "string" ? data.detail : `Request failed (${res.status})`);
  return data as T;
}
