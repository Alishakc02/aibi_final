"use client";
import { useEffect, useRef, useState } from "react";

const API = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";
type Row = { label?: string; value: number };
const COLORS = ["var(--a)", "var(--b)", "var(--c)", "var(--d)"];
const fmt = (n: number) => Math.round(n).toLocaleString("en-US");
const month = (d: string) => new Date(d).toLocaleDateString("en-US", { month: "short", year: "2-digit", timeZone: "UTC" });

async function call(path: string, body?: object) {
  const res = await send(path, body);
  return res.json();
}

async function send(path: string, body?: object) {
  const headers: Record<string, string> = { Authorization: `Bearer ${sessionStorage.getItem("token") ?? ""}` };
  if (body) headers["Content-Type"] = "application/json";
  const res = await fetch(API + path, { method: body ? "POST" : "GET", headers, body: body && JSON.stringify(body) });
  if (res.status === 401 && path !== "/login") { sessionStorage.removeItem("token"); location.reload(); }
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body.detail ?? body.error ?? `${path} failed (${res.status})`);
  }
  return res;
}

async function download(type: string, template = "sales") {
  const url = URL.createObjectURL(await (await send(`/report/${type}?template=${template}`)).blob());
  Object.assign(document.createElement("a"), { href: url, download: `${template}.${type}` }).click();
  URL.revokeObjectURL(url);
}

function sumBy(rows: any[], key: (r: any) => string): Row[] {
  const out: Record<string, number> = {};
  rows.forEach((r) => (out[key(r)] = (out[key(r)] ?? 0) + r.amount));
  return Object.keys(out).sort().map((label) => ({ label, value: out[label] }));
}

function Login({ onLogin }: { onLogin: () => void }) {
  const [error, setError] = useState("");
  async function submit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = Object.fromEntries(new FormData(e.currentTarget));
    try {
      const login = await call("/login", form);
      sessionStorage.setItem("token", login.token);
      sessionStorage.setItem("role", login.role);
      onLogin();
    } catch (err) { setError(err instanceof TypeError ? "Can't reach the backend on port 8000." : (err as Error).message); }
  }
  return (
    <div className="app login" data-theme="ocean">
      <form className="card" onSubmit={submit}>
        <h2>Log in to AIBI Analytics</h2>
        <label>Username<input name="username" autoComplete="username" required /></label>
        <label>Password<input name="password" type="password" autoComplete="current-password" required /></label>
        <label>Log in as<select name="role"><option value="viewer">Viewer</option><option value="admin">Admin</option></select></label>
        <button>Log in</button>
        {error && <p role="alert">{error}</p>}
      </form>
    </div>
  );
}

function Donut({ rows }: { rows: Row[] }) {
  const total = rows.reduce((s, r) => s + r.value, 0) || 1;
  let at = 0;
  const stops = rows.map((r, i) => `${COLORS[i % 4]} ${at}% ${(at += (r.value / total) * 100)}%`).join(", ");
  return (<>
    <div className="donut" style={{ background: `conic-gradient(${stops})` }} />
    {rows.map((r, i) => <div className="legend" key={r.label}><i style={{ background: COLORS[i % 4] }} />{r.label}: {fmt(r.value)} ({Math.round((r.value / total) * 100)}%)</div>)}
  </>);
}

function Line({ rows, name = month }: { rows: Row[]; name?: (label: string) => string }) {
  const max = Math.max(...rows.map((r) => r.value), 1);
  const points = rows.map((r, i) => `${rows.length > 1 ? (i / (rows.length - 1)) * 580 + 10 : 300},${150 - (r.value / max) * 135}`);
  return (
    <svg viewBox="0 0 600 160" width="100%" role="img" aria-label="Orders by month">
      <polyline points={points.join(" ")} fill="none" stroke="var(--b)" strokeWidth="3" />
      {points.map((p, i) => <circle key={i} cx={p.split(",")[0]} cy={p.split(",")[1]} r="5" fill="var(--b)"><title>{`${name(rows[i].label!)}: ${rows[i].value}`}</title></circle>)}
    </svg>
  );
}

function Bars({ rows }: { rows: Row[] }) {
  const max = Math.max(...rows.map((r) => r.value), 1);
  return (<>{rows.map((r, i) => (
    <div className="row" key={i}>
      <div><span>{r.label ?? "Total"}</span><b>{fmt(r.value)}</b></div>
      <i style={{ width: `${(r.value / max) * 100}%`, background: COLORS[i % 4] }} />
    </div>))}</>);
}

