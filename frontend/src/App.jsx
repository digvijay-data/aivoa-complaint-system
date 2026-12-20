import { useCallback, useEffect, useState } from "react";
import "./App.css";
import { api } from "./api.js";
import { SAMPLES } from "./samples.js";

const EMPTY = {
  customer_name: "", product_name: "", product_strength: "", batch_number: "",
  manufacturing_date: "", expiry_date: "", quantity_affected: "", complaint_date: "",
  complaint_description: "", category: "", severity: "", priority: "",
  adverse_event: false, rationale: "",
};

const FIELDS = [
  ["customer_name", "Customer / reporter"],
  ["product_name", "Product"],
  ["product_strength", "Strength"],
  ["batch_number", "Batch / lot"],
  ["manufacturing_date", "Mfg date"],
  ["expiry_date", "Expiry date"],
  ["quantity_affected", "Quantity affected"],
  ["complaint_date", "Complaint date"],
];
const CATEGORIES = ["Adverse Event", "Product Quality", "Packaging", "Delivery", "Other"];
const LEVELS = ["Low", "Medium", "High"];
const STATUSES = ["Open", "Under Investigation", "Closed"];

function Badge({ level, children }) {
  return <span className={`badge ${String(level || "").toLowerCase()}`}>{children || level}</span>;
}

