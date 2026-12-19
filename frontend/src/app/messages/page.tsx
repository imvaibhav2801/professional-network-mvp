"use client";
import { useCallback, useEffect, useRef, useState } from "react";
import AppHeader from "@/components/AppHeader";
import Avatar from "@/components/Avatar";
import { api, getToken } from "@/lib/api";

type Convo = { user_id: number; profile_id: number | null; display_name: string; headline?: string; last_message?: string; last_at?: string; unread: number };
type Message = { id: number; sender_id: number; body: string; created_at: string };

export default function MessagesPage() {
  const [convos, setConvos] = useState<Convo[]>([]);
  const [target, setTarget] = useState<number | null>(null);
  const [extra, setExtra] = useState<Convo | null>(null);
  const [items, setItems] = useState<Message[]>([]);
  const [draft, setDraft] = useState("");
  const [error, setError] = useState("");
  const [me, setMe] = useState<number | null>(null);
  const [sending, setSending] = useState(false);
  const [loaded, setLoaded] = useState(false);
  const end = useRef<HTMLDivElement>(null);

  const loadConvos = useCallback(async () => {
    try { setConvos(await api<Convo[]>("/inbox/conversations")); } catch (e) { setError(e instanceof Error ? e.message : "Could not load conversations."); }
    setLoaded(true);
  }, []);

  useEffect(() => {
    if (!getToken()) { setError("Sign in to read your messages."); setLoaded(true); return; }
    const q = new URLSearchParams(window.location.search);
    const to = Number(q.get("to") || q.get("person"));
    if (to) {
      setTarget(to);
      api<any[]>("/connections/").then((rows) => {
        const r = rows.find((x) => x.person?.user_id === to);
        if (r) setExtra({ user_id: to, profile_id: r.person.profile_id, display_name: r.person.display_name, headline: r.person.headline, unread: 0 });
      }).catch(() => {});
    }
    api<any>("/auth/me").then((u) => setMe(Number(u.id))).catch(() => {});
    loadConvos();
  }, [loadConvos]);

  const load = useCallback(async () => {
    if (!target) return;
    try { const d = await api<Message[]>(`/messages/${target}`); setItems(Array.isArray(d) ? d : []); setError(""); } catch (e) { setError(e instanceof Error ? e.message : "Could not refresh messages."); }
  }, [target]);

  useEffect(() => {
    if (!target) return;
    load().then(loadConvos);
    const t = window.setInterval(() => { if (!document.hidden) load(); }, 6000);
    return () => window.clearInterval(t);
  }, [target, load, loadConvos]);
  useEffect(() => { end.current?.scrollIntoView({ block: "end" }); }, [items.length]);

  async function send(e: React.FormEvent) {
    e.preventDefault();
    if (!target || !draft.trim() || sending) return;
    setSending(true);
    try {
      const d = await api<Message>(`/messages/${target}`, { method: "POST", body: { body: draft.trim() } });
      setItems((v) => [...v, { id: d.id, sender_id: me ?? -1, body: d.body, created_at: d.created_at }]);
      setDraft(""); setError(""); loadConvos();
    } catch (err) { setError(err instanceof Error ? err.message : "Could not send message."); }
    setSending(false);
  }

  const current = convos.find((c) => c.user_id === target) || (extra && extra.user_id === target ? extra : null);
  const list = extra && !convos.some((c) => c.user_id === extra.user_id) ? [extra, ...convos] : convos;

  return (
    <div className="min-h-screen text-ink">
      <AppHeader active="/messages" />
      <main className="mx-auto max-w-5xl px-4 py-6">
        <h1 className="text-2xl font-semibold tracking-tight">Messages</h1>
        {error && <p role="alert" className="mt-3 rounded-lg border border-line bg-surface-2 p-3 text-sm">{error}</p>}
        <div className="mt-4 grid h-[calc(100vh-230px)] min-h-[480px] overflow-hidden rounded-2xl border border-line bg-surface md:grid-cols-[300px_1fr]">
          <aside className={`overflow-y-auto border-line md:border-r ${target ? "hidden md:block" : ""}`}>
            {list.map((c) => (
              <button key={c.user_id} onClick={() => setTarget(c.user_id)} className={`flex w-full items-center gap-3 px-4 py-3 text-left ${target === c.user_id ? "bg-surface-2" : "hover:bg-surface-2"}`}>
                <Avatar id={c.profile_id} name={c.display_name} size={44} />
                <span className="min-w-0 flex-1"><b className="block truncate text-sm">{c.display_name}</b><span className="block truncate text-xs text-muted">{c.last_message || "Start a conversation"}</span></span>
                {c.unread > 0 && <span className="rounded-full bg-accent px-2 py-0.5 text-[10px] font-bold text-white">{c.unread}</span>}
              </button>))}
            {loaded && !list.length && <p className="p-6 text-sm text-muted">No conversations yet. Message someone from <a href="/network" className="font-semibold text-accent-ink underline">your network</a>.</p>}
          </aside>
          <section className={`flex min-h-0 flex-col ${target ? "" : "hidden md:flex"}`}>
            {target ? <>
              <div className="flex items-center gap-3 border-b border-line p-3">
                <button onClick={() => setTarget(null)} className="rounded-lg px-2 py-1 text-sm md:hidden" aria-label="Back to conversations">←</button>
                <Avatar id={current?.profile_id} name={current?.display_name || "Member"} size={36} />
                <div className="min-w-0">{current?.profile_id ? <a href={`/profile/${current.profile_id}`} className="block truncate text-sm font-semibold hover:underline">{current.display_name}</a> : <b className="text-sm">{current?.display_name || "Crosslore member"}</b>}<span className="block truncate text-xs text-muted">{current?.headline}</span></div>
              </div>
              <div className="flex-1 space-y-2 overflow-y-auto p-4" aria-live="polite">
                {items.map((m) => <div key={m.id} className={`max-w-[80%] whitespace-pre-wrap rounded-2xl px-3.5 py-2 text-sm ${m.sender_id === me ? "ml-auto bg-ink text-base" : "bg-surface-2 text-soft"}`}>{m.body}<div className="mt-1 text-[10px] opacity-60">{new Date(m.created_at).toLocaleString([], { month: "short", day: "numeric", hour: "2-digit", minute: "2-digit" })}</div></div>)}
                {!items.length && <p className="text-sm text-muted">Say hello. A short note about why you are reaching out gets the best replies.</p>}
                <div ref={end} />
              </div>
              <form onSubmit={send} className="flex gap-2 border-t border-line p-3">
                <input value={draft} onChange={(e) => setDraft(e.target.value)} maxLength={4000} aria-label="Message" placeholder="Write a message" className="flex-1 rounded-xl bg-surface-2 px-4 py-2.5 text-sm outline-none" />
                <button disabled={sending || !draft.trim()} className="rounded-xl bg-accent-grad px-5 text-sm font-semibold text-white disabled:opacity-40">Send</button>
              </form></> : <div className="m-auto p-8 text-center text-sm text-muted">Select a conversation to read it.</div>}
          </section>
        </div>
      </main>
    </div>
  );
}
