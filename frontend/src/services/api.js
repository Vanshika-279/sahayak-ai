const BASE = (import.meta.env.VITE_API_URL || "").replace(/\/$/, "");
const token = () => { try { return sessionStorage.getItem("adminToken") || ""; } catch { return ""; } };
async function call(path, options = {}) {
  const headers = { ...(options.headers || {}), "x-admin-token": token() };
  if (options.json) { headers["Content-Type"] = "application/json"; options.body = JSON.stringify(options.json); }
  const res = await fetch(BASE + "/api" + path, { ...options, headers });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.detail || "The server is not responding.");
  return data;
}
export const api = {
  health: () => call("/health"),
  chat: (question, language, session_id) => call("/chat", { method: "POST", json: { question, language, session_id } }),
  forget: (id) => call(`/chat/${id}`, { method: "DELETE" }),
  voice: (blob, language, sessionId) => { const f = new FormData(); f.append("audio", blob, "q.webm"); f.append("language", language); f.append("session_id", sessionId || ""); return call("/voice", { method: "POST", body: f }); },
  schemes: (q = "") => call("/schemes?q=" + encodeURIComponent(q)),
  eligibilityQuestions: (c, l) => call(`/eligibility/questions?category=${c}&language=${l}`),
  eligibility: (json) => call("/eligibility", { method: "POST", json }),
  pension: () => call("/demo/pension"),
  analytics: (mode) => call("/analytics?mode=" + mode),
  ragLog: () => call("/analytics/rag"),
  documents: () => call("/documents"),
  addUrl: (json) => call("/documents/url", { method: "POST", json }),
  addPdf: (form) => call("/documents/pdf", { method: "POST", body: form }),
  reprocess: (id) => call(`/documents/${id}/process`, { method: "POST" }),
  remove: (id) => call(`/documents/${id}`, { method: "DELETE" }),
  rebuild: () => call("/documents/rebuild", { method: "POST" }),
};