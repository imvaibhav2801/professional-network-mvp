"use client";
import { useCallback, useEffect, useRef, useState } from "react";
import { useParams } from "next/navigation";
import AppHeader from "@/components/AppHeader";
import { api, getToken } from "@/lib/api";

type Room = { id: number; title: string; purpose: string; topic: string; room_url: string; is_owner: boolean; members: { user_id: number; name: string; owner: boolean }[] };
type Msg = { id: number; name: string; body: string; created_at: string; mine: boolean };
type Task = { id: number; title: string; due_date: string; status: "todo" | "doing" | "done"; by: string; assignee: { user_id: number; name: string } | null; mine: boolean };
type Link = { id: number; title: string; url: string; by: string; mine: boolean };
const field = "w-full rounded-lg border border-line bg-surface px-3 py-2.5 text-sm outline-none focus:border-ink";
const tabs = [["chat", "Chat"], ["tasks", "Tasks"], ["links", "Links"], ["members", "Members"]] as const;
const COLS: [Task["status"], string][] = [["todo", "To do"], ["doing", "In progress"], ["done", "Done"]];
const utc = (iso: string) => new Date(/[zZ]|[+-]\d\d:?\d\d$/.test(iso) ? iso : iso + "Z");
const time = (iso: string) => utc(iso).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });

