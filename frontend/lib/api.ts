const BASE = "/backend";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${BASE}${path}`, {
    ...init,
    headers: { "Content-Type": "application/json", ...(init?.headers || {}) },
  });
  if (!response.ok) {
    throw new Error(await response.text());
  }
  return response.json() as Promise<T>;
}

export function fetchSimulation(body: unknown) {
  return request<Record<string, any>>("/api/simulate", { method: "POST", body: JSON.stringify(body) });
}

export function fetchBootstrap() {
  return request<Record<string, any>>("/api/bootstrap");
}

export function fetchEconomics(voice_chars: number, cdn_cache: number) {
  return request<Record<string, any>>("/api/economics", {
    method: "POST",
    body: JSON.stringify({ voice_chars, cdn_cache }),
  });
}

export function fetchTelemetry() {
  return request<Record<string, any>>("/api/telemetry");
}

export function verifyChemical(query: string, crop = "rice", state = "Jharkhand", basmati = false) {
  return request<Record<string, any>>("/api/cibrc/verify", {
    method: "POST",
    body: JSON.stringify({ query, crop, state, basmati }),
  });
}

export function askCopilot(text: string, language: string, plot: unknown) {
  return request<Record<string, any>>("/api/copilot", {
    method: "POST",
    body: JSON.stringify({ text, language, plot }),
  });
}

export async function parseShc(file: File) {
  const form = new FormData();
  form.set("file", file);
  form.set("kind", "shc");
  const response = await fetch(`${BASE}/api/shc/parse`, { method: "POST", body: form });
  if (!response.ok) throw new Error(await response.text());
  return response.json();
}

export async function parseLeaf(file: File) {
  const form = new FormData();
  form.set("file", file);
  form.set("kind", "leaf");
  const response = await fetch(`${BASE}/api/shc/parse`, { method: "POST", body: form });
  if (!response.ok) throw new Error(await response.text());
  return response.json();
}

export async function sendVoice(blob: Blob | null, text: string, language: string, plot: unknown) {
  const form = new FormData();
  if (blob) form.set("file", blob, "query.webm");
  form.set("text", text);
  form.set("language", language);
  form.set("plot", JSON.stringify(plot));
  const response = await fetch(`${BASE}/api/voice/query`, { method: "POST", body: form });
  if (!response.ok) throw new Error(await response.text());
  return response.json();
}
