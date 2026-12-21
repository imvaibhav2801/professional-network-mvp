"use client";
import { useCallback, useEffect, useState } from "react";
import { api, getToken } from "@/lib/api";
import { StarsDisplay, StarsInput } from "@/components/Stars";

const utc = (iso: string) => new Date(/[zZ]|[+-]\d\d:?\d\d$/.test(iso) ? iso : iso + "Z");

/** Rating summary and written reviews for a member. Renders nothing until they have one. */
export function ReviewsSection({ userId }: { userId: number }) {
  const [d, setD] = useState<{ average: number | null; count: number; reviews: { id: number; rating: number; body: string; kind: string; reviewer: string; created_at: string }[] } | null>(null);
  useEffect(() => { api<typeof d>(`/reviews/user/${userId}`, { auth: false }).then(setD).catch(() => setD(null)); }, [userId]);
  if (!d || !d.count) return null;
  return (
    <section aria-labelledby="reviews-h" className="rounded-2xl border border-line bg-surface p-5">
      <div className="flex flex-wrap items-center gap-3"><h2 id="reviews-h" className="text-sm font-semibold">Reviews</h2><StarsDisplay value={d.average ?? 0} /><span className="text-sm font-semibold">{d.average?.toFixed(1)}</span><span className="text-xs text-muted">{d.count} review{d.count === 1 ? "" : "s"}</span></div>
      <ul className="mt-4 divide-y divide-line">{d.reviews.map((r) => (
        <li key={r.id} className="py-3 first:pt-0 last:pb-0"><div className="flex items-center gap-2"><StarsDisplay value={r.rating} size={12} /><span className="text-xs font-semibold">{r.reviewer}</span><span className="text-[11px] text-muted">· {r.kind === "gig" ? "Hired for a job" : "Mentor session"} · {utc(r.created_at).toLocaleDateString([], { dateStyle: "medium" })}</span></div>{r.body && <p className="mt-1 whitespace-pre-line text-sm text-soft">{r.body}</p>}</li>
      ))}</ul>
    </section>
  );
}

type Pending = { kind: "gig" | "mentor"; ref_id: number; title: string; who: string };

/** Reviews you can still leave. Shows nothing when there are none, so it is safe to drop on any page. */
export function PendingReviews() {
  const [items, setItems] = useState<Pending[]>([]), [open, setOpen] = useState<string | null>(null), [rating, setRating] = useState(0), [body, setBody] = useState(""), [err, setErr] = useState("");
  const load = useCallback(() => { if (getToken()) api<Pending[]>("/reviews/pending").then(setItems).catch(() => {}); }, []);
  useEffect(load, [load]);
  if (!items.length) return null;
  async function submit(p: Pending) {
    if (!rating) { setErr("Choose a star rating."); return; }
    setErr("");
    try { await api("/reviews", { method: "POST", body: { kind: p.kind, ref_id: p.ref_id, rating, body } }); setOpen(null); setRating(0); setBody(""); load(); }
    catch (e) { setErr(e instanceof Error ? e.message : "Could not save your review."); }
  }
  return (
    <section aria-label="Reviews to leave" className="mb-4 rounded-2xl border border-line bg-surface p-4 sm:p-5">
      <h2 className="text-sm font-semibold">How did it go?</h2>
      <p className="text-xs text-soft">Reviews help others decide who to trust.</p>
      <ul className="mt-3 divide-y divide-line">{items.map((p) => { const key = p.kind + p.ref_id; return (
        <li key={key} className="py-3 first:pt-0 last:pb-0">
          <div className="flex flex-wrap items-center justify-between gap-2"><p className="text-sm"><b>{p.who}</b> · {p.kind === "gig" ? "Job" : "Session"}: {p.title}</p><button type="button" onClick={() => { setOpen(open === key ? null : key); setErr(""); }} className="rounded-lg border border-line px-3 py-1.5 text-xs font-semibold hover:bg-surface-2">{open === key ? "Cancel" : "Leave a review"}</button></div>
          {open === key && <div className="mt-3 space-y-2"><StarsInput value={rating} onChange={setRating} /><textarea maxLength={800} rows={2} value={body} onChange={(e) => setBody(e.target.value)} placeholder="Optional: what went well?" aria-label="Review text" className="w-full rounded-lg border border-line bg-surface px-3 py-2 text-sm" />{err && <p role="alert" className="text-xs font-medium text-rose-700">{err}</p>}<button type="button" onClick={() => submit(p)} className="rounded-lg bg-accent-grad px-4 py-2 text-xs font-semibold text-white">Post review</button></div>}
        </li>); })}</ul>
    </section>
  );
}