function Result({ result }: { result: any }) {
  return (<>
    {!result.steps && (result.rows || result.answer) && <Answer r={result} />}
    {result.steps && result.steps.map((s: any, i: number) => (
      <div key={i}><p className="muted">Step {i + 1}: {s.question}</p><Answer r={s} /></div>))}
    {result.findings && result.findings.map((f: string) => <p key={f}>{f}</p>)}
    {result.change_by_region && (<>
      <p><b>Revenue changed by {fmt(result.change)} from {month(result.from)} to {month(result.to)}.</b></p>
      {Object.entries(result.change_by_region).map(([k, v]) => <p key={k}>{k}: {fmt(v as number)}</p>)}
      <p className="muted">{result.note}</p>
    </>)}
    {result.message && <p>{result.message}</p>}
    <details><summary>Explain</summary><pre>{JSON.stringify(result, null, 2)}</pre></details>
  </>);
}

function AnswerChart({ rows }: { rows: Row[] }) {
  const dated = rows.every((r) => /^\d{4}-\d{2}-\d{2}/.test(String(r.label)));
  const [kind, setKind] = useState<"bar" | "line" | "pie">(dated ? "line" : "bar");
  const shown = dated ? rows.map((r) => ({ ...r, label: month(r.label!) })) : rows;
  if (rows.length < 2 || rows.some((r) => r.label == null)) return <Bars rows={rows} />;
  return (<>
    <div className="ask">
      {(["bar", "line", "pie"] as const).map((k) => <button key={k} type="button" aria-pressed={kind === k} onClick={() => setKind(k)}>{k[0].toUpperCase() + k.slice(1)}</button>)}
    </div>
    {kind === "bar" && <Bars rows={shown} />}
    {kind === "line" && <Line rows={shown} name={(l) => l} />}
    {kind === "pie" && <Donut rows={shown} />}
    <details><summary>Table</summary>
      <div className="table"><table><thead><tr><th>label</th><th>value</th></tr></thead>
        <tbody>{shown.map((r, i) => <tr key={i}><td>{r.label}</td><td>{fmt(r.value)}</td></tr>)}</tbody></table></div>
    </details>
  </>);
}

function Answer({ r }: { r: any }) {
  const rows: Row[] | undefined = Array.isArray(r.rows) && r.rows.length && r.rows.every((x: any) => typeof x.value === "number") ? r.rows : undefined;
  return (<>
    {r.answer && (!rows || rows.length === 1) && <p><b>{r.answer}</b></p>}
    {rows && rows.length > 1 && rows.every((x) => x.label != null) && (() => {
      const top = rows.reduce((a, b) => (b.value > a.value ? b : a));
      return <p><b>Largest: {top.label} ({fmt(top.value)})</b></p>;
    })()}
    {rows && <div style={{ marginTop: 16 }}><AnswerChart key={JSON.stringify(rows)} rows={rows} /></div>}
    {Array.isArray(r.warnings) && r.warnings.map((w: string) => <p className="muted" key={w}>Warning: {w}</p>)}
  </>);
}

export default function Page() {
  const [token, setToken] = useState<boolean | null>(null);
  useEffect(() => setToken(!!sessionStorage.getItem("token")), []);
  if (token === null) return null;
  return token ? <Dashboard /> : <Login onLogin={() => setToken(true)} />;
}

const TEMPLATES = [["sales", "Sales overview"], ["products", "Products and customers"], ["regions", "Regions"], ["trend", "Revenue trend and forecast"]];

function ReportsPanel({ isAdmin }: { isAdmin: boolean }) {
  const [template, setTemplate] = useState("sales");
  const [message, setMessage] = useState("");

  async function email(fmt: string) {
    setMessage("Sending…");
    try { const r = await call("/report/email", { fmt, template }); setMessage(`Sent to ${r.to}.`); }
    catch (err) { setMessage((err as Error).message); }
  }

  return (
    <section id="reports" className="card">
      <h2>Reports</h2>
      <div className="ask">
        <select aria-label="Report template" value={template} onChange={(e) => setTemplate(e.target.value)}>
          {TEMPLATES.map(([id, name]) => <option key={id} value={id}>{name}</option>)}
        </select>
        <button onClick={() => download("pdf", template)}>Download PDF</button>
        <button onClick={() => download("xlsx", template)}>Download Excel</button>
        {isAdmin && <button onClick={() => email("pdf")}>Email PDF</button>}
      </div>
      {message && <p className="muted" role="status">{message}</p>}
    </section>
  );
}

