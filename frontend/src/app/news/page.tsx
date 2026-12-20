"use client";
import { useEffect, useState } from "react";
import AppHeader from "@/components/AppHeader";
import { api } from "@/lib/api";

type Update = { kind: string; title: string; body: string; href: string; at: string };
type News = { updates: Update[]; trends: { title: string; body: string }[]; tracker: { feature: string; seen_on: string; status: "live" | "partial" | "planned"; note: string }[] };
const kinds: Record<string, string> = { community: "Community", jobs: "Jobs", opportunities: "Opportunity", learn: "Learn", events: "Event", posts: "Popular post" };
const tabs = [["updates", "On Crosslore"], ["trends", "Industry trends"], ["tracker", "Feature tracker"]] as const;
const statusLabel = { live: "Live", partial: "Partly built", planned: "Planned" };
const when = (iso: string) => { const s = Math.max(0, (Date.now() - new Date(iso).getTime()) / 1000); return s < 3600 ? "Just now" : s < 86400 ? `${Math.floor(s / 3600)}h ago` : s < 2592000 ? `${Math.floor(s / 86400)}d ago` : new Date(iso).toLocaleDateString(); };

export default function NewsPage() {
  const [tab, setTab] = useState<(typeof tabs)[number][0]>("updates");
  const [d, setD] = useState<News | null>(null);
  const [err, setErr] = useState("");
  useEffect(() => { api<News>("/insights/news", { auth: false }).then(setD).catch(() => setErr("Could not load the news right now.")); }, []);
  return <><AppHeader /><main className="min-h-screen px-4 pb-24 pt-8 text-ink"><div className="mx-auto max-w-3xl">
    <h1 className="text-3xl font-bold">Crosslore news</h1>
    <p className="mt-1 text-sm text-muted">What is happening on Crosslore, and what is changing on professional platforms.</p>
    <div className="cl-tabs mt-5" role="tablist">{tabs.map(([k, l]) => <button key={k} role="tab" aria-selected={tab === k} onClick={() => setTab(k)} className="cl-tab">{l}</button>)}</div>
    {err && <p className="mt-5 rounded-xl border border-line bg-surface p-4 text-sm">{err}</p>}
    {!d && !err && <p className="mt-6 text-sm text-muted">Loading…</p>}
    {d && tab === "updates" && <ul className="mt-5 space-y-3" role="tabpanel">{d.updates.length ? d.updates.map((u, i) => <li key={i}><a href={u.href} className="block rounded-2xl border border-line bg-surface p-4 hover:bg-surface-2"><div className="flex items-center justify-between gap-3"><span className="rounded-full border border-line bg-surface-2 px-2.5 py-0.5 text-[11px] font-semibold text-soft">{kinds[u.kind] || "Update"}</span><span className="text-[11px] text-muted">{when(u.at)}</span></div><p className="mt-2 text-sm font-semibold">{u.title}</p>{u.body && <p className="mt-0.5 text-xs text-muted">{u.body}</p>}</a></li>) : <li className="rounded-2xl border border-dashed border-line p-8 text-center text-sm text-muted">Nothing new yet. Post a job, event or opportunity and it will appear here.</li>}</ul>}
    {d && tab === "trends" && <ul className="mt-5 space-y-3" role="tabpanel">{d.trends.map((t) => <li key={t.title} className="rounded-2xl border border-line bg-surface p-5"><h2 className="text-sm font-semibold">{t.title}</h2><p className="mt-1.5 text-sm leading-6 text-soft">{t.body}</p></li>)}</ul>}
    {d && tab === "tracker" && <div role="tabpanel"><p className="mt-5 text-xs text-muted">Features common on professional platforms, and where Crosslore stands today.</p><ul className="mt-3 space-y-3">{d.tracker.map((t) => <li key={t.feature} className="rounded-2xl border border-line bg-surface p-4"><div className="flex items-start justify-between gap-3"><div><h2 className="text-sm font-semibold">{t.feature}</h2><p className="text-[11px] text-muted">Seen on: {t.seen_on}</p></div><span className={`shrink-0 rounded-full border px-2.5 py-0.5 text-[11px] font-semibold ${t.status === "live" ? "border-ink bg-ink text-white" : "border-line bg-surface-2 text-soft"}`}>{statusLabel[t.status]}</span></div><p className="mt-2 text-sm text-soft">{t.note}</p></li>)}</ul></div>}
  </div></main></>;
}
