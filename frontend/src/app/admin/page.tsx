"use client";
import AdminPayouts from "@/components/AdminPayouts";
import { useCallback, useEffect, useState } from "react";
import AppHeader from "@/components/AppHeader";
import { api, getToken } from "@/lib/api";

type Check = { key: string; ok: boolean; label: string; detail: string };
type Overview = { metrics: Record<string, number>; signups_14d: { day: string; count: number }[]; definitions: Record<string, string>; checks: Check[] };
type Rep = { id: number; reason: string; details: string; created_at: string; reporter: string; reported: { user_id: number; name: string; suspended: boolean; other_reports: number }; action: { status: string; note: string } | null };
const tabs = [["overview", "Overview"], ["retention", "Retention"], ["payments", "Payments"], ["reports", "Reports"], ["content", "Content"], ["stories", "Progress stories"], ["members", "Members"], ["inquiries", "Investor enquiries"], ["log", "Audit log"]] as const;
const box = "rounded-2xl border border-line bg-surface p-5 shadow-sm";
const field = "rounded-lg border border-line bg-surface px-3 py-2 text-sm";
const when = (iso: string) => new Date(/[zZ]|[+-]\d\d:?\d\d$/.test(iso) ? iso : iso + "Z").toLocaleString([], { dateStyle: "medium", timeStyle: "short" });
const LABELS: Record<string, string> = { members: "Members", new_7d: "New this week", new_30d: "New this month", active_7d: "Active this week", active_share: "Active share (%)", connections: "Connections made", messages_7d: "Messages this week", posts_7d: "Posts this week", open_reports: "Open reports", inquiries: "Investor enquiries" };