function IntakePanel({ onAnalyzed, busy, setBusy }) {
  const [mode, setMode] = useState("text");
  const [text, setText] = useState("");
  const [file, setFile] = useState(null);
  const [error, setError] = useState("");

  const run = async () => {
    setError("");
    if (mode === "text" && text.trim().length < 10) return setError("Paste a complaint (at least 10 characters).");
    if (mode === "pdf" && !file) return setError("Choose a PDF first.");
    setBusy(true);
    try {
      onAnalyzed(mode === "text" ? await api.analyzeText(text) : await api.analyzePdf(file));
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <section className="card">
      <div className="card-head">
        <h2>1 · Complaint intake</h2>
        <div className="tabs">
          <button className={mode === "text" ? "active" : ""} onClick={() => setMode("text")}>Paste text</button>
          <button className={mode === "pdf" ? "active" : ""} onClick={() => setMode("pdf")}>Upload PDF</button>
        </div>
      </div>
      {mode === "text" ? (
        <>
          <div className="samples">
            <span>Try:</span>
            {SAMPLES.map((s) => (
              <button key={s.label} className="chip" onClick={() => setText(s.text)}>{s.label}</button>
            ))}
          </div>
          <textarea
            value={text}
            onChange={(e) => setText(e.target.value)}
            placeholder="Paste the customer's email, call note or complaint letter…"
            rows={10}
          />
        </>
      ) : (
        <label className="dropzone">
          <input type="file" accept="application/pdf,.pdf" onChange={(e) => setFile(e.target.files[0] || null)} />
          <b>{file ? file.name : "Choose a complaint PDF"}</b>
          <span>Text-based PDFs up to 5 MB. Try samples/complaint_adverse.pdf</span>
        </label>
      )}
      {error && <div className="alert error">{error}</div>}
      <button className="primary" onClick={run} disabled={busy}>
        {busy ? "Analysing…" : "Analyse with AI"}
      </button>
    </section>
  );
}

function ReviewPanel({ analysis, onSaved }) {
  const [form, setForm] = useState(EMPTY);
  const [message, setMessage] = useState(null);
  const [similar, setSimilar] = useState([]);

  useEffect(() => {
    if (analysis) {
      setForm({ ...EMPTY, ...analysis });
      setMessage(null);
      // look for earlier reports of the same problem before it is logged again
      api.similar({ ...EMPTY, ...analysis }).then(setSimilar).catch(() => setSimilar([]));
    }
  }, [analysis]);

  const set = (field, value) => setForm((f) => ({ ...f, [field]: value }));

  const save = async () => {
    try {
      const payload = Object.fromEntries(Object.keys(EMPTY).map((k) => [k, form[k]]));
      const { complaint_id } = await api.save(payload);
      setMessage({ type: "success", text: `Saved as complaint #${complaint_id}.` });
      onSaved();
    } catch (e) {
      setMessage({ type: "error", text: e.message });
    }
  };

  if (!analysis) {
    return (
      <section className="card empty">
        <h2>2 · Review &amp; save</h2>
        <p>Analyse a complaint to see the extracted details and the AI risk assessment here.</p>
      </section>
    );
  }

  return (
    <section className="card">
      <div className="card-head">
        <h2>2 · Review &amp; save</h2>
        <span className="mode">{analysis.mode === "llm" ? "Extracted by Groq LLM" : "Extracted by offline rules"}</span>
      </div>

      <div className={`risk ${form.severity.toLowerCase()}`}>
        <div className="risk-top">
          <div><span className="label">Category</span><b>{form.category}</b></div>
          <div><span className="label">Severity</span><Badge level={form.severity} /></div>
          <div><span className="label">Priority</span><Badge level={form.priority} /></div>
        </div>
        {form.adverse_event && (
          <div className="ae">⚠ Possible adverse drug reaction: assess for pharmacovigilance reporting.</div>
        )}
        <p className="rationale">{form.rationale}</p>
        {similar.length > 0 && (
          <div className="dupes">
            <b>Earlier complaints that may be related</b>
            {similar.map((d) => (
              <div key={d.id} className={`dupe ${d.verdict === "Likely duplicate" ? "strong" : ""}`}>
                <span className="verdict">{d.verdict}</span>
                <span>#{d.id} · {d.product_name} · <span className="mono">{d.batch_number || "no batch"}</span> · {d.status}</span>
                <span className="why">{d.reason}</span>
              </div>
            ))}
          </div>
        )}
        {analysis.red_flags?.length > 0 && (
          <div className="flags">{analysis.red_flags.map((f) => <span key={f}>{f}</span>)}</div>
        )}
      </div>

      <div className="form-grid">
        {FIELDS.map(([key, label]) => (
          <label key={key}>
            <span>{label}</span>
            <input value={form[key]} onChange={(e) => set(key, e.target.value)} placeholder="not stated" />
          </label>
        ))}
        <label className="full">
          <span>Description</span>
          <textarea rows={3} value={form.complaint_description} onChange={(e) => set("complaint_description", e.target.value)} />
        </label>
        <label>
          <span>Category</span>
          <select value={form.category} onChange={(e) => set("category", e.target.value)}>
            {CATEGORIES.map((c) => <option key={c}>{c}</option>)}
          </select>
        </label>
        <label>
          <span>Severity</span>
          <select value={form.severity} onChange={(e) => set("severity", e.target.value)}>
            {LEVELS.map((c) => <option key={c}>{c}</option>)}
          </select>
        </label>
        <label>
          <span>Priority</span>
          <select value={form.priority} onChange={(e) => set("priority", e.target.value)}>
            {LEVELS.map((c) => <option key={c}>{c}</option>)}
          </select>
        </label>
      </div>
      {message && <div className={`alert ${message.type}`}>{message.text}</div>}
      <button className="primary" onClick={save} disabled={!form.product_name || !form.complaint_description}>
        Save complaint
      </button>
    </section>
  );
}

function Register({ refreshKey }) {
  const [rows, setRows] = useState([]);
  const [stats, setStats] = useState(null);
  const [severity, setSeverity] = useState("");
  const [query, setQuery] = useState("");
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    try {
      const [list, s] = await Promise.all([api.list({ severity, q: query }), api.stats()]);
      setRows(list);
      setStats(s);
      setError("");
    } catch (e) {
      setError(`Could not load complaints: ${e.message}`);
    }
  }, [severity, query]);

  useEffect(() => { load(); }, [load, refreshKey]);

  const changeStatus = async (id, status) => {
    await api.update(id, { status });
    load();
  };

  return (
    <section className="card register">
      <div className="card-head">
        <h2>3 · Complaint register</h2>
        <div className="filters">
          <input placeholder="Search product, batch, customer" value={query} onChange={(e) => setQuery(e.target.value)} />
          <select value={severity} onChange={(e) => setSeverity(e.target.value)}>
            <option value="">All severities</option>
            {LEVELS.map((l) => <option key={l}>{l}</option>)}
          </select>
          <a className="export" href={api.exportUrl({ severity, q: query })} download>Export CSV</a>
        </div>
      </div>
      {stats && (
        <div className="stats">
          <div><b>{stats.total}</b><span>Total</span></div>
          <div><b>{stats.open}</b><span>Open</span></div>
          <div><b>{stats.by_severity.High || 0}</b><span>High severity</span></div>
          <div><b>{stats.by_category["Adverse Event"] || 0}</b><span>Adverse events</span></div>
          <div className={Object.keys(stats.repeat_batches).length ? "warn" : ""}>
            <b>{Object.keys(stats.repeat_batches).length}</b>
            <span>Repeat batches{Object.keys(stats.repeat_batches).length ? `: ${Object.keys(stats.repeat_batches).join(", ")}` : ""}</span>
          </div>
        </div>
      )}
      {error && <div className="alert error">{error}</div>}
      <table>
        <thead>
          <tr><th>#</th><th>Product</th><th>Batch</th><th>Customer</th><th>Category</th><th>Severity</th><th>Priority</th><th>Status</th></tr>
        </thead>
        <tbody>
          {rows.length === 0 && <tr><td colSpan={8} className="none">No complaints yet.</td></tr>}
          {rows.map((r) => (
            <tr key={r.id}>
              <td>{r.id}</td>
              <td><b>{r.product_name}</b> {r.product_strength}</td>
              <td className="mono">{r.batch_number || "-"}</td>
              <td>{r.customer_name || "-"}</td>
              <td>{r.adverse_event ? "⚠ " : ""}{r.category}</td>
              <td><Badge level={r.severity} /></td>
              <td><Badge level={r.priority} /></td>
              <td>
                <select value={r.status} onChange={(e) => changeStatus(r.id, e.target.value)}>
                  {STATUSES.map((s) => <option key={s}>{s}</option>)}
                </select>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}

export default function App() {
  const [analysis, setAnalysis] = useState(null);
  const [busy, setBusy] = useState(false);
  const [health, setHealth] = useState(null);
  const [refreshKey, setRefreshKey] = useState(0);

  useEffect(() => {
    api.health().then(setHealth).catch(() => setHealth({ status: "down" }));
  }, []);

  return (
    <div className="app">
      <header>
        <div>
          <h1>AIVOA Complaint Management</h1>
          <p>AI-assisted intake and risk triage for pharmaceutical product complaints</p>
        </div>
        <span className={`status ${health?.status === "healthy" ? "ok" : "down"}`}>
          {health == null ? "Connecting…" : health.status === "healthy"
            ? `API online · ${health.mode === "llm" ? "Groq LLM" : "offline rules"}`
            : "API offline: start the backend"}
        </span>
      </header>
      <main>
        <div className="workspace">
          <IntakePanel onAnalyzed={setAnalysis} busy={busy} setBusy={setBusy} />
          <ReviewPanel analysis={analysis} onSaved={() => setRefreshKey((k) => k + 1)} />
        </div>
        <Register refreshKey={refreshKey} />
      </main>
    </div>
  );
}