export default function RoomPage() {
  const id = String(useParams().id);
  const base = `/engage/rooms/${id}`;
  const [room, setRoom] = useState<Room | null>(null), [err, setErr] = useState(""), [tab, setTab] = useState<(typeof tabs)[number][0]>("chat");
  const [msgs, setMsgs] = useState<Msg[]>([]), [text, setText] = useState(""), [tasks, setTasks] = useState<Task[]>([]), [links, setLinks] = useState<Link[]>([]);
  const [nt, setNt] = useState({ title: "", assignee_id: "", due_date: "" }), [nl, setNl] = useState({ title: "", url: "" }), [formErr, setFormErr] = useState("");
  const last = useRef(0), bottom = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!getToken()) { setErr("Sign in to open this room."); return; }
    api<Room>(base).then(setRoom).catch((e) => setErr(e instanceof Error ? e.message : "Could not open this room."));
  }, [base]);

  const poll = useCallback(async () => {
    try {
      const m = await api<Msg[]>(`${base}/messages?after=${last.current}`);
      if (m.length) { last.current = m[m.length - 1].id; setMsgs((x) => [...x, ...m]); }
    } catch {}
  }, [base]);
  useEffect(() => { if (!room) return; poll(); const t = setInterval(() => { if (!document.hidden) poll(); }, 5000); return () => clearInterval(t); }, [room, poll]);
  useEffect(() => { bottom.current?.scrollIntoView({ block: "nearest" }); }, [msgs.length, tab]);
  const loadTasks = useCallback(() => api<Task[]>(`${base}/tasks`).then(setTasks).catch(() => {}), [base]);
  const loadLinks = useCallback(() => api<Link[]>(`${base}/links`).then(setLinks).catch(() => {}), [base]);
  useEffect(() => { if (room) { loadTasks(); loadLinks(); } }, [room, loadTasks, loadLinks]);

  async function run(fn: () => Promise<unknown>) { setFormErr(""); try { await fn(); } catch (e) { setFormErr(e instanceof Error ? e.message : "Something went wrong."); } }
  const send = (e: React.FormEvent) => { e.preventDefault(); if (!text.trim()) return; run(async () => { await api(`${base}/messages`, { method: "POST", body: { body: text.trim() } }); setText(""); await poll(); }); };
  const addTask = (e: React.FormEvent) => { e.preventDefault(); run(async () => { await api(`${base}/tasks`, { method: "POST", body: { title: nt.title, due_date: nt.due_date, assignee_id: nt.assignee_id ? Number(nt.assignee_id) : null } }); setNt({ title: "", assignee_id: "", due_date: "" }); await loadTasks(); }); };
  const addLink = (e: React.FormEvent) => { e.preventDefault(); run(async () => { await api(`${base}/links`, { method: "POST", body: nl }); setNl({ title: "", url: "" }); await loadLinks(); }); };

  if (err) return <main className="cl-page min-h-screen p-10 text-center text-sm text-soft"><AppHeader active="/engage" /><p className="mt-10">{err}</p><a href="/engage" className="mt-3 inline-block font-semibold underline">Back to collaboration</a></main>;
  if (!room) return <main className="cl-page min-h-screen"><AppHeader active="/engage" /><p className="p-10 text-center text-sm text-muted">Opening room…</p></main>;

  return <main className="cl-page min-h-screen bg-transparent text-ink"><AppHeader active="/engage" />
    <div className="mx-auto max-w-4xl px-4 py-7">
      <a href="/engage" className="text-xs font-semibold text-soft underline">Collaboration</a>
      <div className="mt-2 flex flex-wrap items-start justify-between gap-3"><div><h1 className="text-2xl font-semibold tracking-tight">{room.title}</h1><p className="mt-1 text-sm text-soft">{room.topic}{room.purpose ? ` · ${room.purpose}` : ""}</p></div>
        <a href={room.room_url} target="_blank" rel="noopener noreferrer" className="rounded-lg bg-accent-grad px-4 py-2.5 text-xs font-semibold text-white">Start video call</a></div>
      <div className="cl-tabs mt-5" role="tablist">{tabs.map(([k, l]) => <button key={k} role="tab" aria-selected={tab === k} onClick={() => setTab(k)} className="cl-tab">{l}</button>)}</div>
      {formErr && <p role="alert" className="mt-3 rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs font-medium text-rose-700">{formErr}</p>}

      {tab === "chat" && <section className="mt-4 rounded-2xl border border-line bg-surface">
        <div className="h-[52vh] space-y-3 overflow-y-auto p-4" aria-live="polite">
          {!msgs.length && <p className="pt-10 text-center text-sm text-muted">No messages yet. Say hello to the room.</p>}
          {msgs.map((m) => <div key={m.id} className={`flex ${m.mine ? "justify-end" : ""}`}><div className={`max-w-[80%] rounded-2xl border px-3.5 py-2 text-sm ${m.mine ? "border-ink bg-surface-2" : "border-line bg-surface"}`}>{!m.mine && <p className="text-[11px] font-semibold text-soft">{m.name}</p>}<p className="whitespace-pre-wrap break-words text-ink">{m.body}</p><p className="mt-0.5 text-[10px] text-muted">{time(m.created_at)}</p></div></div>)}
          <div ref={bottom} />
        </div>
        <form onSubmit={send} className="flex gap-2 border-t border-line p-3"><input value={text} maxLength={1500} onChange={(e) => setText(e.target.value)} placeholder="Write a message" aria-label="Message" className={field} /><button className="rounded-lg bg-accent-grad px-5 text-xs font-semibold text-white">Send</button></form>
      </section>}

      {tab === "tasks" && <section className="mt-4">
        <form onSubmit={addTask} className="grid gap-2 rounded-2xl border border-line bg-surface p-4 sm:grid-cols-[1fr_170px_150px_auto]">
          <input required minLength={2} maxLength={140} value={nt.title} onChange={(e) => setNt({ ...nt, title: e.target.value })} placeholder="New task" aria-label="Task title" className={field} />
          <select value={nt.assignee_id} onChange={(e) => setNt({ ...nt, assignee_id: e.target.value })} aria-label="Assign to" className={field}><option value="">Unassigned</option>{room.members.map((m) => <option key={m.user_id} value={m.user_id}>{m.name}</option>)}</select>
          <input value={nt.due_date} onChange={(e) => setNt({ ...nt, due_date: e.target.value })} placeholder="Due (e.g. 12 Jan)" aria-label="Due date" maxLength={40} className={field} />
          <button className="rounded-lg bg-accent-grad px-5 py-2.5 text-xs font-semibold text-white">Add task</button>
        </form>
        <div className="mt-4 grid gap-3 md:grid-cols-3">{COLS.map(([s, label]) => <div key={s} className="rounded-2xl border border-line bg-surface-2 p-3"><h2 className="text-xs font-semibold text-soft">{label} ({tasks.filter((t) => t.status === s).length})</h2>
          <ul className="mt-2 space-y-2">{tasks.filter((t) => t.status === s).map((t) => <li key={t.id} className="rounded-xl border border-line bg-surface p-3"><p className="text-sm font-medium">{t.title}</p><p className="mt-1 text-[11px] text-muted">{t.assignee ? `For ${t.assignee.name}` : "Unassigned"}{t.due_date ? ` · Due ${t.due_date}` : ""}</p>
            <div className="mt-2 flex flex-wrap gap-1.5">{COLS.filter(([k]) => k !== s).map(([k, l]) => <button key={k} type="button" onClick={() => run(async () => { await api(`${base}/tasks/${t.id}?status=${k}`, { method: "PATCH" }); await loadTasks(); })} className="rounded-md border border-line px-2 py-1 text-[11px] font-semibold text-soft hover:bg-surface-2">Move to {l.toLowerCase()}</button>)}{(t.mine || room.is_owner) && <button type="button" onClick={() => run(async () => { await api(`${base}/tasks/${t.id}`, { method: "DELETE" }); await loadTasks(); })} className="px-1 text-[11px] text-muted underline">Delete</button>}</div></li>)}</ul></div>)}</div>
      </section>}

      {tab === "links" && <section className="mt-4">
        <form onSubmit={addLink} className="grid gap-2 rounded-2xl border border-line bg-surface p-4 sm:grid-cols-[200px_1fr_auto]">
          <input required maxLength={80} value={nl.title} onChange={(e) => setNl({ ...nl, title: e.target.value })} placeholder="Title (e.g. Figma file)" aria-label="Link title" className={field} />
          <input required type="url" value={nl.url} onChange={(e) => setNl({ ...nl, url: e.target.value })} placeholder="https://" aria-label="Link address" className={field} />
          <button className="rounded-lg bg-accent-grad px-5 py-2.5 text-xs font-semibold text-white">Share link</button>
        </form>
        <ul className="mt-4 space-y-2">{links.map((l) => <li key={l.id} className="flex items-center justify-between gap-3 rounded-xl border border-line bg-surface p-3.5"><div className="min-w-0"><a href={l.url} target="_blank" rel="noopener noreferrer" className="block truncate text-sm font-semibold underline">{l.title}</a><p className="truncate text-[11px] text-muted">{l.url} · shared by {l.by}</p></div>{(l.mine || room.is_owner) && <button type="button" onClick={() => run(async () => { await api(`${base}/links/${l.id}`, { method: "DELETE" }); await loadLinks(); })} className="shrink-0 text-xs text-muted underline">Remove</button>}</li>)}</ul>
        {!links.length && <p className="mt-4 rounded-2xl border border-dashed border-line p-8 text-center text-sm text-muted">No shared links yet. Add a document, design or folder your team needs.</p>}
      </section>}

      {tab === "members" && <ul className="mt-4 grid gap-2 sm:grid-cols-2">{room.members.map((m) => <li key={m.user_id} className="flex items-center justify-between rounded-xl border border-line bg-surface p-3.5 text-sm font-medium">{m.name}{m.owner && <span className="rounded-full border border-line px-2 py-0.5 text-[11px] font-semibold text-soft">Owner</span>}</li>)}</ul>}
    </div></main>;
}
