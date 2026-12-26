"use client";
import { useCallback, useEffect, useState } from "react";
import SaveSearchButton from "@/components/SaveSearchButton";
import { PendingReviews } from "@/components/Reviews";
import AppHeader from "@/components/AppHeader";
import { api, getToken } from "@/lib/api";

type Gig = { id: number; title: string; description: string; category: string; location: string; mode: string; budget: string; when_needed: string; status: string; created_at: string;
  poster: { user_id: number; name: string; headline: string; profile_id: number | null }; is_mine: boolean; responses: number; my_response: { status: string; quote: string } | null; matches_you: string[]; response?: { status: string; quote: string; message: string } };
type Resp = { id: number; status: string; message: string; quote: string; created_at: string; pro: { user_id: number; profile_id: number | null; name: string; headline: string; skills: string[] } };
const MODE: Record<string, string> = { on_site: "On-site", remote: "Remote", either: "On-site or remote" };
const tabs = [["find", "Find work"], ["post", "Post a job"], ["mine", "My jobs"], ["responded", "My responses"]] as const;
const field = "mt-1.5 w-full rounded-lg border border-line bg-surface px-3 py-2.5 text-sm outline-none focus:border-ink";
const utc = (iso: string) => new Date(/[zZ]|[+-]\d\d:?\d\d$/.test(iso) ? iso : iso + "Z");
const ago = (iso: string) => { const s = Math.max(0, (Date.now() - utc(iso).getTime()) / 1000); return s < 3600 ? "Just now" : s < 86400 ? `${Math.floor(s / 3600)}h ago` : `${Math.floor(s / 86400)}d ago`; };

function Chips({ g }: { g: Gig }) {
  return <div className="mt-2 flex flex-wrap gap-1.5 text-[11px] font-semibold text-soft">{[g.category, MODE[g.mode], g.location, g.budget && `Budget ${g.budget}`, g.when_needed && `Needed ${g.when_needed}`].filter(Boolean).map((t) => <span key={String(t)} className="rounded-full border border-line bg-surface-2 px-2.5 py-0.5">{t}</span>)}</div>;
}

function RespondBox({ g, done }: { g: Gig; done: () => void }) {
  const [open, setOpen] = useState(false), [message, setMessage] = useState(""), [quote, setQuote] = useState(""), [err, setErr] = useState(""), [busy, setBusy] = useState(false);
  if (g.my_response) return <p className="mt-3 text-xs font-semibold text-soft">You responded{g.my_response.quote && ` with a quote of ${g.my_response.quote}`}. Status: <span className="capitalize">{g.my_response.status}</span></p>;
  if (!open) return <button type="button" onClick={() => setOpen(true)} className="mt-3 rounded-lg bg-accent-grad px-4 py-2 text-xs font-semibold text-white">I can do this</button>;
  async function send(e: React.FormEvent) { e.preventDefault(); setBusy(true); setErr(""); try { await api(`/gigs/${g.id}/respond`, { method: "POST", body: { message, quote } }); done(); } catch (x) { setErr(x instanceof Error ? x.message : "Could not send."); } finally { setBusy(false); } }
  return <form onSubmit={send} className="mt-3 space-y-2 rounded-xl border border-line bg-surface-2 p-3">
    <label className="block text-xs font-medium text-soft">Your message<textarea required minLength={10} maxLength={1500} value={message} onChange={(e) => setMessage(e.target.value)} rows={3} placeholder="Say why you're a good fit and what you'd do. Link to your profile gallery if it helps." className={field} /></label>
    <label className="block text-xs font-medium text-soft">Your quote (optional)<input value={quote} maxLength={80} onChange={(e) => setQuote(e.target.value)} placeholder="₹8,000 for the day" className={field} /></label>
    {err && <p role="alert" className="text-xs font-medium text-rose-700">{err}</p>}
    <div className="flex gap-2"><button disabled={busy} className="rounded-lg bg-accent-grad px-4 py-2 text-xs font-semibold text-white disabled:opacity-50">{busy ? "Sending…" : "Send response"}</button><button type="button" onClick={() => setOpen(false)} className="rounded-lg border border-line px-4 py-2 text-xs font-semibold">Cancel</button></div>
  </form>;
}

