"use client";
import { useCallback, useEffect, useState } from "react";
import AppHeader from "@/components/AppHeader";
import { api, getToken } from "@/lib/api";

type Post = { id: number; kind: "ask" | "offer"; title: string; body: string; tags: string[]; status: string; created_at: string; replies: number; is_mine: boolean; you_can_help?: string[];
  author: { user_id: number; name: string; headline: string; profile_id: number | null } };
type Reply = { id: number; body: string; created_at: string; name: string; profile_id: number | null };
const field = "mt-1.5 w-full rounded-lg border border-line bg-surface px-3 py-2.5 text-sm outline-none focus:border-ink";
const tabs = [["all", "All"], ["ask", "Questions"], ["offer", "Offers"], ["mine", "Mine"]] as const;
const utc = (iso: string) => new Date(/[zZ]|[+-]\d\d:?\d\d$/.test(iso) ? iso : iso + "Z");
const ago = (iso: string) => { const s = Math.max(0, (Date.now() - utc(iso).getTime()) / 1000); return s < 3600 ? "Just now" : s < 86400 ? `${Math.floor(s / 3600)}h ago` : `${Math.floor(s / 86400)}d ago`; };

function Thread({ p, reload }: { p: Post; reload: () => void }) {
  const [open, setOpen] = useState(false), [replies, setReplies] = useState<Reply[]>([]), [body, setBody] = useState(""), [err, setErr] = useState("");
  const load = useCallback(() => api<Reply[]>(`/ask/${p.id}/replies`).then(setReplies).catch(() => {}), [p.id]);
  useEffect(() => { if (open) load(); }, [open, load]);
  async function send(e: React.FormEvent) { e.preventDefault(); setErr(""); try { await api(`/ask/${p.id}/replies`, { method: "POST", body: { body } }); setBody(""); load(); reload(); } catch (x) { setErr(x instanceof Error ? x.message : "Could not send."); } }
  async function close() { await api(`/ask/${p.id}?status=${p.status === "open" ? "closed" : "open"}`, { method: "PATCH" }).catch(() => {}); reload(); }
  return <li className="rounded-2xl border border-line bg-surface p-5">
    <div className="flex items-start justify-between gap-3"><div><span className="rounded-full border border-line bg-surface-2 px-2 py-0.5 text-[11px] font-semibold text-soft">{p.kind === "ask" ? "Question" : "Offer"}{p.status === "closed" ? " · Closed" : ""}</span><h3 className="mt-2 text-[1rem] font-semibold">{p.title}</h3></div><span className="shrink-0 text-[11px] text-muted">{ago(p.created_at)}</span></div>
    <p className="mt-0.5 text-xs text-muted">{p.is_mine ? "You" : <a className="font-semibold underline" href={p.author.profile_id ? `/profile/${p.author.profile_id}` : "#"}>{p.author.name}</a>}{!p.is_mine && p.author.headline ? ` · ${p.author.headline}` : ""}</p>
    {p.body && <p className="mt-3 whitespace-pre-line text-sm leading-6 text-soft">{p.body}</p>}
    {p.tags.length > 0 && <div className="mt-3 flex flex-wrap gap-1.5">{p.tags.map((t) => <span key={t} className="rounded-full border border-line px-2.5 py-0.5 text-[11px] font-semibold text-soft">{t}</span>)}</div>}
    {!!p.you_can_help?.length && <p className="mt-3 text-xs font-semibold text-accent-ink">You may be able to help: your skills in {p.you_can_help.join(", ")} match.</p>}
    <div className="mt-4 flex gap-3 text-xs font-semibold"><button type="button" onClick={() => setOpen(!open)} className="underline">{open ? "Hide replies" : `Replies (${p.replies})`}</button>{p.is_mine && <button type="button" onClick={close} className="text-muted underline">{p.status === "open" ? "Mark as closed" : "Reopen"}</button>}</div>
    {open && <div className="mt-3 border-t border-line pt-3">
      {replies.map((r) => <div key={r.id} className="mb-3 text-sm"><p className="text-xs text-muted"><b className="text-soft">{r.name}</b> · {ago(r.created_at)}</p><p className="mt-0.5 whitespace-pre-line text-soft">{r.body}</p></div>)}
      {!replies.length && <p className="mb-3 text-xs text-muted">No replies yet. Be the first to help.</p>}
      {p.status === "open" && <form onSubmit={send} className="space-y-2"><textarea required minLength={3} maxLength={1500} rows={2} value={body} onChange={(e) => setBody(e.target.value)} placeholder="Write a helpful reply" className={field} />{err && <p role="alert" className="text-xs font-medium text-rose-700">{err}</p>}<button className="rounded-lg bg-accent-grad px-4 py-2 text-xs font-semibold text-white">Send reply</button></form>}
    </div>}
  </li>;
}

