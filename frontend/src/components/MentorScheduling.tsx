"use client";
import { useCallback, useEffect, useState } from "react";
import { API, api, authHeaders } from "@/lib/api";
import { pay } from "@/lib/razorpay";
import MentorEarnings from "@/components/MentorEarnings";

type Slot = { id: number; starts_at: string; duration_minutes: number; booked: boolean; price_inr?: number };
const fmt = (iso: string) => new Date(iso).toLocaleString([], { weekday: "short", day: "numeric", month: "short", hour: "numeric", minute: "2-digit" });
const field = "rounded-lg border border-line bg-surface px-3 py-2 text-sm";

/** Mentor side: publish the times you are free. */
export function MySlots() {
  const [slots, setSlots] = useState<Slot[]>([]), [when, setWhen] = useState(""), [dur, setDur] = useState(30), [err, setErr] = useState("");
  const load = useCallback(() => api<Slot[]>("/engage/my-slots").then(setSlots).catch(() => {}), []);
  useEffect(() => { load(); }, [load]);
  async function add(e: React.FormEvent) {
    e.preventDefault(); setErr("");
    try { await api("/engage/my-slots", { method: "POST", body: { starts_at: new Date(when).toISOString(), duration_minutes: dur } }); setWhen(""); load(); }
    catch (x) { setErr(x instanceof Error ? x.message : "Could not add that time."); }
  }
  const [rate, setRate] = useState(0), [rateMsg, setRateMsg] = useState("");
  useEffect(() => { api<{ price_inr: number }>("/payments/my-rate").then((d) => setRate(d.price_inr)).catch(() => {}); }, []);
  async function saveRate() {
    setRateMsg("");
    try { await api("/payments/mentor-rate", { method: "PUT", body: { price_inr: rate } }); setRateMsg(rate ? `Saved. Sessions now cost ₹${rate}.` : "Saved. Your sessions are free."); }
    catch (x) { setRateMsg(x instanceof Error ? x.message : "Could not save."); }
  }
  return (
    <div className="mb-5 rounded-2xl border border-line bg-surface p-5">
      <h2 className="font-semibold">Your open times</h2>
      <p className="mt-1 text-xs text-muted">Times are shown in your own time zone. Anyone can book one, and it appears in both calendars.</p>
      <div className="mt-3 flex flex-wrap items-end gap-2 rounded-xl bg-surface-2 p-3">
        <label className="text-xs font-medium text-soft">Price per session (₹, 0 for free)<input type="number" min={0} max={50000} value={rate} onChange={(e) => setRate(Math.max(0, Number(e.target.value) || 0))} className={field + " mt-1 block w-40"} /></label>
        <button type="button" onClick={saveRate} className="rounded-lg border border-line bg-surface px-4 py-2.5 text-xs font-semibold">Save price</button>
        {rateMsg && <span role="status" className="text-xs font-medium text-soft">{rateMsg}</span>}
        <p className="basis-full text-[11px] text-muted">Paid sessions are collected by Crosslore through Razorpay. We pay you out separately, so keep your contact details up to date.</p>
      </div>
      <form onSubmit={add} className="mt-3 flex flex-wrap items-end gap-2">
        <label className="text-xs font-medium text-soft">Start<input required type="datetime-local" value={when} onChange={(e) => setWhen(e.target.value)} className={field + " mt-1 block"} /></label>
        <label className="text-xs font-medium text-soft">Length<select value={dur} onChange={(e) => setDur(Number(e.target.value))} className={field + " mt-1 block"}>{[15, 30, 45, 60, 90].map((m) => <option key={m} value={m}>{m} min</option>)}</select></label>
        <button className="rounded-lg bg-black px-4 py-2.5 text-xs font-semibold text-white">Add time</button>
      </form>
      {err && <p role="alert" className="mt-2 text-xs font-medium text-rose-700">{err}</p>}
      <ul className="mt-3 flex flex-wrap gap-2">{slots.map((s) => (
        <li key={s.id} className={`flex items-center gap-2 rounded-full border px-3 py-1.5 text-xs ${s.booked ? "border-ink bg-surface-2 font-semibold" : "border-line"}`}>{fmt(s.starts_at)} · {s.duration_minutes} min{s.booked ? " · booked" : <button type="button" aria-label="Remove this time" onClick={() => api(`/engage/my-slots/${s.id}`, { method: "DELETE" }).then(load).catch((x) => setErr(x.message))} className="text-muted hover:text-ink">✕</button>}</li>))}</ul>
      {!slots.length && <p className="mt-3 text-xs text-muted">No open times yet.</p>}
      <MentorEarnings />
    </div>
  );
}

