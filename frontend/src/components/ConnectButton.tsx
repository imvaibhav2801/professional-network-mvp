"use client";
import { useCallback, useEffect, useRef, useState } from "react";
import { api, getToken } from "@/lib/api";
import { Icon } from "@/components/Icon";

export type ConnState = { state: "none" | "pending_out" | "pending_in" | "connected" | "cooldown" | "blocked"; request_id: number | null; retry_after: string | null };

/** Connection state for many people with one request. */
export function useConnectionStates(userIds: number[]) {
  const [states, setStates] = useState<Record<string, ConnState>>({});
  const key = [...new Set(userIds)].sort((a, b) => a - b).join(",");
  const refresh = useCallback(async () => {
    if (!key || !getToken()) return;
    try {
      setStates(await api<Record<string, ConnState>>(`/connections/statuses?ids=${key}`));
    } catch {
      /* buttons fall back to "Connect"; the server still enforces every rule */
    }
  }, [key]);
  useEffect(() => { refresh(); }, [refresh]);
  return { states, refresh, set: (id: number, s: ConnState) => setStates((v) => ({ ...v, [String(id)]: s })) };
}

type Props = {
  userId: number;
  name: string;
  state?: ConnState;
  /** Why this person is shown, used to write a better starter note. */
  context?: string;
  /** Profile id, enables "Draft with AI". */
  profileId?: number;
  purpose?: string;
  onChange?: (s: ConnState) => void;
  size?: "sm" | "md";
  className?: string;
};