function UsersPanel() {
  const [users, setUsers] = useState<any[]>([]);
  const [message, setMessage] = useState("");
  const load = () => call("/users").then(setUsers).catch((e) => setMessage(e.message));
  useEffect(() => { load(); }, []);

  async function add(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = e.currentTarget;
    const values: any = Object.fromEntries(new FormData(form));
    try {
      await call("/users", { ...values, region: values.region || null });
      form.reset();
      setMessage("Account created.");
      load();
    } catch (err) { setMessage((err as Error).message); }
  }

  return (
    <section id="users" className="card">
      <h2>User accounts</h2>
      <form className="ask" onSubmit={add}>
        <input name="username" placeholder="Username" aria-label="Username" required />
        <input name="password" type="password" placeholder="Password (8+ characters)" aria-label="Password" minLength={8} autoComplete="new-password" required />
        <select name="role" aria-label="Role"><option value="viewer">Viewer</option><option value="admin">Admin</option></select>
        <input name="region" placeholder="Region (viewers only)" aria-label="Region" />
        <button>Create account</button>
      </form>
      {message && <p className="muted" role="status">{message}</p>}
      <div className="table"><table>
        <thead><tr><th>Username</th><th>Role</th><th>Region</th></tr></thead>
        <tbody>{users.map((u) => <tr key={u.username}><td>{u.username}</td><td>{u.role}</td><td>{u.region ?? "All"}</td></tr>)}</tbody>
      </table></div>
    </section>
  );
}