/** Mentee side: pick one of a mentor's times and book it. */
export function BookMentor({ mentorId, onBooked }: { mentorId: number; onBooked: () => void }) {
  const [open, setOpen] = useState(false), [slots, setSlots] = useState<Slot[] | null>(null), [pick, setPick] = useState<Slot | null>(null), [topic, setTopic] = useState(""), [err, setErr] = useState(""), [done, setDone] = useState("");
  useEffect(() => { if (open && !slots) api<Slot[]>(`/engage/mentors/${mentorId}/slots`).then(setSlots).catch(() => setSlots([])); }, [open, slots, mentorId]);
  async function book(e: React.FormEvent) {
    e.preventDefault(); if (!pick) return; setErr("");
    try {
      if (pick.price_inr) {
        const order = await api("/payments/mentor/order", { method: "POST", body: { slot_id: pick.id, topic } });
        const r = await pay(order, "Mentor session: " + topic);
        if (r.status !== "paid") throw new Error(r.note || "Your payment went through but this time was just taken. We will refund you.");
      } else await api(`/engage/slots/${pick.id}/book`, { method: "POST", body: { topic } });
      setDone(`Booked for ${fmt(pick.starts_at)}. It is in your sessions list.`); setPick(null); setSlots(null); onBooked(); }
    catch (x) { setErr(x instanceof Error ? x.message : "Could not book."); setSlots(null); setPick(null); }
  }
  if (done) return <p role="status" className="mt-3 rounded-lg bg-surface-2 p-2.5 text-xs font-semibold">{done}</p>;
  return (
    <div className="mt-3">
      <button type="button" onClick={() => setOpen(!open)} className="rounded-lg bg-black px-3 py-2 text-xs font-semibold text-white">{open ? "Hide times" : "See open times"}</button>
      {open && <div className="mt-3">
        {slots === null ? <p className="text-xs text-muted">Loading…</p> : !slots.length ? <p className="text-xs text-muted">No open times right now. Use “Request a session” instead.</p> : (
          <ul className="flex flex-wrap gap-2">{slots.map((s) => <li key={s.id}><button type="button" onClick={() => setPick(s)} aria-pressed={pick?.id === s.id} className={`rounded-full border px-3 py-1.5 text-xs font-semibold ${pick?.id === s.id ? "border-ink bg-ink text-white" : "border-line hover:bg-surface-2"}`}>{fmt(s.starts_at)} · {s.duration_minutes} min{s.price_inr ? ` · ₹${s.price_inr}` : " · free"}</button></li>)}</ul>)}
        {pick && <form onSubmit={book} className="mt-3 flex flex-wrap gap-2"><input required minLength={3} maxLength={180} value={topic} onChange={(e) => setTopic(e.target.value)} placeholder="What do you want help with?" aria-label="Session topic" className={field + " min-w-0 flex-1"} /><button className="rounded-lg bg-accent-grad px-4 py-2 text-xs font-semibold text-white">{pick.price_inr ? `Pay ₹${pick.price_inr} and book` : "Book this time"}</button></form>}
        {err && <p role="alert" className="mt-2 text-xs font-medium text-rose-700">{err}</p>}
      </div>}
    </div>
  );
}

/** Shows a session's time in the viewer's zone when it was booked from a slot, plus an .ics download. */
export function SessionTime({ id, proposed }: { id: number; proposed: string }) {
  const d = new Date(proposed);
  if (isNaN(d.getTime())) return <span>{proposed || "Time to be agreed"}</span>;
  async function download() {
    const r = await fetch(`${API}/api/v1/engage/mentor-sessions/${id}/ics`, { headers: authHeaders() });
    if (!r.ok) return;
    const a = document.createElement("a"); a.href = URL.createObjectURL(await r.blob()); a.download = `crosslore-session-${id}.ics`; a.click();
  }
  return <span>{fmt(proposed)} <button type="button" onClick={download} className="ml-1 font-semibold underline">Add to calendar</button></span>;
}
