"use client";
import { useEffect, useState } from "react";

const API = "http://localhost:8000";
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
  if (!res.ok) throw new Error(path === "/login" ? "Wrong username or password" : `${path} failed (${res.status})`);
  return res;
}

async function download(type: string) {
  const url = URL.createObjectURL(await (await send(`/report/${type}`)).blob());
  Object.assign(document.createElement("a"), { href: url, download: `sales.${type}` }).click();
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
      sessionStorage.setItem("token", (await call("/login", form)).token);
      onLogin();
    } catch (err) { setError(err instanceof TypeError ? "Can't reach the backend on port 8000." : (err as Error).message); }
  }
  return (
    <div className="app login" data-theme="ocean">
      <form className="card" onSubmit={submit}>
        <h2>Log in to AIBI Analytics</h2>
        <label>Username<input name="username" autoComplete="username" required /></label>
        <label>Password<input name="password" type="password" autoComplete="current-password" required /></label>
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

function Line({ rows }: { rows: Row[] }) {
  const max = Math.max(...rows.map((r) => r.value), 1);
  const points = rows.map((r, i) => `${rows.length > 1 ? (i / (rows.length - 1)) * 580 + 10 : 300},${150 - (r.value / max) * 135}`);
  return (
    <svg viewBox="0 0 600 160" width="100%" role="img" aria-label="Orders by month">
      <polyline points={points.join(" ")} fill="none" stroke="var(--b)" strokeWidth="3" />
      {points.map((p, i) => <circle key={i} cx={p.split(",")[0]} cy={p.split(",")[1]} r="5" fill="var(--b)"><title>{`${month(rows[i].label!)}: ${rows[i].value}`}</title></circle>)}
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

export default function Page() {
  const [token, setToken] = useState<boolean | null>(null);
  useEffect(() => setToken(!!sessionStorage.getItem("token")), []);
  if (token === null) return null;
  return token ? <Dashboard /> : <Login onLogin={() => setToken(true)} />;
}

function Dashboard() {
  const [filter, setFilter] = useState({ region: "", product: "", from: "", to: "" });
  const [theme, setTheme] = useState("ocean");
  const [data, setData] = useState<any>(null);
  const [q, setQ] = useState("revenue by region");
  const [result, setResult] = useState<any>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    Promise.all([call("/data/csv/preview?limit=100000"), call("/anomalies"), call("/forecast")])
      .then(([rows, anomalies, forecast]) => setData({ rows, anomalies, forecast }))
      .catch(() => setError("Can't load data. Check that the backend is running on port 8000, then refresh."));
  }, []);

  async function run(action: () => Promise<any>) {
    setBusy(true); setError(""); setResult(null);
    try { setResult(await action()); } catch (e) { setError(String(e)); }
    setBusy(false);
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
        <a href="#overview">Overview</a><a href="#ask">Ask your data</a><a href="#data">Sales records</a><a href="#reports">Reports</a>
        <button onClick={() => { sessionStorage.removeItem("token"); location.reload(); }}>Log out</button>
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
            {!filtered && data.forecast.forecast.length > 0 && <p className="muted">Trend forecast for the next 3 months: {data.forecast.forecast.map(fmt).join(", ")} (low confidence).</p>}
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
          <form className="ask" onSubmit={(e) => { e.preventDefault(); run(() => call("/ask", { question: q })); }}>
            <input aria-label="Question" value={q} onChange={(e) => setQ(e.target.value)} />
            <button disabled={busy}>{busy ? "Working…" : "Ask"}</button>
            <button type="button" disabled={busy} onClick={() => run(() => call("/investigate"))}>Investigate latest change</button>
          </form>
          {result?.rows ? <div style={{ marginTop: 16 }}><Bars rows={result.rows} /></div>
            : result?.answer && <p><b>{result.answer}</b></p>}
          {result?.change_by_region && (<>
            <p><b>Revenue changed by {fmt(result.change)} from {month(result.from)} to {month(result.to)}.</b></p>
            {Object.entries(result.change_by_region).map(([k, v]) => <p key={k}>{k}: {fmt(v as number)}</p>)}
            <p className="muted">{result.note}</p>
          </>)}
          {result?.message && <p>{result.message}</p>}
          {result && <details><summary>Explain</summary><pre>{JSON.stringify(result, null, 2)}</pre></details>}
        </section>
        <section id="reports" className="card">
          <h2>Reports</h2>
          <div className="ask"><button onClick={() => download("pdf")}>Download PDF report</button><button onClick={() => download("xlsx")}>Download Excel report</button></div>
        </section>
      </main>
    </div>
  );
}
