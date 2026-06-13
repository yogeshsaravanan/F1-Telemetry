const BASE = import.meta.env.VITE_API_BASE || "";

async function req(path, options) {
  const res = await fetch(`${BASE}/api${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!res.ok) throw new Error(`${res.status} ${res.statusText}`);
  return res.json();
}

export const api = {
  sessions: () => req("/sessions"),
  status: () => req("/status"),
  start: (body) => req("/stream/start", { method: "POST", body: JSON.stringify(body) }),
  stop: () => req("/stream/stop", { method: "POST" }),
  summary: (driver) => req(`/laps/${driver}/summary`),
  history: (driver, seconds = 120) => req(`/laps/${driver}?seconds=${seconds}`),
};

export function wsUrl() {
  if (import.meta.env.VITE_WS_URL) return import.meta.env.VITE_WS_URL;
  const proto = window.location.protocol === "https:" ? "wss" : "ws";
  return `${proto}://${window.location.host}/ws/telemetry`;
}
