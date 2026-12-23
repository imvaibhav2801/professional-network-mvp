"use client";
import { useCallback, useEffect, useRef, useState } from "react";
import AppHeader from "@/components/AppHeader";
import Avatar from "@/components/Avatar";
import { API, api, getToken } from "@/lib/api";
import { useT } from "@/lib/i18n";

type Convo = { user_id: number; profile_id: number | null; display_name: string; headline?: string; last_message?: string; last_at?: string; unread: number };
type Message = { id: number; sender_id: number; body: string; created_at: string };

export default function MessagesPage() {
  const { t } = useT();
  const [convos, setConvos] = useState<Convo[]>([]);
  const [target, setTarget] = useState<number | null>(null);
  const [extra, setExtra] = useState<Convo | null>(null);
  const [items, setItems] = useState<Message[]>([]);
  const [draft, setDraft] = useState("");
  const [error, setError] = useState("");
  const [me, setMe] = useState<number | null>(null);
  const [sending, setSending] = useState(false);
  const [loaded, setLoaded] = useState(false);
  const [recording, setRecording] = useState(false);
  const [recordingTime, setRecordingTime] = useState(0);
  const [showEmoji, setShowEmoji] = useState(false);
  const recorder = useRef<MediaRecorder | null>(null);
  const chunks = useRef<Blob[]>([]);
  const timer = useRef<number | null>(null);
  const end = useRef<HTMLDivElement>(null);

  const loadConvos = useCallback(async () => {
    try { setConvos(await api<Convo[]>("/inbox/conversations")); } catch (e) { setError(e instanceof Error ? e.message : "Could not load conversations."); }
    setLoaded(true);
  }, []);

  useEffect(() => {
    if (!getToken()) { setError(t("Sign in to read your messages.")); setLoaded(true); return; }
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
    let stopped = false;
    let socket: WebSocket | null = null;
    let retryTimer: number | null = null;
    let retryDelay = 1000;
    const connect = () => {
      if (stopped) return;
      const token = getToken();
      if (!token) return;
      const wsBase = API.replace(/^http/, "ws");
      socket = new WebSocket(`${wsBase}/api/v1/messages/ws?token=${encodeURIComponent(token)}`);
      socket.onopen = () => { retryDelay = 1000; };
      socket.onmessage = (event) => {
        try {
          const incoming = JSON.parse(event.data) as Message & { type?: string };
          if (incoming.type !== "message" || incoming.sender_id !== target) return;
          setItems((current) => current.some((m) => m.id === incoming.id) ? current : [...current, incoming]);
          setError("");
          loadConvos();
        } catch { /* ignore malformed socket frames */ }
      };
      socket.onclose = () => {
        if (stopped) return;
        retryTimer = window.setTimeout(connect, retryDelay);
        retryDelay = Math.min(15000, retryDelay * 2);
      };
      socket.onerror = () => socket?.close();
    };
    connect();
    return () => {
      stopped = true;
      if (retryTimer !== null) window.clearTimeout(retryTimer);
      socket?.close();
    };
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

  async function sendVoice(blob: Blob) {
    if (!target || sending) return;
    if (blob.size > 1_200_000) { setError(t("Voice notes must be under 1.2 MB. Please record a shorter note.")); return; }
    const mime = blob.type.toLowerCase().startsWith("audio/ogg") ? "audio/ogg" : blob.type.toLowerCase().startsWith("audio/mp4") ? "audio/mp4" : "audio/webm";
    const reader = new FileReader();
    reader.onload = async () => {
      const encoded = String(reader.result || "").split(",")[1];
      if (!encoded) { setError(t("Could not read this voice note.")); return; }
      setSending(true);
      try {
        const body = `crosslore-audio:${mime};base64,${encoded}`;
        const d = await api<Message>(`/messages/${target}`, { method: "POST", body: { body } });
        setItems((v) => [...v, { id: d.id, sender_id: me ?? -1, body: d.body, created_at: d.created_at }]);
        setError(""); loadConvos();
      } catch (err) { setError(err instanceof Error ? err.message : "Could not send voice note."); }
      finally { setSending(false); }
    };
    reader.readAsDataURL(blob);
  }

  function startRecording() {
    if (!navigator.mediaDevices?.getUserMedia || typeof MediaRecorder === "undefined") { setError(t("Voice recording is not supported in this browser.")); return; }
    navigator.mediaDevices.getUserMedia({ audio: true }).then((stream) => {
      const preferred = ["audio/webm;codecs=opus", "audio/ogg;codecs=opus", "audio/mp4"].find((t) => MediaRecorder.isTypeSupported(t));
      const rec = new MediaRecorder(stream, preferred ? { mimeType: preferred } : undefined);
      chunks.current = []; recorder.current = rec;
      rec.ondataavailable = (event) => { if (event.data.size) chunks.current.push(event.data); };
      rec.onstop = () => { stream.getTracks().forEach((track) => track.stop()); if (timer.current) window.clearInterval(timer.current); setRecording(false); setRecordingTime(0); const blob = new Blob(chunks.current, { type: rec.mimeType || "audio/webm" }); if (blob.size) void sendVoice(blob); };
      rec.start(); setRecording(true); setRecordingTime(0);
      timer.current = window.setInterval(() => setRecordingTime((v) => v + 1), 1000);
    }).catch(() => setError(t("Allow microphone access to record a voice note.")));
  }

  function stopRecording() { if (recorder.current && recorder.current.state !== "inactive") recorder.current.stop(); }

  const current = convos.find((c) => c.user_id === target) || (extra && extra.user_id === target ? extra : null);
  const list = extra && !convos.some((c) => c.user_id === extra.user_id) ? [extra, ...convos] : convos;

  return (
    <div className="min-h-screen text-ink">
      <AppHeader active="/messages" />
      <main className="mx-auto max-w-5xl px-4 py-6">
        <h1 className="text-2xl font-semibold tracking-tight">{t("Messages")}</h1>
        {error && <p role="alert" className="mt-3 rounded-lg border border-line bg-surface-2 p-3 text-sm">{error}</p>}
        <div className="mt-4 grid h-[calc(100vh-230px)] min-h-[480px] overflow-hidden rounded-2xl border border-line bg-surface md:grid-cols-[300px_1fr]">
          <aside className={`overflow-y-auto border-line md:border-r ${target ? "hidden md:block" : ""}`}>
            {list.map((c) => (
              <button key={c.user_id} onClick={() => setTarget(c.user_id)} className={`flex w-full items-center gap-3 px-4 py-3 text-left ${target === c.user_id ? "bg-surface-2" : "hover:bg-surface-2"}`}>
                <Avatar id={c.profile_id} name={c.display_name} size={44} />
                <span className="min-w-0 flex-1"><b className="block truncate text-sm">{c.display_name}</b><span className="block truncate text-xs text-muted">{c.last_message || t("Start a conversation")}</span></span>
                {c.unread > 0 && <span className="rounded-full bg-accent px-2 py-0.5 text-[10px] font-bold text-ink">{c.unread}</span>}
              </button>))}
            {loaded && !list.length && <p className="p-6 text-sm text-muted">{t("No conversations yet. Message someone from")} <a href="/network" className="font-semibold text-accent-ink underline">{t("your network")}</a>.</p>}
          </aside>
          <section className={`flex min-h-0 flex-col ${target ? "" : "hidden md:flex"}`}>
            {target ? <>
              <div className="flex items-center gap-3 border-b border-line p-3">
                <button onClick={() => setTarget(null)} className="rounded-lg px-2 py-1 text-sm md:hidden" aria-label={t("Back to conversations")}>←</button>
                <Avatar id={current?.profile_id} name={current?.display_name || t("Member")} size={36} />
                <div className="min-w-0">{current?.profile_id ? <a href={`/profile/${current.profile_id}`} className="block truncate text-sm font-semibold hover:underline">{current.display_name}</a> : <b className="text-sm">{current?.display_name || t("Crosslore member")}</b>}<span className="block truncate text-xs text-muted">{current?.headline}</span></div>
              </div>
              <div className="flex-1 space-y-2 overflow-y-auto p-4" aria-live="polite">
                {items.map((m) => <div key={m.id} className={`max-w-[80%] whitespace-pre-wrap rounded-2xl px-3.5 py-2 text-sm ${m.sender_id === me ? "ml-auto bg-ink text-base" : "bg-surface-2 text-soft"}`}>{m.body.startsWith("crosslore-audio:") ? (() => { const payload = m.body.slice("crosslore-audio:".length); const splitAt = payload.indexOf(";base64,"); const mime = splitAt > 0 ? payload.slice(0, splitAt) : ""; const encoded = splitAt > 0 ? payload.slice(splitAt + 8) : ""; return mime.startsWith("audio/") && encoded ? <audio controls preload="metadata" className="max-w-full" src={`data:${mime};base64,${encoded}`} aria-label={t("Voice note")} /> : <span>{t("Voice note unavailable")}</span>; })() : m.body}<div className="mt-1 text-[10px] opacity-60">{new Date(m.created_at).toLocaleString([], { month: "short", day: "numeric", hour: "2-digit", minute: "2-digit" })}</div></div>)}
                {!items.length && <p className="text-sm text-muted">{t("Say hello. A short note about why you are reaching out gets the best replies.")}</p>}
                <div ref={end} />
              </div>
              <form onSubmit={send} className="border-t border-line p-3">
                {recording && <div className="mb-2 flex items-center justify-between rounded-xl bg-red-50 px-3 py-2 text-sm text-red-700"><span>● {t("Recording voice note")} · {Math.floor(recordingTime / 60)}:{String(recordingTime % 60).padStart(2, "0")}</span><button type="button" onClick={stopRecording} className="font-semibold">{t("Stop & send")}</button></div>}
                {showEmoji && <div className="mb-2 flex flex-wrap gap-1 rounded-xl bg-surface-2 p-2">{["😀","😂","👏","🙌","🔥","❤️","👍","🙏","🎉","💡","🤝","🚀"].map((emoji) => <button key={emoji} type="button" onClick={() => { setDraft((v) => v + emoji); setShowEmoji(false); }} className="rounded-lg p-2 text-xl hover:bg-surface">{emoji}</button>)}</div>}
                <div className="flex items-center gap-2">
                  <button type="button" onClick={() => setShowEmoji((v) => !v)} aria-label={t("Add emoji")} title={t("Add emoji")} className="rounded-xl bg-surface-2 px-3 py-2.5 text-lg">☺</button>
                  <input value={draft} onChange={(e) => setDraft(e.target.value)} maxLength={4000} aria-label={t("Message")} placeholder={t("Write a message")} className="min-w-0 flex-1 rounded-xl bg-surface-2 px-4 py-2.5 text-sm outline-none" />
                  <button type="button" disabled={sending || recording} onClick={startRecording} aria-label={t("Record voice note")} title={t("Record voice note")} className="rounded-xl bg-surface-2 px-3 py-2.5 text-lg disabled:opacity-40">🎙</button>
                  <button disabled={sending || !draft.trim() || recording} className="rounded-xl bg-accent-grad px-5 py-2.5 text-sm font-semibold text-white disabled:opacity-40">{t("Send")}</button>
                </div>
              </form></> : <div className="m-auto p-8 text-center text-sm text-muted">{t("Select a conversation to read it.")}</div>}
          </section>
        </div>
      </main>
    </div>
  );
}