function Dashboard() {
  const isAdmin = sessionStorage.getItem("role") === "admin";
  const [filter, setFilter] = useState({ region: "", product: "", from: "", to: "" });
  const [theme, setTheme] = useState("ocean");
  const [data, setData] = useState<any>(null);
  const [q, setQ] = useState("revenue by region");
  const [history, setHistory] = useState<{ id: number; title: string; result: any }[]>([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    Promise.all([call("/data/csv/preview?limit=100000"), call("/anomalies"), call("/forecast")])
      .then(([rows, anomalies, forecast]) => setData({ rows, anomalies, forecast }))
      .catch(() => setError("Can't load data. Check that the backend is running on port 8000, then refresh."));
  }, []);

  const input = useRef<HTMLInputElement>(null);

  async function run(title: string, action: () => Promise<any>): Promise<boolean> {
    setBusy(true); setError("");
    try {
      const result = await action();
      setHistory((h) => [{ id: Date.now(), title, result }, ...h]); // keep earlier answers
      setBusy(false);
      return true;
    } catch (e) { setError(String(e)); }
    setBusy(false);
    return false;
  }

  // after a typed question is answered, empty the box so the next one can be typed straight away
  async function ask(path: string, title: string) {
    if (!q.trim()) return;
    if (await run(title, () => call(path, { question: q }))) { setQ(""); input.current?.focus(); }
  }

  const all: any[] = data?.rows ?? [];
  const rows = all.filter((r) => (!filter.region || r.region === filter.region) && (!filter.product || r.product === filter.product)
    && (!filter.from || r.order_date >= filter.from) && (!filter.to || r.order_date <= filter.to));
  const monthly = sumBy(rows, (r) => r.order_date.slice(0, 7));
  const counts = sumBy(rows.map((r) => ({ ...r, amount: 1 })), (r) => r.order_date.slice(0, 7));
  const total = rows.reduce((s, r) => s + r.amount, 0);
  const max = Math.max(...monthly.map((r) => r.value), 1);
  const filtered = Object.values(filter).some(Boolean);
  const spikes = new Set(filtered ? [] : (data?.anomalies ?? []).map((r: Row) => r.label!.slice(0, 7)));
  const options = (key: string) => [...new Set(all.map((r) => r[key] as string))].sort();
  const kpis = [["Total revenue", fmt(total)], ["Orders", fmt(rows.length)],
    ["Average order value", fmt(rows.length ? total / rows.length : 0)], ["Customers", String(new Set(rows.map((r) => r.customer)).size)]];

  return (
    <div className="app" data-theme={theme}>
      <aside>
        <h1>AIBI Analytics</h1>
        <a href="#overview">Overview</a><a href="#ask">Ask your data</a><a href="#data">Sales records</a><a href="#reports">Reports</a>{isAdmin && <a href="#users">Users</a>}
        <button onClick={() => { sessionStorage.clear(); location.reload(); }}>Log out</button>
        <div className="themes">
          {["ocean", "plum", "night"].map((t) => (
            <button key={t} aria-pressed={theme === t} onClick={() => setTheme(t)}>{t[0].toUpperCase() + t.slice(1)}</button>))}
        </div>
      </aside>
      <main>
        {error && <div className="card error" role="alert">{error}</div>}
        {!data && !error && <p className="muted">Loading your sales data…</p>}
        {data && (<>
          <section className="card filters" aria-label="Filters">
            {(["region", "product"] as const).map((key) => (
              <label key={key}>{key[0].toUpperCase() + key.slice(1)}
                <select value={filter[key]} onChange={(e) => setFilter({ ...filter, [key]: e.target.value })}>
                  <option value="">All</option>{options(key).map((o) => <option key={o}>{o}</option>)}
                </select></label>))}
            {(["from", "to"] as const).map((key) => (
              <label key={key}>{key === "from" ? "From date" : "To date"}
                <input type="date" value={filter[key]} onChange={(e) => setFilter({ ...filter, [key]: e.target.value })} /></label>))}
            <button onClick={() => setFilter({ region: "", product: "", from: "", to: "" })}>Clear filters</button>
          </section>
          <section id="overview" className="kpis">
            {kpis.map(([name, value], i) => (
              <div className="card kpi" key={name} style={{ "--k": COLORS[i] } as React.CSSProperties}>{name}<strong>{value}</strong></div>))}
          </section>
          <section className="card">
            <h2>Revenue by month</h2>
            <div className="columns">
              {monthly.map((r) => (
                <div key={r.label} className={spikes.has(r.label) ? "col spike" : "col"} title={`${month(r.label!)}: ${fmt(r.value)}`}>
                  <span>{fmt(r.value)}</span><i style={{ height: `${(r.value / max) * 80}%` }} />{month(r.label!)}
                </div>))}
            </div>
            {!filtered && data.forecast.forecast.length > 0 && <p className="muted">Trend forecast for the next 3 months: {data.forecast.forecast.map(fmt).join(", ")} ({data.forecast.confidence ?? "low"} confidence, {data.forecast.method ?? "trend"}). Range for the first month: {fmt(data.forecast.lower?.[0] ?? 0)} to {fmt(data.forecast.upper?.[0] ?? 0)}.</p>}
          </section>
          <div className="two">
            <section className="card"><h2>Revenue by region</h2><Donut rows={sumBy(rows, (r) => r.region)} /></section>
            <section className="card"><h2>Revenue by product</h2><Bars rows={sumBy(rows, (r) => r.product)} /></section>
          </div>
          <section className="card"><h2>Orders by month</h2><Line rows={counts} /></section>
          <section id="data" className="card">
            <h2>Sales records ({rows.length})</h2>
            {rows.length === 0 ? <p>No records match. Clear the filters to see all sales.</p> : (
              <div className="table"><table>
                <thead><tr>{Object.keys(rows[0]).map((k) => <th key={k}>{k.replace("_", " ")}</th>)}</tr></thead>
                <tbody>{rows.map((r) => <tr key={r.order_id}>{Object.entries(r).map(([k, v]) => <td key={k}>{String(v)}</td>)}</tr>)}</tbody>
              </table></div>)}
          </section>
        </>)}
        <section id="ask" className="card">
          <h2>Ask your data</h2>
          <form className="ask" onSubmit={(e) => { e.preventDefault(); ask("/ask", q); }}>
            <input ref={input} aria-label="Question" placeholder="Ask another question…" value={q} onChange={(e) => setQ(e.target.value)} />
            <button disabled={busy}>{busy ? "Working…" : "Ask"}</button>
            <button type="button" disabled={busy} onClick={() => run("Investigate latest change", () => call("/investigate"))}>Investigate latest change</button>
            <button type="button" disabled={busy} onClick={() => ask("/analyze", `Plan: ${q}`)}>Plan a complex question</button>
          </form>
          {history.length > 0 && <button type="button" onClick={() => setHistory([])}>Clear history</button>}
          {history.map((h) => (
            <div key={h.id} style={{ marginTop: 20, paddingTop: 12, borderTop: "1px solid var(--line, #8883)" }}>
              <p className="muted">You asked: {h.title}</p>
              <Result result={h.result} />
            </div>))}
        </section>
        <ReportsPanel isAdmin={isAdmin} />
        {isAdmin && <UsersPanel />}
      </main>
    </div>
  );
}
