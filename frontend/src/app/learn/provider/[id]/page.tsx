"use client";
import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import AppHeader from "@/components/AppHeader";
import { api } from "@/lib/api";

type Course = { id: number; title: string; summary: string; category: string; level: string; format: string; price: string; currency: string; duration: string; language: string; certificate: boolean; image_url: string };
type Data = { provider: { id: number; name: string; provider_type: string; description: string; website: string; location: string }; courses: Course[] };

export default function ProviderPage() {
  const { id } = useParams<{ id: string }>();
  const [d, setD] = useState<Data | null>(null);
  const [err, setErr] = useState("");
  useEffect(() => { api<Data>(`/learn/provider/${id}/courses`, { auth: false }).then(setD).catch(() => setErr("This provider page isn't available.")); }, [id]);
  async function open(c: Course) {
    const w = window.open("about:blank", "_blank");
    try { const r = await api<{ redirect_url: string }>(`/learn/courses/${c.id}/click?source=provider-page`, { method: "POST", auth: false }); if (w) w.location.href = r.redirect_url; else window.location.href = r.redirect_url; }
    catch { w?.close(); }
  }
  return <><AppHeader /><main className="min-h-screen px-4 pb-24 pt-8 text-ink"><div className="mx-auto max-w-4xl">
    <a href="/learn" className="text-xs font-semibold text-muted">← All courses</a>
    {err && <p className="mt-5 rounded-xl border border-line bg-surface p-4 text-sm">{err}</p>}
    {!d && !err && <p className="mt-6 text-sm text-muted">Loading…</p>}
    {d && <>
      <section className="mt-4 rounded-2xl border border-line bg-surface p-6">
        <p className="text-xs font-medium capitalize text-muted">{d.provider.provider_type.replace(/_/g, " ")}{d.provider.location && ` · ${d.provider.location}`}</p>
        <h1 className="mt-1 text-3xl font-bold">{d.provider.name}</h1>
        <p className="mt-3 max-w-2xl whitespace-pre-line text-sm leading-6 text-soft">{d.provider.description}</p>
        {d.provider.website && /^https?:\/\//i.test(d.provider.website) && <a href={d.provider.website} target="_blank" rel="noopener noreferrer nofollow" className="mt-4 inline-block rounded-lg border border-line px-4 py-2 text-sm font-semibold hover:bg-surface-2">Visit {d.provider.name} ↗</a>}
      </section>
      <h2 className="mt-8 text-lg font-bold">{d.courses.length} course{d.courses.length === 1 ? "" : "s"} on Crosslore</h2>
      <ul className="mt-3 grid gap-3 sm:grid-cols-2">{d.courses.map((c) => <li key={c.id} className="flex flex-col rounded-2xl border border-line bg-surface p-5">
        <div className="flex flex-wrap gap-1.5 text-[11px] font-semibold text-soft">{[c.category, c.level, c.format.replace("_", " ")].map((t) => <span key={t} className="rounded-full border border-line bg-surface-2 px-2.5 py-0.5 capitalize">{t}</span>)}</div>
        <h3 className="mt-3 text-[1rem] font-semibold">{c.title}</h3>
        <p className="mt-1 line-clamp-3 text-sm text-soft">{c.summary}</p>
        <p className="mt-3 text-xs text-muted">{[c.duration, c.language, c.certificate ? "Certificate" : ""].filter(Boolean).join(" · ")}</p>
        <div className="mt-auto flex items-center justify-between pt-4"><span className="text-sm font-bold">{c.price}{c.price.toLowerCase() !== "free" && ` ${c.currency}`}</span><button type="button" onClick={() => open(c)} className="rounded-lg bg-accent-grad px-4 py-2 text-xs font-semibold text-white">View on {d.provider.name} ↗</button></div>
      </li>)}</ul>
      <p className="mt-6 text-xs text-muted">Purchases happen on the provider's own website. Crosslore doesn't handle payment.</p>
    </>}
  </div></main></>;
}
