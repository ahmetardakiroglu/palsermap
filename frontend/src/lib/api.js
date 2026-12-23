const BASE = import.meta.env.VITE_API_BASE || "";

async function call(path, options) {
  const res = await fetch(BASE + path, options);
  const body = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(typeof body.detail === "string" ? body.detail : `http_${res.status}`);
  return body;
}

export const getNews = (lang, hours, q, signal) =>
  call(`/api/news?${new URLSearchParams({ lang, hours, q })}`, { signal });
export const getStatus = () => call("/api/status");
export const scanNow = () => call("/api/fetch-now", { method: "POST" });
export const getSummary = (id, lang) => call(`/api/news/${id}/summary?lang=${lang}`, { method: "POST" });
