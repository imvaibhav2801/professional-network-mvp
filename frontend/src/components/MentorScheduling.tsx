"use client";
import { useCallback, useEffect, useState } from "react";
import { API, api, authHeaders } from "@/lib/api";

type Slot = { id: number; starts_at: string; duration_minutes: number; booked: boolean };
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
  return (
    <div className="mb-5 rounded-2xl border border-line bg-surface p-5">
      <h2 className="font-semibold">Your open times</h2>
      <p className="mt-1 text-xs text-muted">Times are shown in your own time zone. Anyone can book one, and it appears in both calendars.</p>
      <form onSubmit={add} className="mt-3 flex flex-wrap items-end gap-2">
        <label className="text-xs font-medium text-soft">Start<input required type="datetime-local" value={when} onChange={(e) => setWhen(e.target.value)} className={field + " mt-1 block"} /></label>
        <label className="text-xs font-medium text-soft">Length<select value={dur} onChange={(e) => setDur(Number(e.target.value))} className={field + " mt-1 block"}>{[15, 30, 45, 60, 90].map((m) => <option key={m} value={m}>{m} min</option>)}</select></label>
        <button className="rounded-lg bg-black px-4 py-2.5 text-xs font-semibold text-white">Add time</button>
      </form>
      {err && <p role="alert" className="mt-2 text-xs font-medium text-rose-700">{err}</p>}
      <ul className="mt-3 flex flex-wrap gap-2">{slots.map((s) => (
        <li key={s.id} className={`flex items-center gap-2 rounded-full border px-3 py-1.5 text-xs ${s.booked ? "border-ink bg-surface-2 font-semibold" : "border-line"}`}>{fmt(s.starts_at)} · {s.duration_minutes} min{s.booked ? " · booked" : <button type="button" aria-label="Remove this time" onClick={() => api(`/engage/my-slots/${s.id}`, { method: "DELETE" }).then(load).catch((x) => setErr(x.message))} className="text-muted hover:text-ink">✕</button>}</li>))}</ul>
      {!slots.length && <p className="mt-3 text-xs text-muted">No open times yet.</p>}
    </div>
  );
}

/** Mentee side: pick one of a mentor's times and book it. */
export function BookMentor({ mentorId, onBooked }: { mentorId: number; onBooked: () => void }) {
  const [open, setOpen] = useState(false), [slots, setSlots] = useState<Slot[] | null>(null), [pick, setPick] = useState<Slot | null>(null), [topic, setTopic] = useState(""), [err, setErr] = useState(""), [done, setDone] = useState("");
  useEffect(() => { if (open && !slots) api<Slot[]>(`/engage/mentors/${mentorId}/slots`).then(setSlots).catch(() => setSlots([])); }, [open, slots, mentorId]);
  async function book(e: React.FormEvent) {
    e.preventDefault(); if (!pick) return; setErr("");
    try { await api(`/engage/slots/${pick.id}/book`, { method: "POST", body: { topic } }); setDone(`Booked for ${fmt(pick.starts_at)}. It is in your sessions list.`); setPick(null); setSlots(null); onBooked(); }
    catch (x) { setErr(x instanceof Error ? x.message : "Could not book."); setSlots(null); setPick(null); }
  }
  if (done) return <p role="status" className="mt-3 rounded-lg bg-surface-2 p-2.5 text-xs font-semibold">{done}</p>;
  return (
    <div className="mt-3">
      <button type="button" onClick={() => setOpen(!open)} className="rounded-lg bg-black px-3 py-2 text-xs font-semibold text-white">{open ? "Hide times" : "See open times"}</button>
      {open && <div className="mt-3">
        {slots === null ? <p className="text-xs text-muted">Loading…</p> : !slots.length ? <p className="text-xs text-muted">No open times right now. Use “Request a session” instead.</p> : (
          <ul className="flex flex-wrap gap-2">{slots.map((s) => <li key={s.id}><button type="button" onClick={() => setPick(s)} aria-pressed={pick?.id === s.id} className={`rounded-full border px-3 py-1.5 text-xs font-semibold ${pick?.id === s.id ? "border-ink bg-ink text-white" : "border-line hover:bg-surface-2"}`}>{fmt(s.starts_at)} · {s.duration_minutes} min</button></li>)}</ul>)}
        {pick && <form onSubmit={book} className="mt-3 flex flex-wrap gap-2"><input required minLength={3} maxLength={180} value={topic} onChange={(e) => setTopic(e.target.value)} placeholder="What do you want help with?" aria-label="Session topic" className={field + " min-w-0 flex-1"} /><button className="rounded-lg bg-accent-grad px-4 py-2 text-xs font-semibold text-white">Confirm booking</button></form>}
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