export default function AdminPage() {
  const [ok, setOk] = useState<boolean | null>(null), [tab, setTab] = useState<(typeof tabs)[number][0]>("overview"), [msg, setMsg] = useState("");
  const [ret, setRet] = useState<any>(null), [led, setLed] = useState<any>(null), [ov, setOv] = useState<Overview | null>(null), [reps, setReps] = useState<Rep[]>([]), [repFilter, setRepFilter] = useState("open"), [posts, setPosts] = useState<any[]>([]), [stories, setStories] = useState<any[]>([]), [users, setUsers] = useState<any[]>([]), [inq, setInq] = useState<any[]>([]), [log, setLog] = useState<any[]>([]), [q, setQ] = useState("");
  useEffect(() => { if (!getToken()) { setOk(false); return; } api<{ is_admin: boolean }>("/admin/me").then((d) => setOk(d.is_admin)).catch(() => setOk(false)); }, []);
  const load = useCallback(() => {
    if (!ok) return;
    const run = (p: Promise<any>, set: (v: any) => void) => p.then(set).catch((e) => setMsg(e instanceof Error ? e.message : "Could not load."));
    if (tab === "overview") run(api("/admin/overview"), setOv);
    if (tab === "retention") run(api("/admin/retention?weeks=8"), setRet);
    if (tab === "payments") run(api("/payments/admin/ledger"), setLed);
    if (tab === "reports") run(api(`/admin/reports?status=${repFilter}`), setReps);
    if (tab === "content") run(api(`/admin/posts?q=${encodeURIComponent(q)}`), setPosts);
    if (tab === "stories") run(api(`/admin/stories?q=${encodeURIComponent(q)}`), setStories);
    if (tab === "members") run(api(`/admin/users?q=${encodeURIComponent(q)}`), setUsers);
    if (tab === "inquiries") run(api("/admin/inquiries"), setInq);
    if (tab === "log") run(api("/admin/log"), setLog);
  }, [ok, tab, repFilter, q]);
  useEffect(() => { const t = setTimeout(load, 200); return () => clearTimeout(t); }, [load]);
  async function act(fn: () => Promise<any>, done: string) { setMsg(""); try { const r = await fn(); setMsg(typeof r?.message === "string" ? r.message : done); load(); } catch (e) { setMsg(e instanceof Error ? e.message : "Something went wrong."); } }
  const resolve = (id: number, action: string) => { const note = action === "dismiss" ? "" : window.prompt("Add a short note for the audit log (optional)") ?? ""; if (action === "suspend" && !window.confirm("Suspend this account? They will be signed out and unable to log in.")) return; act(() => api(`/admin/reports/${id}/resolve`, { method: "POST", body: { action, note } }), "Report handled."); };

  if (ok === null) return <main className="cl-page min-h-screen"><AppHeader /><p className="p-10 text-center text-sm text-muted">Checking access…</p></main>;
  if (!ok) return <main className="cl-page min-h-screen"><AppHeader /><div className="mx-auto max-w-md p-10 text-center"><h1 className="text-xl font-semibold">Admin only</h1><p className="mt-2 text-sm text-soft">This area is for the Crosslore team. If you should have access, ask the founder to add your email to ADMIN_EMAILS.</p><a href="/" className="mt-4 inline-block text-sm font-semibold underline">Back to home</a></div></main>;
  const max = Math.max(1, ...(ov?.signups_14d.map((d) => d.count) ?? [1]));
  return <main className="cl-page min-h-screen bg-transparent text-ink"><AppHeader />
    <div className="mx-auto max-w-5xl px-4 py-8">
      <h1 className="text-2xl font-semibold tracking-tight">Admin</h1>
      <div className="cl-tabs mt-4" role="tablist">{tabs.map(([k, l]) => <button key={k} role="tab" aria-selected={tab === k} onClick={() => { setTab(k); setMsg(""); setQ(""); }} className="cl-tab">{l}</button>)}</div>
      {msg && <p role="status" className="mt-4 rounded-xl border border-line bg-surface p-3 text-sm">{msg}</p>}

      {tab === "overview" && ov && <div className="mt-5 space-y-5">
        <section className={box}><h2 className="font-semibold">Launch checklist</h2><ul className="mt-3 divide-y divide-line">{ov.checks.map((c) => <li key={c.key} className="flex gap-3 py-2.5"><span aria-hidden className={`mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-full text-[11px] font-bold ${c.ok ? "bg-ink text-[#f4ff3c]" : "bg-rose-100 text-rose-700"}`}>{c.ok ? "✓" : "!"}</span><div><p className="text-sm font-medium">{c.label}</p>{!c.ok && <p className="text-xs text-soft">{c.detail}</p>}</div></li>)}</ul>
          <button onClick={() => act(() => api("/admin/test-email", { method: "POST" }), "Done.")} className="mt-3 rounded-lg border border-line px-4 py-2 text-xs font-semibold hover:bg-surface-2">Send me a test email</button></section>
        <section className={box}><h2 className="font-semibold">Usage</h2><dl className="mt-4 grid grid-cols-2 gap-x-6 gap-y-5 sm:grid-cols-5">{Object.entries(ov.metrics).map(([k, v]) => <div key={k}><dd className="text-2xl font-semibold tabular-nums">{v.toLocaleString("en-IN")}</dd><dt className="text-xs text-soft">{LABELS[k] ?? k}</dt></div>)}</dl><p className="mt-4 text-xs text-muted">Active means: {ov.definitions.active_7d}</p></section>
        <section className={box}><h2 className="font-semibold">Sign-ups, last 14 days</h2><div className="mt-4 flex h-32 items-end gap-1.5" role="img" aria-label="Daily sign-ups">{ov.signups_14d.map((d) => <div key={d.day} className="flex flex-1 flex-col items-center justify-end gap-1" title={`${d.day}: ${d.count}`}><span className="text-[10px] tabular-nums text-muted">{d.count || ""}</span><div className="w-full rounded-t bg-ink" style={{ height: `${Math.max(2, (d.count / max) * 90)}%`, opacity: d.count ? 1 : 0.15 }} /></div>)}</div><div className="mt-1 flex justify-between text-[10px] text-muted"><span>{ov.signups_14d[0].day}</span><span>{ov.signups_14d[13].day}</span></div></section>
      </div>}

      {tab === "retention" && ret && <div className="mt-5 space-y-5">
        <section className={box}><h2 className="font-semibold">Active members</h2>
          <dl className="mt-4 grid grid-cols-2 gap-x-6 gap-y-5 sm:grid-cols-5">{([["dau", "Today"], ["wau", "Last 7 days"], ["mau", "Last 30 days"], ["total_members", "All members"], ["stickiness", "Daily ÷ monthly (%)"]] as const).map(([k, l]) => <div key={k}><dd className="text-2xl font-semibold tabular-nums">{ret[k] ?? "–"}</dd><dt className="text-xs text-soft">{l}</dt></div>)}</dl></section>
        <section className={box}><h2 className="font-semibold">Weekly retention by sign-up week</h2>
          <p className="mt-1 text-xs text-muted">Each row is the people who joined that week. Each column is the share who came back that many weeks later. Higher is better.</p>
          <div className="mt-4 overflow-x-auto"><table className="w-full min-w-[560px] border-separate border-spacing-1 text-center text-xs"><thead><tr className="text-muted"><th className="text-left font-medium">Joined week of</th><th className="font-medium">Members</th>{Array.from({ length: 8 }, (_, i) => <th key={i} className="font-medium">{i === 0 ? "Week 0" : `+${i}`}</th>)}</tr></thead>
            <tbody>{ret.cohorts.map((c: any) => <tr key={c.start}><td className="whitespace-nowrap text-left font-semibold">{c.label}</td><td className="tabular-nums">{c.size}</td>
              {Array.from({ length: 8 }, (_, i) => { const w = c.weeks[i]; if (!w || w.pct === null) return <td key={i} className="rounded bg-surface-2 py-2 text-muted">{w ? "–" : ""}</td>;
                return <td key={i} title={`${w.active} of ${c.size} active${w.partial ? " (week in progress)" : ""}`} className="rounded py-2 font-semibold tabular-nums" style={{ background: `rgba(11,11,11,${0.08 + (w.pct / 100) * 0.82})`, color: w.pct > 45 ? "#fff" : "#0b0b0b", opacity: w.partial ? 0.6 : 1 }}>{w.pct}%</td>; })}</tr>)}</tbody></table></div>
          <p className="mt-4 text-xs text-muted">{ret.definition}</p></section>
      </div>}

      {tab === "payments" && <AdminPayouts />}

      {tab === "payments" && led && <section className="mt-5 rounded-2xl border border-line bg-surface p-5">
        <h2 className="font-semibold">Payments</h2>
        <p className="mt-1 text-2xl font-semibold tabular-nums">₹{led.total_collected.toLocaleString("en-IN")} <span className="text-sm font-normal text-muted">collected</span></p>
        <p className="mt-1 text-xs text-muted">{led.payout_note}</p>
        <div className="mt-4 overflow-x-auto"><table className="w-full text-left text-xs"><thead><tr className="text-muted"><th className="py-2 pr-3">Paid by</th><th className="pr-3">For</th><th className="pr-3">Mentor to pay out</th><th className="pr-3">Amount</th><th className="pr-3">Status</th><th>Razorpay id</th></tr></thead>
          <tbody>{led.payments.map((p: any) => <tr key={p.id} className="border-t border-line"><td className="py-2 pr-3 font-semibold">{p.who}</td><td className="pr-3">{p.purpose === "plan" ? p.detail + " plan" : p.detail}</td><td className="pr-3">{p.mentor || "–"}</td><td className="pr-3 tabular-nums">₹{p.amount}</td><td className={"pr-3 font-semibold " + (p.status === "needs_refund" ? "text-rose-700" : "")}>{p.status === "needs_refund" ? "Needs refund" : "Paid"}</td><td className="font-mono">{p.payment_id}</td></tr>)}</tbody></table>
          {!led.payments.length && <p className="py-6 text-center text-sm text-muted">No payments yet.</p>}</div></section>}

      {tab === "reports" && <section className="mt-5"><div className="cl-tabs" role="tablist">{["open", "handled", "all"].map((k) => <button key={k} role="tab" aria-selected={repFilter === k} onClick={() => setRepFilter(k)} className="cl-tab capitalize">{k}</button>)}</div>
        <ul className="mt-4 space-y-3">{reps.map((r) => <li key={r.id} className={box}><div className="flex flex-wrap items-start justify-between gap-2"><div><p className="text-sm"><b>{r.reported.name}</b> reported by {r.reporter} <span className="text-muted">· {when(r.created_at)}</span></p><p className="mt-1 text-sm font-medium">{r.reason}</p>{r.details && <p className="mt-1 text-sm text-soft">{r.details}</p>}<p className="mt-1 text-xs text-muted">{r.reported.other_reports} report{r.reported.other_reports === 1 ? "" : "s"} against this member{r.reported.suspended ? " · currently suspended" : ""}</p></div>
          {r.action ? <span className="rounded-full border border-line px-3 py-1 text-xs font-semibold capitalize">{r.action.status}</span> : <div className="flex flex-wrap gap-2"><button onClick={() => resolve(r.id, "dismiss")} className="rounded-lg border border-line px-3 py-2 text-xs font-semibold">Dismiss</button><button onClick={() => resolve(r.id, "warn")} className="rounded-lg border border-line px-3 py-2 text-xs font-semibold">Warn</button><button onClick={() => resolve(r.id, "suspend")} className="rounded-lg bg-ink px-3 py-2 text-xs font-semibold text-white">Suspend</button></div>}</div>{r.action?.note && <p className="mt-2 text-xs text-soft">Note: {r.action.note}</p>}</li>)}</ul>
        {!reps.length && <p className="mt-4 rounded-2xl border border-dashed border-line p-8 text-center text-sm text-muted">Nothing here.</p>}</section>}

      {tab === "content" && <section className="mt-5"><input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search posts" aria-label="Search posts" className={field + " w-full max-w-sm"} />
        <ul className="mt-4 space-y-3">{posts.map((p) => <li key={p.id} className={box + " flex items-start justify-between gap-4"}><div className="min-w-0"><p className="text-xs text-muted">{p.author} · {when(p.created_at)}</p><p className="mt-1 whitespace-pre-line break-words text-sm">{p.body}</p></div><button onClick={() => { if (window.confirm("Remove this post permanently?")) act(() => api(`/admin/posts/${p.id}?note=${encodeURIComponent("Removed by admin")}`, { method: "DELETE" }), "Post removed."); }} className="shrink-0 rounded-lg border border-line px-3 py-2 text-xs font-semibold text-rose-700">Remove</button></li>)}</ul>
        {!posts.length && <p className="mt-4 text-sm text-muted">No posts found.</p>}</section>}

      {tab === "stories" && <section className="mt-5"><input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search progress stories" aria-label="Search progress stories" className={field + " w-full max-w-sm"} />
        <ul className="mt-4 space-y-3">{stories.map((s) => <li key={s.id} className={box + " flex items-start justify-between gap-4"}><div className="min-w-0"><p className="text-xs text-muted">{s.author} · {s.milestone} · {when(s.created_at)}</p><p className="mt-1 font-semibold">{s.title}</p><p className="mt-2 whitespace-pre-line break-words text-sm text-soft">{s.body}</p><p className="mt-2 text-[11px] text-muted">Visibility: {s.visibility}</p></div><button onClick={() => { if (window.confirm("Remove this progress story permanently?")) act(() => api(`/admin/stories/${s.id}?note=${encodeURIComponent("Removed by admin")}`, { method: "DELETE" }), "Progress story removed."); }} className="shrink-0 rounded-lg border border-line px-3 py-2 text-xs font-semibold text-rose-700">Remove</button></li>)}</ul>
        {!stories.length && <p className="mt-4 text-sm text-muted">No progress stories found.</p>}</section>}

      {tab === "members" && <section className="mt-5"><input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search name or email" aria-label="Search members" className={field + " w-full max-w-sm"} />
        <ul className="mt-4 divide-y divide-line overflow-hidden rounded-2xl border border-line bg-surface">{users.map((u) => <li key={u.user_id} className="flex items-center justify-between gap-3 p-4"><div className="min-w-0"><p className="truncate text-sm font-semibold">{u.name || "No profile"}{u.suspended && <span className="ml-2 rounded-full bg-rose-100 px-2 py-0.5 text-[11px] text-rose-700">Suspended</span>}</p><p className="truncate text-xs text-muted">{u.email} · joined {when(u.joined)}</p></div>
          <button onClick={() => { if (u.suspended || window.confirm("Suspend this account?")) act(() => api(`/admin/users/${u.user_id}/status?active=${u.suspended}`, { method: "POST" }), u.suspended ? "Member reinstated." : "Member suspended."); }} className="shrink-0 rounded-lg border border-line px-3 py-2 text-xs font-semibold">{u.suspended ? "Reinstate" : "Suspend"}</button></li>)}</ul></section>}

      {tab === "inquiries" && <ul className="mt-5 space-y-3">{inq.map((r) => <li key={r.id} className={box}><p className="text-sm font-semibold">{r.name}{r.organisation && <span className="font-normal text-soft"> · {r.organisation}</span>}</p><a href={`mailto:${r.email}`} className="text-sm underline">{r.email}</a><p className="mt-1 text-xs text-muted">{when(r.created_at)}</p>{r.message && <p className="mt-2 whitespace-pre-line text-sm text-soft">{r.message}</p>}</li>)}{!inq.length && <p className="text-sm text-muted">No enquiries yet.</p>}</ul>}

      {tab === "log" && <ul className="mt-5 divide-y divide-line overflow-hidden rounded-2xl border border-line bg-surface">{log.map((l) => <li key={l.id} className="p-4 text-sm"><b>{l.admin}</b> {l.action.replace("_", " ")} · {l.target} <span className="text-muted">· {when(l.at)}</span>{l.note && <p className="text-xs text-soft">{l.note}</p>}</li>)}{!log.length && <li className="p-6 text-sm text-muted">No actions yet.</li>}</ul>}
    </div></main>;
}
