"use client";
import { useEffect, useState } from "react";
import { api, getToken } from "@/lib/api";

type Item = { label: string; weight: number; done: boolean; href: string };

/** A small prompt on the home feed: names the single most valuable missing profile item. Hidden at 100% or once dismissed today. */
export default function CompletionNudge() {
  const [d, setD] = useState<{ score: number; next: Item } | null>(null);
  useEffect(() => {
    if (!getToken()) return;
    try { if (localStorage.getItem("cl_nudge_hide") === new Date().toDateString()) return; } catch {}
    api<{ completeness: { score: number; items: Item[] } }>("/insights/profile").then((r) => {
      const next = r.completeness.items.filter((i) => !i.done).sort((a, b) => b.weight - a.weight)[0];
      if (next && r.completeness.score < 100) setD({ score: r.completeness.score, next });
    }).catch(() => {});
  }, []);
  if (!d) return null;
  return (
    <div className="mb-4 flex flex-wrap items-center gap-4 rounded-2xl border border-line bg-surface p-4 sm:p-5">
      <div className="min-w-0 flex-1">
        <p className="text-sm font-semibold">Your profile is {d.score}% complete</p>
        <div className="mt-2 h-1.5 w-full max-w-xs overflow-hidden rounded-full bg-surface-2" role="progressbar" aria-valuenow={d.score} aria-valuemin={0} aria-valuemax={100}><div className="h-full rounded-full bg-accent-grad" style={{ width: `${d.score}%` }} /></div>
        <p className="mt-2 text-xs text-soft">Next step: {d.next.label}. Complete profiles get noticed more.</p>
      </div>
      <a href={d.next.href} className="rounded-lg bg-accent-grad px-4 py-2 text-xs font-semibold text-white">Add it now</a>
      <button type="button" onClick={() => { try { localStorage.setItem("cl_nudge_hide", new Date().toDateString()); } catch {} setD(null); }} className="text-xs text-muted underline">Not today</button>
    </div>
  );
}
