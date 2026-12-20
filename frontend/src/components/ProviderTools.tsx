"use client";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";

type A = { provider_id?: number; provider_status?: string; clicks_30_days: number; external_clicks: number; daily: { date: string; clicks: number }[]; per_course: { id: number; title: string; status: string; clicks: number }[]; sources: { source: string; clicks: number }[] };
type ImportResult = { created: number; skipped_duplicates: number; errors: { row: number; error: string }[]; message: string };
const COLS = ["title", "summary", "category", "level", "format", "price", "currency", "duration", "language", "certificate", "purchase_url", "image_url", "tags"];
const TEMPLATE = COLS.join(",") + '\n"Intro to Product Design","A hands-on introduction to product design for beginners and career changers.",Design,Beginner,online,Free,INR,6 weeks,English,yes,https://yourschool.com/courses/product-design,,"ui, ux"\n';

/** Minimal CSV reader: quoted fields, commas and newlines inside quotes. */
function parseCsv(text: string): Record<string, string>[] {
  const rows: string[][] = []; let row: string[] = [], cell = "", quoted = false;
  for (let i = 0; i < text.length; i++) {
    const ch = text[i];
    if (quoted) { if (ch === '"' && text[i + 1] === '"') { cell += '"'; i++; } else if (ch === '"') quoted = false; else cell += ch; }
    else if (ch === '"') quoted = true;
    else if (ch === ",") { row.push(cell); cell = ""; }
    else if (ch === "\n" || ch === "\r") { if (ch === "\r" && text[i + 1] === "\n") i++; row.push(cell); cell = ""; if (row.some((c) => c.trim())) rows.push(row); row = []; }
    else cell += ch;
  }
  row.push(cell); if (row.some((c) => c.trim())) rows.push(row);
  if (rows.length < 2) return [];
  const head = rows[0].map((h) => h.trim().toLowerCase());
  return rows.slice(1).map((r) => Object.fromEntries(head.map((h, i) => [h, (r[i] || "").trim()])));
}