function Card({ g, children }: { g: Gig; children?: React.ReactNode }) {
  return <li className="rounded-2xl border border-line bg-surface p-5">
    <div className="flex items-start justify-between gap-3"><h3 className="text-[1rem] font-semibold">{g.title}</h3><span className="shrink-0 text-[11px] text-muted">{ago(g.created_at)}</span></div>
    <p className="mt-0.5 text-xs text-muted">{g.is_mine ? "You" : <a href={g.poster.profile_id ? `/profile/${g.poster.profile_id}` : "#"} className="font-semibold underline">{g.poster.name}</a>}{g.poster.headline && !g.is_mine ? ` · ${g.poster.headline}` : ""}</p>
    <Chips g={g} />
    <p className="mt-3 whitespace-pre-line text-sm leading-6 text-soft">{g.description}</p>
    {g.matches_you.length > 0 && <p className="mt-3 text-xs font-semibold text-accent-ink">Matches your skills: {g.matches_you.join(", ")}</p>}
    {children}
  </li>;
}

export default function GigsPage() {
  const [tab, setTab] = useState<(typeof tabs)[number][0]>("find");
  const [cats, setCats] = useState<string[]>([]);
  const [filters, setFilters] = useState({ q: "", category: "All", mode: "", location: "" });
  const [gigs, setGigs] = useState<Gig[] | null>(null);
  const [mine, setMine] = useState<Gig[] | null>(null);
  const [responded, setResponded] = useState<Gig[] | null>(null);
  const [open, setOpen] = useState<number | null>(null);
  const [resps, setResps] = useState<Resp[]>([]);
  const [form, setForm] = useState({ title: "", description: "", category: "Other", location: "", mode: "either", budget: "", when_needed: "" });
  const [msg, setMsg] = useState(""), [busy, setBusy] = useState(false);
  const signedIn = typeof window !== "undefined" && !!getToken();

  const loadFind = useCallback(() => { const q = new URLSearchParams(); if (filters.q) q.set("q", filters.q); if (filters.category !== "All") q.set("category", filters.category); if (filters.mode) q.set("mode", filters.mode); if (filters.location) q.set("location", filters.location); api<Gig[]>(`/gigs?${q}`).then(setGigs).catch(() => setGigs([])); }, [filters]);
  useEffect(() => { api<string[]>("/gigs/categories", { auth: false }).then(setCats).catch(() => {}); }, []);
  useEffect(() => { const t = setTimeout(loadFind, 250); return () => clearTimeout(t); }, [loadFind]);
  useEffect(() => { if (!getToken()) return; if (tab === "mine") api<Gig[]>("/gigs/mine").then(setMine).catch(() => setMine([])); if (tab === "responded") api<Gig[]>("/gigs/responded").then(setResponded).catch(() => setResponded([])); }, [tab]);

  async function post(e: React.FormEvent) {
    e.preventDefault(); setBusy(true); setMsg("");
    try { await api("/gigs", { method: "POST", body: form }); setForm({ ...form, title: "", description: "", budget: "", when_needed: "" }); setTab("mine"); loadFind(); }
    catch (x) { setMsg(x instanceof Error ? x.message : "Could not post this job."); } finally { setBusy(false); }
  }
  async function toggle(id: number) { if (open === id) { setOpen(null); return; } setOpen(id); setResps(await api<Resp[]>(`/gigs/${id}/responses`).catch(() => [])); }
  async function review(gid: number, rid: number, status: string) { await api(`/gigs/${gid}/responses/${rid}?status=${status}`, { method: "PATCH" }).catch(() => {}); setResps(await api<Resp[]>(`/gigs/${gid}/responses`).catch(() => [])); api<Gig[]>("/gigs/mine").then(setMine).catch(() => {}); }
  async function setStatus(id: number, status: string) { await api(`/gigs/${id}?status=${status}`, { method: "PATCH" }).catch(() => {}); api<Gig[]>("/gigs/mine").then(setMine).catch(() => {}); loadFind(); }
  const needAuth = !signedIn && tab !== "find" ? <p className="mt-5 rounded-xl border border-line bg-surface p-4 text-sm"><a href="/login" className="font-semibold underline">Sign in</a> to post jobs and respond to them.</p> : null;

  return <><AppHeader /><main className="min-h-screen px-4 pb-24 pt-8 text-ink"><div className="mx-auto max-w-3xl">
    <h1 className="text-3xl font-bold">Hire a pro</h1>
    <p className="mt-1 text-sm text-muted">One-off jobs for photographers, musicians, electricians, tutors, designers, cooks and more. Post what you need, or find work that fits your skills.</p>
    <div className="mt-5"><PendingReviews /></div>
    <div className="cl-tabs mt-5" role="tablist">{tabs.map(([k, l]) => <button key={k} role="tab" aria-selected={tab === k} onClick={() => setTab(k)} className="cl-tab">{l}</button>)}</div>
    {needAuth}
    {tab === "find" && <div role="tabpanel">
      <div className="mt-4 grid gap-2 sm:grid-cols-4">
        <input value={filters.q} onChange={(e) => setFilters({ ...filters, q: e.target.value })} aria-label="Search jobs" placeholder="Search jobs" className="rounded-lg border border-line bg-surface px-3 py-2.5 text-sm sm:col-span-2" />
        <input value={filters.location} onChange={(e) => setFilters({ ...filters, location: e.target.value })} aria-label="Location" placeholder="Location" className="rounded-lg border border-line bg-surface px-3 py-2.5 text-sm" />
        <select value={filters.mode} onChange={(e) => setFilters({ ...filters, mode: e.target.value })} aria-label="Work type" className="rounded-lg border border-line bg-surface px-3 py-2.5 text-sm"><option value="">Any work type</option><option value="on_site">On-site</option><option value="remote">Remote</option></select>
        <div className="sm:col-span-3 lg:col-span-1"><SaveSearchButton type="gigs" query={filters.q} category={filters.category === "All" ? "" : filters.category} location={filters.location} /></div>
      </div>
      <div className="mt-3 flex flex-wrap gap-1.5">{["All", ...cats].map((c) => <button key={c} type="button" onClick={() => setFilters({ ...filters, category: c })} aria-pressed={filters.category === c} className={`rounded-full border px-3 py-1 text-xs font-semibold ${filters.category === c ? "border-ink bg-ink text-white" : "border-line bg-surface text-soft hover:bg-surface-2"}`}>{c}</button>)}</div>
      <ul className="mt-4 space-y-3">{gigs === null ? <li className="text-sm text-muted">Loading…</li> : gigs.length ? gigs.map((g) => <Card key={g.id} g={g}>{g.is_mine ? <p className="mt-3 text-xs text-muted">This is your job. {g.responses} response{g.responses === 1 ? "" : "s"}.</p> : signedIn ? <RespondBox g={g} done={loadFind} /> : <a href="/login" className="mt-3 inline-block text-xs font-semibold underline">Sign in to respond</a>}</Card>) : <li className="rounded-2xl border border-dashed border-line p-8 text-center text-sm text-muted">No open jobs match. Try fewer filters, or <button type="button" onClick={() => setTab("post")} className="font-semibold underline">post the first one</button>.</li>}</ul>
    </div>}
    {tab === "post" && signedIn && <form onSubmit={post} role="tabpanel" className="mt-5 space-y-3 rounded-2xl border border-line bg-surface p-5">
      <label className="block text-xs font-medium text-soft">What do you need?<input required minLength={4} maxLength={160} value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} placeholder="Photographer for a two-day wedding" className={field} /></label>
      <label className="block text-xs font-medium text-soft">Details<textarea required minLength={20} maxLength={3000} rows={5} value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} placeholder="Describe the work, the place, any tools or experience you need." className={field} /></label>
      <div className="grid gap-3 sm:grid-cols-2">
        <label className="block text-xs font-medium text-soft">Category<select value={form.category} onChange={(e) => setForm({ ...form, category: e.target.value })} className={field}>{cats.map((c) => <option key={c}>{c}</option>)}</select></label>
        <label className="block text-xs font-medium text-soft">Work type<select value={form.mode} onChange={(e) => setForm({ ...form, mode: e.target.value })} className={field}><option value="either">On-site or remote</option><option value="on_site">On-site</option><option value="remote">Remote</option></select></label>
        <label className="block text-xs font-medium text-soft">Location<input value={form.location} maxLength={120} onChange={(e) => setForm({ ...form, location: e.target.value })} placeholder="Pune" className={field} /></label>
        <label className="block text-xs font-medium text-soft">Budget (optional)<input value={form.budget} maxLength={80} onChange={(e) => setForm({ ...form, budget: e.target.value })} placeholder="₹15,000–20,000" className={field} /></label>
        <label className="block text-xs font-medium text-soft sm:col-span-2">When do you need it? (optional)<input value={form.when_needed} maxLength={80} onChange={(e) => setForm({ ...form, when_needed: e.target.value })} placeholder="Weekend of 14 February" className={field} /></label>
      </div>
      {msg && <p role="alert" className="text-xs font-medium text-rose-700">{msg}</p>}
      <button disabled={busy} className="rounded-lg bg-accent-grad px-5 py-2.5 text-sm font-semibold text-white disabled:opacity-50">{busy ? "Posting…" : "Post job"}</button>
      <p className="text-[11px] text-muted">Your name and headline are shown with the job. Payment and contracts are agreed between you and the person you hire.</p>
    </form>}
    {tab === "mine" && signedIn && <ul role="tabpanel" className="mt-5 space-y-3">{mine === null ? <li className="text-sm text-muted">Loading…</li> : mine.length ? mine.map((g) => <Card key={g.id} g={g}>
      <div className="mt-3 flex flex-wrap items-center gap-2 text-xs"><span className="rounded-full border border-line bg-surface-2 px-2.5 py-0.5 font-semibold capitalize">{g.status}</span><button type="button" onClick={() => toggle(g.id)} className="font-semibold underline">{open === g.id ? "Hide" : "View"} {g.responses} response{g.responses === 1 ? "" : "s"}</button>{g.status === "open" ? <button type="button" onClick={() => setStatus(g.id, "closed")} className="font-semibold text-soft underline">Close job</button> : <button type="button" onClick={() => setStatus(g.id, "open")} className="font-semibold text-soft underline">Reopen</button>}</div>
      {open === g.id && <ul className="mt-3 space-y-2">{resps.length ? resps.map((r) => <li key={r.id} className="rounded-xl border border-line bg-surface-2 p-3 text-sm"><div className="flex flex-wrap items-center justify-between gap-2"><a href={r.pro.profile_id ? `/profile/${r.pro.profile_id}` : "#"} className="font-semibold underline">{r.pro.name}</a><span className="text-[11px] font-semibold capitalize text-soft">{r.status}{r.quote && ` · ${r.quote}`}</span></div><p className="text-xs text-muted">{r.pro.headline}</p><p className="mt-2 text-xs leading-5 text-soft">{r.message}</p><div className="mt-2 flex flex-wrap gap-2 text-xs font-semibold"><button type="button" onClick={() => review(g.id, r.id, "shortlisted")} className="underline">Shortlist</button><button type="button" onClick={() => review(g.id, r.id, "hired")} className="underline">Hire</button><button type="button" onClick={() => review(g.id, r.id, "declined")} className="text-soft underline">Decline</button><a href={`/messages?to=${r.pro.user_id}`} className="underline">Message</a></div></li>) : <li className="text-xs text-muted">No responses yet.</li>}</ul>}
    </Card>) : <li className="rounded-2xl border border-dashed border-line p-8 text-center text-sm text-muted">You haven't posted a job yet.</li>}</ul>}
    {tab === "responded" && signedIn && <ul role="tabpanel" className="mt-5 space-y-3">{responded === null ? <li className="text-sm text-muted">Loading…</li> : responded.length ? responded.map((g) => <Card key={g.id} g={g}><p className="mt-3 text-xs font-semibold text-soft">Your response: <span className="capitalize">{g.response?.status}</span>{g.response?.quote && ` · ${g.response.quote}`}</p></Card>) : <li className="rounded-2xl border border-dashed border-line p-8 text-center text-sm text-muted">You haven't responded to any jobs yet.</li>}</ul>}
  </div></main></>;
}