export default function ConnectButton({ userId, name, state, context, profileId, purpose, onChange, size = "md", className = "" }: Props) {
  const [open, setOpen] = useState(false);
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);
  const [drafting, setDrafting] = useState(false);
  const [error, setError] = useState("");
  const [local, setLocal] = useState<ConnState | null>(null);
  const area = useRef<HTMLTextAreaElement>(null);
  const trigger = useRef<HTMLButtonElement>(null);
  const current = local ?? state ?? { state: "none" as const, request_id: null, retry_after: null };
  const first = (name || "there").split(" ")[0];
  const pad = size === "sm" ? "px-3 py-2" : "px-5 py-2.5";
  const base = `rounded-lg text-xs font-semibold ${pad} ${className}`;

  function starter() {
    return context ? `Hi ${first}, I found your profile on Crosslore. ${context.charAt(0).toUpperCase()}${context.slice(1)}. I'd like to connect.` : `Hi ${first}, I found your profile on Crosslore and would like to connect and exchange ideas.`;
  }
  function openComposer() {
    if (!getToken()) { window.location.href = "/login"; return; }
    setNote(starter()); setError(""); setOpen(true);
  }
  function close() { setOpen(false); trigger.current?.focus(); }
  useEffect(() => { if (open) area.current?.focus(); }, [open]);
  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => { if (e.key === "Escape") close(); };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  });

  function apply(next: ConnState) { setLocal(next); onChange?.(next); }

  async function send() {
    setBusy(true); setError("");
    try {
      const r = await api<{ id: number; status: string; auto_accepted: boolean }>("/connections/", { method: "POST", body: { receiver_id: userId, message: note.trim() } });
      apply({ state: r.status === "accepted" ? "connected" : "pending_out", request_id: r.id, retry_after: null });
      setOpen(false);
    } catch (e) { setError(e instanceof Error ? e.message : "Could not send the request."); }
    finally { setBusy(false); }
  }
  async function draftWithAI() {
    if (!profileId) return;
    setDrafting(true); setError("");
    try {
      const r = await api<{ message: string }>("/ai/introduction", { method: "POST", body: { recipient_profile_id: profileId, purpose: purpose || "an exchange of ideas or a collaboration" } });
      setNote(r.message.slice(0, 500));
    } catch (e) { setError(e instanceof Error ? e.message : "Could not draft a note."); }
    finally { setDrafting(false); }
  }
  async function withdraw() {
    if (!current.request_id) return;
    setBusy(true);
    try {
      await api(`/connections/${current.request_id}`, { method: "PATCH", body: { status: "withdrawn" } });
      apply({ state: "none", request_id: null, retry_after: null });
    } catch (e) { setError(e instanceof Error ? e.message : "Could not withdraw the request."); }
    finally { setBusy(false); }
  }
  async function accept() {
    if (!current.request_id) return;
    setBusy(true);
    try {
      await api(`/connections/${current.request_id}`, { method: "PATCH", body: { status: "accepted" } });
      apply({ state: "connected", request_id: current.request_id, retry_after: null });
    } catch (e) { setError(e instanceof Error ? e.message : "Could not accept the request."); }
    finally { setBusy(false); }
  }

  let control: React.ReactNode;
  switch (current.state) {
    case "connected":
      control = <a href={`/messages?person=${userId}`} className={`${base} inline-flex items-center gap-1.5 border border-line text-accent-ink hover:bg-surface-2`}><Icon name="check" size={14} /> Connected. Message</a>;
      break;
    case "pending_out":
      control = <span className="inline-flex items-center gap-2"><span className={`${base} border border-line text-soft`}>Request sent</span><button type="button" disabled={busy} onClick={withdraw} className="text-xs font-semibold text-muted underline underline-offset-2 hover:text-ink disabled:opacity-50">Withdraw</button></span>;
      break;
    case "pending_in":
      control = <button type="button" disabled={busy} onClick={accept} className={`${base} bg-accent-grad text-white hover:brightness-110 disabled:opacity-50`}>Accept their request</button>;
      break;
    case "cooldown":
      control = <span className={`${base} border border-line text-muted`} title={current.retry_after ? `You can ask again after ${new Date(current.retry_after).toLocaleDateString()}` : undefined}>Request not accepted</span>;
      break;
    case "blocked":
      control = <span className={`${base} border border-line text-muted`}>Unavailable</span>;
      break;
    default:
      control = <button ref={trigger} type="button" onClick={openComposer} className={`${base} bg-accent-grad text-white hover:brightness-110`}>Connect</button>;
  }

  return (
    <>
      {control}
      {error && !open && <span role="alert" className="ml-2 text-xs text-amber-200">{error}</span>}
      {open && (
        <div className="fixed inset-0 z-50 flex items-end justify-center bg-black/60 p-4 sm:items-center" onMouseDown={(e) => { if (e.target === e.currentTarget) close(); }}>
          <div role="dialog" aria-modal="true" aria-labelledby={`cn-${userId}`} className="w-full max-w-md rounded-2xl border border-line bg-surface p-5 shadow-2xl">
            <h2 id={`cn-${userId}`} className="text-lg font-semibold">Connect with {name}</h2>
            <p className="mt-1 text-sm text-muted">People are more likely to accept when they know why you're reaching out.</p>
            <label htmlFor={`note-${userId}`} className="mt-4 block text-xs font-semibold text-soft">Your note</label>
            <textarea id={`note-${userId}`} ref={area} value={note} maxLength={500} rows={5} onChange={(e) => setNote(e.target.value)} className="mt-1.5 w-full rounded-xl border border-line bg-surface-2 p-3 text-sm leading-6 outline-none" />
            <div className="mt-1 flex items-center justify-between text-xs text-muted">
              <span>{note.length}/500</span>
              {profileId && <button type="button" onClick={draftWithAI} disabled={drafting} className="inline-flex items-center gap-1.5 font-semibold text-accent-ink disabled:opacity-50"><Icon name="sparkles" size={14} />{drafting ? "Drafting…" : "Draft with AI"}</button>}
            </div>
            {profileId && <p className="mt-1 text-xs text-muted">AI drafts are a starting point. Edit before you send.</p>}
            {error && <p role="alert" className="mt-3 rounded-lg bg-amber-400/10 p-3 text-xs text-amber-200">{error}</p>}
            <div className="mt-5 flex justify-end gap-2">
              <button type="button" onClick={close} className="rounded-lg border border-line px-4 py-2.5 text-xs font-semibold text-soft">Cancel</button>
              <button type="button" onClick={send} disabled={busy} className="rounded-lg bg-accent-grad px-5 py-2.5 text-xs font-semibold text-white disabled:opacity-50">{busy ? "Sending…" : "Send request"}</button>
            </div>
          </div>
        </div>
      )}
    </>
  );
}
