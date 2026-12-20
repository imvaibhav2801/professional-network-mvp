"use client";
import { useEffect, useState } from "react";

const API = (process.env.NEXT_PUBLIC_API_URL || "https://professional-network-mvp.onrender.com").replace(/\/$/, "");
type Stats = { members: number; industries: number; posts: number; opportunities: number; gigs: number; groups: number; events: number; rooms: number };
const field = "mt-1.5 w-full rounded-lg border border-line bg-white px-3 py-2.5 text-sm";

export default function InvestorClient({ part }: { part: "stats" | "form" }) {
  const [s, setS] = useState<Stats | null>(null), [failed, setFailed] = useState(false);
  const [f, setF] = useState({ name: "", email: "", organisation: "", message: "" }), [state, setState] = useState<"idle" | "busy" | "done">("idle"), [err, setErr] = useState("");
  useEffect(() => { if (part === "stats") fetch(`${API}/api/v1/public/stats`).then((r) => (r.ok ? r.json() : Promise.reject())).then(setS).catch(() => setFailed(true)); }, [part]);

  if (part === "stats") {
    const items: [keyof Stats, string][] = [["members", "Members"], ["industries", "Industries represented"], ["posts", "Posts"], ["opportunities", "Jobs and opportunities"], ["gigs", "Hire-a-pro requests"], ["groups", "Groups"], ["events", "Events and projects"], ["rooms", "Collaboration rooms"]];
    return (
      <section aria-labelledby="live" className="rounded-2xl border border-line bg-white p-6 shadow-sm">
        <div className="flex flex-wrap items-baseline justify-between gap-2"><h2 id="live" className="text-lg font-semibold">Live platform numbers</h2><span className="text-xs text-muted">Counted from the product database. Early stage.</span></div>
        {failed ? <p className="mt-4 text-sm text-muted">Live numbers are unavailable right now.</p> : (
          <dl className="mt-5 grid grid-cols-2 gap-x-6 gap-y-5 sm:grid-cols-4">{items.map(([k, l]) => <div key={k}><dd className="text-3xl font-semibold tracking-tight tabular-nums">{s ? s[k].toLocaleString("en-IN") : "–"}</dd><dt className="mt-0.5 text-xs text-soft">{l}</dt></div>)}</dl>
        )}
      </section>
    );
  }

  async function submit(e: React.FormEvent) {
    e.preventDefault(); setState("busy"); setErr("");
    try {
      const r = await fetch(`${API}/api/v1/public/investor-interest`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(f) });
      if (!r.ok) throw new Error(r.status === 429 ? "Too many requests. Please try again in an hour." : "Please check your details and try again.");
      setState("done");
    } catch (x) { setErr(x instanceof Error ? x.message : "Something went wrong."); setState("idle"); }
  }
  return (
    <section id="contact" aria-labelledby="contact-h" className="cl-on-dark grid gap-8 rounded-3xl bg-ink p-6 text-white sm:p-10 md:grid-cols-[1fr_1.1fr]">
      <div><h2 id="contact-h" className="text-2xl font-semibold tracking-tight">Talk to the founder</h2><p className="mt-3 text-sm leading-6 text-white/70">Interested in backing Crosslore, partnering or learning more? Send a note and Vaibhav will reply personally.</p><p className="mt-5 text-sm text-white/70">Or write directly: <a className="font-semibold text-[#f4ff3c] underline" href="mailto:agarwalvaibhav2801@gmail.com">agarwalvaibhav2801@gmail.com</a></p></div>
      {state === "done" ? <p role="status" className="self-center rounded-xl border border-white/20 p-5 text-sm">Thank you. Your note has been received and you will hear back soon.</p> : (
        <form onSubmit={submit} className="space-y-3 text-ink">
          <label className="block text-xs font-medium text-white/80">Your name<input required minLength={2} maxLength={120} value={f.name} onChange={(e) => setF({ ...f, name: e.target.value })} className={field} /></label>
          <label className="block text-xs font-medium text-white/80">Email<input required type="email" maxLength={255} value={f.email} onChange={(e) => setF({ ...f, email: e.target.value })} className={field} /></label>
          <label className="block text-xs font-medium text-white/80">Organisation (optional)<input maxLength={160} value={f.organisation} onChange={(e) => setF({ ...f, organisation: e.target.value })} className={field} /></label>
          <label className="block text-xs font-medium text-white/80">Message (optional)<textarea rows={3} maxLength={2000} value={f.message} onChange={(e) => setF({ ...f, message: e.target.value })} className={field} /></label>
          {err && <p role="alert" className="text-xs font-medium text-[#ffb4b4]">{err}</p>}
          <button disabled={state === "busy"} className="w-full rounded-lg bg-[#f4ff3c] py-3 text-sm font-semibold text-ink hover:bg-[#fbff7a] disabled:opacity-60">{state === "busy" ? "Sending…" : "Send"}</button>
        </form>
      )}
    </section>
  );
}
