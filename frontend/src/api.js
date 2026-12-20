export const API_URL = (import.meta.env.VITE_API_URL || "http://127.0.0.1:8000").replace(/\/$/, "");

async function request(path, options = {}) {
  const res = await fetch(`${API_URL}${path}`, options);
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const detail = Array.isArray(data.detail)
      ? data.detail.map((d) => `${d.loc?.slice(-1)[0]}: ${d.msg}`).join("; ")
      : data.detail;
    throw new Error(detail || `Request failed (${res.status})`);
  }
  return data;
}

const json = (body) => ({
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(body),
});

export const api = {
  health: () => request("/health"),
  analyzeText: (text) => request("/analyze-complaint", { method: "POST", ...json({ complaint_text: text }) }),
  analyzePdf: (file) => {
    const form = new FormData();
    form.append("file", file);
    return request("/analyze-pdf", { method: "POST", body: form });
  },
  save: (complaint) => request("/complaints", { method: "POST", ...json(complaint) }),
  list: (params = {}) => {
    const qs = new URLSearchParams(Object.entries(params).filter(([, v]) => v)).toString();
    return request(`/complaints${qs ? `?${qs}` : ""}`);
  },
  stats: () => request("/complaints/stats"),
  similar: (c) => request("/complaints/similar", {
    method: "POST",
    ...json({ product_name: c.product_name, batch_number: c.batch_number, complaint_description: c.complaint_description }),
  }),
  exportUrl: (params = {}) => {
    const qs = new URLSearchParams(Object.entries(params).filter(([, v]) => v)).toString();
    return `${API_URL}/complaints/export.csv${qs ? `?${qs}` : ""}`;
  },
  update: (id, changes) => request(`/complaints/${id}`, { method: "PATCH", ...json(changes) }),
};