export default function AskPage() {
  const [tab, setTab] = useState<(typeof tabs)[number][0]>("all"), [q, setQ] = useState(""), [posts, setPosts] = useState<Post[]>([]), [loaded, setLoaded] = useState(false), [signed, setSigned] = useState(false);
  const [f, setF] = useState({ kind: "ask", title: "", body: "", tags: "" }), [err, setErr] = useState(""), [busy, setBusy] = useState(false);
  useEffect(() => setSigned(!!getToken()), []);
  const load = useCallback(() => {
    const path = tab === "mine" ? "/ask/mine" : `/ask?${new URLSearchParams({ ...(tab !== "all" ? { kind: tab } : {}), ...(q ? { q } : {}) })}`;
    api<Post[]>(path).then((d) => { setPosts(d); setLoaded(true); }).catch(() => setLoaded(true));
  }, [tab, q]);
  useEffect(() => { const t = setTimeout(load, 200); return () => clearTimeout(t); }, [load]);
  async function post(e: React.FormEvent) {
    e.preventDefault(); setBusy(true); setErr("");
    try { await api("/ask", { method: "POST", body: { ...f, tags: f.tags.split(",").map((t) => t.trim()).filter(Boolean).slice(0, 6) } }); setF({ kind: f.kind, title: "", body: "", tags: "" }); load(); }
    catch (x) { setErr(x instanceof Error ? x.message : "Could not post."); } finally { setBusy(false); }
  }
  return <main className="cl-page min-h-screen bg-transparent text-ink"><AppHeader active="/ask" />
    <div className="mx-auto max-w-5xl px-4 py-8">
      <h1 className="text-2xl font-semibold tracking-tight">Ask the network</h1>
      <p className="mt-1 max-w-2xl text-sm text-soft">Ask a question, or offer your time and skills. Replies come from people in your field and outside it.</p>
      <div className="mt-6 grid items-start gap-5 lg:grid-cols-[1fr_340px]">
        <div>
          <div className="flex flex-wrap items-center gap-3">
            <div className="cl-tabs" role="tablist">{tabs.map(([k, l]) => <button key={k} role="tab" aria-selected={tab === k} onClick={() => setTab(k)} className="cl-tab">{l}</button>)}</div>
            <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search posts" aria-label="Search posts" className="min-w-0 flex-1 rounded-lg border border-line bg-surface px-3 py-2 text-sm outline-none focus:border-ink" />
          </div>
          <ul className="mt-4 space-y-3">{posts.map((p) => <Thread key={p.id} p={p} reload={load} />)}</ul>
          {loaded && !posts.length && <p className="mt-4 rounded-2xl border border-dashed border-line p-8 text-center text-sm text-muted">{tab === "mine" ? "You haven't posted yet." : "Nothing here yet. Post the first question or offer."}</p>}
        </div>
        <form onSubmit={post} className="space-y-3 rounded-2xl border border-line bg-surface p-5 lg:sticky lg:top-20">
          <h2 className="text-sm font-semibold">Post to the network</h2>
          {!signed ? <p className="text-sm text-soft"><a href="/login" className="font-semibold underline">Sign in</a> to ask or offer help.</p> : <>
            <div className="cl-tabs" role="tablist">{(["ask", "offer"] as const).map((k) => <button type="button" key={k} role="tab" aria-selected={f.kind === k} onClick={() => setF({ ...f, kind: k })} className="cl-tab">{k === "ask" ? "I need help" : "I can help"}</button>)}</div>
            <label className="block text-xs font-medium text-soft">{f.kind === "ask" ? "Your question" : "What you offer"}<input required minLength={8} maxLength={140} value={f.title} onChange={(e) => setF({ ...f, title: e.target.value })} placeholder={f.kind === "ask" ? "How do I price wedding photography?" : "Free portfolio reviews on weekends"} className={field} /></label>
            <label className="block text-xs font-medium text-soft">Details<textarea maxLength={1500} rows={3} value={f.body} onChange={(e) => setF({ ...f, body: e.target.value })} className={field} /></label>
            <label className="block text-xs font-medium text-soft">Skills or topics, separated by commas<input value={f.tags} onChange={(e) => setF({ ...f, tags: e.target.value })} placeholder="Photography, Pricing" className={field} /></label>
            {err && <p role="alert" className="text-xs font-medium text-rose-700">{err}</p>}
            <button disabled={busy} className="w-full rounded-lg bg-accent-grad py-2.5 text-xs font-semibold text-white disabled:opacity-50">{busy ? "Posting…" : "Post"}</button>
          </>}
        </form>
      </div>
    </div></main>;
}
