"use client";
import { useEffect, useState } from "react";
import { api, getToken } from "@/lib/api";

type Why = { reasons: { kind: string; text: string }[]; cross_industry: boolean };

/** Explains in plain words why this person is worth meeting. Renders nothing when signed out or when there is nothing to say. */
export default function WhyMatch({ profileId, compact = false }: { profileId: number | string; compact?: boolean }) {
  const [why, setWhy] = useState<Why | null>(null);
  useEffect(() => {
    if (!getToken()) return;
    api<Record<string, Why>>(`/insights/why?profile_ids=${profileId}`).then((d) => setWhy(d[String(profileId)] || null)).catch(() => setWhy(null));
  }, [profileId]);
  if (!why || !why.reasons.length) return null;
  const list = compact ? why.reasons.slice(0, 2) : why.reasons;
  return (
    <section aria-label="Why you might connect" className={compact ? "mt-2" : "rounded-2xl border border-line bg-surface p-5"}>
      {!compact && <h2 className="flex items-center gap-2 text-sm font-semibold">Why you might connect{why.cross_industry && <span className="rounded-full border border-line bg-surface-2 px-2 py-0.5 text-[11px] font-semibold text-soft">Cross-industry</span>}</h2>}
      <ul className={compact ? "space-y-0.5 text-[11px] text-soft" : "mt-3 space-y-2 text-sm text-soft"}>
        {list.map((r, i) => <li key={i} className="flex gap-2"><span aria-hidden className="mt-[7px] h-1.5 w-1.5 shrink-0 rounded-full bg-accent-ink" />{r.text}</li>)}
      </ul>
    </section>
  );
}
