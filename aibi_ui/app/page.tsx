"use client";
import { useEffect, useState } from "react";

const API = "http://localhost:8000";
type Row = { label?: string; value: number };

function Bars({ rows }: { rows: Row[] }) {
  const max = Math.max(...rows.map((r) => r.value), 1);
  return (<>{rows.map((r, i) => (
    <div key={i}>{r.label ?? "Total"}: {Math.round(r.value)}
      <div style={{ width: `${(r.value / max) * 100}%`, height: 10, background: "#4f7cff" }} /></div>))}</>);
}

export default function Page() {
  const [q, setQ] = useState("revenue by region");
  const [result, setResult] = useState<any>(null);
  const [monthly, setMonthly] = useState<Row[]>([]);
  const [error, setError] = useState("");

  async function call(path: string, body?: object) {
    try {
      const res = await fetch(API + path, body ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) } : {});
      const data = await res.json();
      if (!res.ok) throw new Error(data.error ?? "Request failed");
      setError("");
      return data;
    } catch (e) { setError(String(e)); return null; }
  }
  useEffect(() => { call("/query", { group_by: "order_date", date_part: "month" }).then((d) => d && setMonthly(d)); }, []);

  return (
    <main>
      <h1>AIBI Dashboard</h1>
      <h3>Total revenue: {monthly.reduce((s, r) => s + r.value, 0)}</h3>
      <Bars rows={monthly} />
      <h2>Ask your data</h2>
      <input value={q} onChange={(e) => setQ(e.target.value)} style={{ width: "70%" }} />
      <button onClick={() => call("/ask", { question: q }).then(setResult)}>Ask</button>
      <button onClick={() => call("/investigate").then(setResult)}>Investigate</button>
      <p style={{ color: "red" }}>{error}</p>
      {result?.answer && <p><b>{result.answer}</b></p>}
      {result?.rows && <Bars rows={result.rows} />}
      {result && <details><summary>Explain</summary><pre>{JSON.stringify(result, null, 2)}</pre></details>}
      <p><a href={API + "/report/pdf"}>PDF report</a> | <a href={API + "/report/xlsx"}>Excel report</a></p>
    </main>
  );
}
