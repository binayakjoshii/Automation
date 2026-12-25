"use client";
import { useCallback, useEffect, useState } from "react";
import { API, api, type Contractor } from "../lib/api";

const tone = { Pending: "bg-amber-100 text-amber-800", Verified: "bg-emerald-100 text-emerald-800", Invalid: "bg-red-100 text-red-800" };
const filterKeys = ["category", "state", "city", "vehicle_type", "service_type", "status"] as const;
const label = (s: string) => ({ truck: "Truck & trailer", rail: "Railway freight" }[s] ?? s.replace("_", " "));
const editable = ["name", "company", "phone", "email", "city", "state", "vehicle_type", "service_type", "website", "source_url"] as const;

export default function Page() {
  const [view, setView] = useState("Dashboard");
  const [rows, setRows] = useState<Contractor[]>([]);
  const [busy, setBusy] = useState(true);
  const [error, setError] = useState("");
  const [search, setSearch] = useState("");
  const [filters, setFilters] = useState<Record<string, string>>({});
  const [edit, setEdit] = useState<Contractor | null>(null);
  const [form, setForm] = useState({ keyword: "Truck transport companies", location: "Guwahati, Assam", category: "truck", source: "urls", urls: "" });
  const [log, setLog] = useState<{ url: string; result: string }[]>([]);

  const load = useCallback(async () => setRows(await api<Contractor[]>("/api/contractors")), []);
  const run = useCallback(async (task: () => Promise<unknown>) => {
    setBusy(true); setError("");
    try { await task(); await load(); } catch (e) { setError((e as Error).message); }
    setBusy(false);
  }, [load]);
  useEffect(() => { run(async () => {}); }, [run]);

  const shown = rows.filter(r =>
    filterKeys.every(k => !filters[k] || r[k] === filters[k]) &&
    [r.name, r.company, r.phone, r.city, r.state].join(" ").toLowerCase().includes(search.toLowerCase()));
  const count = (f: (r: Contractor) => boolean) => rows.filter(f).length;
  const stats: [string, number][] = [
    ["Total contractors", rows.length], ["Truck contractors", count(r => r.category === "truck")],
    ["Railway contractors", count(r => r.category === "rail")], ["Verified", count(r => r.status === "Verified")],
    ["Pending verification", count(r => r.status === "Pending")]];

  const table = (list: Contractor[]) => (
    <div className="panel overflow-x-auto !p-0">
      <table className="w-full min-w-[800px] text-left text-sm">
        <thead className="bg-slate-100 text-slate-600"><tr>
          {["Contractor", "Company", "Category", "Phone", "Location", "Status", "Collected", ""].map(h => <th key={h} className="px-3 py-2 font-medium">{h}</th>)}
        </tr></thead>
        <tbody>
          {list.map(r => (
            <tr key={r.id} className="border-t border-slate-100">
              <td className="px-3 py-2">{r.name}</td><td className="px-3 py-2 font-medium">{r.company}</td>
              <td className="px-3 py-2">{label(r.category)}</td><td className="px-3 py-2">{r.phone || "—"}</td>
              <td className="px-3 py-2">{[r.city, r.state].filter(Boolean).join(", ")}</td>
              <td className="px-3 py-2"><span className={`rounded-full px-2 py-0.5 text-xs font-medium ${tone[r.status]}`}>{r.status}</span></td>
              <td className="px-3 py-2">{new Date(r.created_at).toLocaleDateString("en-IN")}</td>
              <td className="whitespace-nowrap px-3 py-2">
                <button className="mr-3 text-blue-700" onClick={() => setEdit(r)}>Edit</button>
                <button className="text-red-700" onClick={() => confirm(`Delete ${r.company}?`) && run(() => api(`/api/contractors/${r.id}`, "DELETE"))}>Delete</button>
              </td>
            </tr>))}
          {!list.length && <tr><td colSpan={8} className="p-6 text-center text-slate-500">No records. Change the filters, collect data or load the demo records.</td></tr>}
        </tbody>
      </table>
    </div>);

  return (
    <div className="min-h-screen md:flex">
      <aside className="bg-[#0b1f3a] p-4 text-white md:w-56">
        <h1 className="mb-4 text-lg font-semibold">NE Freight Desk</h1>
        <nav className="flex gap-1 md:flex-col">
          {["Dashboard", "Contractors", "Collect data"].map(v => (
            <button key={v} onClick={() => setView(v)} className={`rounded-md px-3 py-2 text-left text-sm ${view === v ? "bg-blue-700" : "hover:bg-white/10"}`}>{v}</button>))}
        </nav>
      </aside>
      <main className="min-w-0 flex-1 space-y-4 p-4 md:p-8">
        <header className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="text-2xl font-semibold">{view}</h2>
          <div className="flex gap-2">
            <button className="btn" disabled={busy} onClick={() => run(() => api("/api/demo", "POST"))}>Load demo records</button>
            <button className="btn" disabled={busy} onClick={() => run(() => api("/api/demo", "DELETE"))}>Remove demo records</button>
          </div>
        </header>
        {busy && <p role="status" className="text-sm text-blue-700">{view === "Collect data" ? "Working. Collection can take a minute." : "Loading"}</p>}
        {error && <p role="alert" className="rounded-md bg-red-50 p-3 text-sm text-red-800">{error}</p>}

        {view === "Dashboard" && <>
          <div className="grid grid-cols-2 gap-3 lg:grid-cols-5">
            {stats.map(([n, v]) => <div key={n} className="panel border-t-4 !border-t-blue-700"><p className="text-3xl font-semibold">{v}</p><p className="text-sm text-slate-500">{n}</p></div>)}
          </div>
          <h3 className="font-semibold">Recently collected</h3>
          {table(rows.slice(0, 6))}
        </>}

        {view === "Contractors" && <>
          <input className="field" placeholder="Search name, company, phone or place" value={search} onChange={e => setSearch(e.target.value)} />
          <div className="grid grid-cols-2 gap-2 lg:grid-cols-6">
            {filterKeys.map(k => (
              <select key={k} aria-label={label(k)} className="field" value={filters[k] || ""} onChange={e => setFilters({ ...filters, [k]: e.target.value })}>
                <option value="">Any {label(k)}</option>
                {[...new Set(rows.map(r => r[k]).filter(Boolean))].sort().map(v => <option key={v} value={v}>{label(v)}</option>)}
              </select>))}
          </div>
          <div className="flex flex-wrap gap-2">
            {[["", "All"], ["truck", "Truck"], ["rail", "Railway"]].flatMap(([c, n]) => ["csv", "xlsx"].map(f => (
              <a key={c + f} className="btn" href={`${API}/api/export/${f}?category=${c}`}>{n} {f === "csv" ? "CSV" : "Excel"}</a>)))}
          </div>
          {table(shown)}
        </>}

        {view === "Collect data" && <div className="panel max-w-2xl space-y-3">
          <select className="field" value={form.source} onChange={e => setForm({ ...form, source: e.target.value })}>
            <option value="urls">Website or directory URLs</option><option value="search">Keyword search (needs Brave API key)</option>
          </select>
          <select className="field" value={form.category} onChange={e => setForm({ ...form, category: e.target.value })}>
            <option value="truck">Truck & trailer</option><option value="rail">Railway freight</option>
          </select>
          {form.source === "search" && <input className="field" aria-label="Keywords" value={form.keyword} onChange={e => setForm({ ...form, keyword: e.target.value })} />}
          <input className="field" aria-label="Location" value={form.location} onChange={e => setForm({ ...form, location: e.target.value })} />
          {form.source === "urls" && <textarea className="field" rows={5} placeholder="One public page URL per line, up to 10" value={form.urls} onChange={e => setForm({ ...form, urls: e.target.value })} />}
          <button className="btn primary" disabled={busy} onClick={() => run(async () => {
            setLog([]);
            setLog(await api("/api/collect", "POST", { ...form, urls: form.urls.split("\n").map(u => u.trim()).filter(Boolean) }));
          })}>Collect contractors</button>
          {log.map((l, i) => <p key={i} className="break-all text-sm"><b>{l.result}</b> {l.url}</p>)}
        </div>}
      </main>

      {edit && <div className="fixed inset-0 z-10 overflow-y-auto bg-slate-900/50 p-4">
        <div className="panel mx-auto grid max-w-xl gap-2 sm:grid-cols-2">
          {editable.map(k => <label key={k} className="text-sm capitalize">{label(k)}
            <input className="field" value={edit[k]} onChange={e => setEdit({ ...edit, [k]: e.target.value })} /></label>)}
          <label className="text-sm">Category
            <select className="field" value={edit.category} onChange={e => setEdit({ ...edit, category: e.target.value as Contractor["category"] })}>
              <option value="truck">Truck & trailer</option><option value="rail">Railway freight</option></select></label>
          <label className="text-sm">Status
            <select className="field" value={edit.status} onChange={e => setEdit({ ...edit, status: e.target.value as Contractor["status"] })}>
              {Object.keys(tone).filter(s => !edit.is_sample || s !== "Verified").map(s => <option key={s}>{s}</option>)}</select></label>
          {error && <p role="alert" className="text-sm text-red-700 sm:col-span-2">{error}</p>}
          <button className="btn primary" disabled={busy} onClick={() => run(async () => { await api(`/api/contractors/${edit.id}`, "PUT", edit); setEdit(null); })}>Save changes</button>
          <button className="btn" onClick={() => setEdit(null)}>Cancel</button>
        </div>
      </div>}
    </div>);
}
