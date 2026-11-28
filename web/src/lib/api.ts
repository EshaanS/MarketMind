// Must be referenced literally so Next.js can inline it into the browser bundle.
export const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export type Health = {
  status: "ok" | "degraded";
  db: "ok" | "down";
};

export async function getHealth(signal?: AbortSignal): Promise<Health> {
  const res = await fetch(`${API_URL}/health`, { signal, cache: "no-store" });
  // /health answers 503 with a JSON body when the database is down.
  if (!res.ok && res.status !== 503) throw new Error(`Health check failed: ${res.status}`);
  return res.json();
}