export default function ProviderTools() {
  const [a, setA] = useState<A | null>(null);
  const [csv, setCsv] = useState("");
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState<ImportResult | null>(null);
  const [err, setErr] = useState("");
  const [copied, setCopied] = useState("");
  const load = () => api<A>("/learn/analytics/mine").then(setA).catch(() => {});
  useEffect(() => { load(); }, []);
  if (!a || !a.provider_id) return null;
  const origin = typeof window !== "undefined" ? window.location.origin : "https://crosslore.vercel.app";
  const page = `${origin}/learn/provider/${a.provider_id}`;
  const badge = `<a href="${page}" target="_blank" rel="noopener" style="display:inline-block;padding:10px 16px;border:1px solid #d9d6a0;border-radius:999px;background:#fff;color:#111;font:600 14px system-ui;text-decoration:none">Also listed on Crosslore Learn →</a>`;
  const max = Math.max(1, ...a.daily.map((d) => d.clicks));
  const copy = async (k: string, v: string) => { try { await navigator.clipboard.writeText(v); setCopied(k); setTimeout(() => setCopied(""), 1500); } catch {} };
  async function upload(e: React.ChangeEvent<HTMLInputElement>) { const f = e.target.files?.[0]; if (f) setCsv(await f.text()); e.target.value = ""; }
  async function submit() {
    setErr(""); setResult(null);
    const rows = parseCsv(csv).map((r) => Object.fromEntries(COLS.filter((c) => r[c]).map((c) => [c, r[c]])));
    if (!rows.length) { setErr("Paste or upload a CSV with a header row and at least one course."); return; }
    if (rows.length > 200) { setErr("Import up to 200 courses at a time."); return; }
    setBusy(true);
    try { setResult(await api<ImportResult>("/learn/courses/import", { method: "POST", body: { courses: rows } })); setCsv(""); load(); }
    catch (e) { setErr(e instanceof Error ? e.message : "Import failed."); } finally { setBusy(false); }
  }
  const box = "rounded-xl border border-neutral-200 bg-neutral-50 p-4";
  return <div className="mt-5 space-y-4">
    <section className={box}><h3 className="text-sm font-bold">Visitors sent to your site</h3>
      <p className="mt-1 text-xs text-neutral-500">{a.clicks_30_days} clicks in the last 30 days, {a.external_clicks} in total. Links carry <code>utm_source=crosslore</code>, so you can also see them in your own analytics.</p>
      <svg viewBox="0 0 300 60" className="mt-3 w-full" role="img" aria-label="Clicks per day, last 30 days">{a.daily.map((d, i) => { const h = (d.clicks / max) * 54; return <rect key={d.date} x={i * 10 + 1} y={58 - h} width="8" height={Math.max(h, d.clicks ? 2 : 0)} rx="1.5" className="fill-current text-black"><title>{`${d.date}: ${d.clicks}`}</title></rect>; })}<line x1="0" x2="300" y1="58.5" y2="58.5" stroke="currentColor" className="text-neutral-300" /></svg>
      {a.per_course.length > 0 && <table className="mt-3 w-full text-left text-xs"><thead className="text-neutral-500"><tr><th className="py-1 font-medium">Course</th><th className="font-medium">Status</th><th className="text-right font-medium">Clicks</th></tr></thead><tbody>{a.per_course.slice(0, 8).map((c) => <tr key={c.id} className="border-t border-neutral-200"><td className="py-1.5 pr-2">{c.title}</td><td className="capitalize">{c.status}</td><td className="text-right font-semibold">{c.clicks}</td></tr>)}</tbody></table>}
    </section>
    <section className={box}><h3 className="text-sm font-bold">Your Crosslore page</h3>
      {a.provider_status === "approved" ? <><p className="mt-1 text-xs text-neutral-500">Share this page and the badge below on your own site so your learners find you here too.</p>
        <div className="mt-2 flex flex-wrap items-center gap-2"><a href={page} className="break-all text-sm font-semibold underline">{page}</a><button type="button" onClick={() => copy("link", page)} className="rounded-lg border border-neutral-300 px-3 py-1.5 text-xs font-semibold">{copied === "link" ? "Copied" : "Copy link"}</button></div>
        <textarea readOnly value={badge} rows={3} aria-label="Badge HTML" className="mt-3 w-full rounded-lg border border-neutral-200 bg-white p-2 font-mono text-[11px]" /><button type="button" onClick={() => copy("badge", badge)} className="mt-1 rounded-lg border border-neutral-300 px-3 py-1.5 text-xs font-semibold">{copied === "badge" ? "Copied" : "Copy badge HTML"}</button></>
        : <p className="mt-1 text-xs text-neutral-500">Your public page and badge unlock once your provider application is approved.</p>}
    </section>
    <section className={box}><h3 className="text-sm font-bold">Import your catalogue</h3>
      <p className="mt-1 text-xs text-neutral-500">Add up to 200 courses at once. Every course links to your own checkout, and goes live after review. Duplicate links are skipped.</p>
      <div className="mt-2 flex flex-wrap gap-2"><a download="crosslore-courses-template.csv" href={"data:text/csv;charset=utf-8," + encodeURIComponent(TEMPLATE)} className="rounded-lg border border-neutral-300 px-3 py-1.5 text-xs font-semibold">Download CSV template</a><label className="cursor-pointer rounded-lg border border-neutral-300 px-3 py-1.5 text-xs font-semibold">Upload CSV<input type="file" accept=".csv,text/csv" onChange={upload} className="sr-only" /></label></div>
      <textarea value={csv} onChange={(e) => setCsv(e.target.value)} rows={4} placeholder="…or paste CSV here, with the header row from the template" className="mt-2 w-full rounded-lg border border-neutral-200 bg-white p-2 font-mono text-[11px]" />
      <button type="button" disabled={busy || !csv.trim()} onClick={submit} className="mt-2 rounded-lg bg-black px-4 py-2 text-xs font-semibold text-white disabled:opacity-50">{busy ? "Importing…" : "Import courses"}</button>
      {err && <p role="alert" className="mt-2 text-xs font-medium text-rose-700">{err}</p>}
      {result && <div role="status" className="mt-2 text-xs"><p className="font-semibold">{result.message}{result.skipped_duplicates > 0 && ` ${result.skipped_duplicates} duplicate(s) skipped.`}</p>{result.errors.length > 0 && <ul className="mt-1 list-disc pl-4 text-rose-700">{result.errors.map((x) => <li key={x.row}>Row {x.row}: {x.error}</li>)}</ul>}</div>}
    </section>
  </div>;
}
