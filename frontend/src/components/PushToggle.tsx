"use client";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";

const b64ToBytes = (s: string) => { const p = "=".repeat((4 - (s.length % 4)) % 4), raw = atob((s + p).replace(/-/g, "+").replace(/_/g, "/")); return Uint8Array.from(raw, (c) => c.charCodeAt(0)); };

/** Turns push notifications on or off for this device. */
export default function PushToggle() {
  const [state, setState] = useState<"loading" | "unsupported" | "ios-install" | "off-server" | "denied" | "off" | "on">("loading"), [msg, setMsg] = useState(""), [busy, setBusy] = useState(false);
  useEffect(() => { (async () => {
    const ua = navigator.userAgent, ios = /iPhone|iPad|iPod/.test(ua), standalone = window.matchMedia("(display-mode: standalone)").matches || (navigator as unknown as { standalone?: boolean }).standalone;
    if (!("serviceWorker" in navigator) || !("PushManager" in window) || !("Notification" in window)) { setState(ios && !standalone ? "ios-install" : "unsupported"); return; }
    const k = await api<{ enabled: boolean }>("/push/key", { auth: false }).catch(() => ({ enabled: false }));
    if (!k.enabled) { setState("off-server"); return; }
    if (Notification.permission === "denied") { setState("denied"); return; }
    const reg = await navigator.serviceWorker.getRegistration();
    const sub = reg && (await reg.pushManager.getSubscription());
    setState(sub && Notification.permission === "granted" ? "on" : "off");
  })(); }, []);

  async function turnOn() {
    setBusy(true); setMsg("");
    try {
      const perm = await Notification.requestPermission();
      if (perm !== "granted") { setState(perm === "denied" ? "denied" : "off"); return; }
      const { public_key } = await api<{ public_key: string }>("/push/key", { auth: false });
      const reg = (await navigator.serviceWorker.getRegistration()) || (await navigator.serviceWorker.register("/sw.js"));
      await navigator.serviceWorker.ready;
      const sub = (await reg.pushManager.getSubscription()) || (await reg.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: b64ToBytes(public_key) as BufferSource }));
      const j = sub.toJSON() as { endpoint: string; keys: { p256dh: string; auth: string } };
      await api("/push/subscribe", { method: "POST", body: { endpoint: j.endpoint, keys: j.keys } });
      setState("on"); setMsg("Notifications are on for this device.");
    } catch (e) { setMsg(e instanceof Error ? e.message : "Could not turn notifications on."); } finally { setBusy(false); }
  }
  async function turnOff() {
    setBusy(true); setMsg("");
    try {
      const reg = await navigator.serviceWorker.getRegistration(); const sub = reg && (await reg.pushManager.getSubscription());
      if (sub) { await api("/push/unsubscribe", { method: "POST", body: { endpoint: sub.endpoint } }).catch(() => {}); await sub.unsubscribe(); }
      setState("off"); setMsg("Notifications are off for this device.");
    } finally { setBusy(false); }
  }
  async function test() { setBusy(true); setMsg(""); try { await api("/push/test", { method: "POST" }); setMsg("Test sent. It should arrive in a few seconds."); } catch (e) { setMsg(e instanceof Error ? e.message : "Could not send a test."); } finally { setBusy(false); } }

  const info: Record<string, string> = {
    loading: "Checking this device…", unsupported: "This browser doesn't support push notifications. Try Chrome, Edge, Firefox or Safari 16.4 or newer.",
    "ios-install": "On iPhone and iPad, add Crosslore to your Home Screen first (Share, then Add to Home Screen), then open the app and come back here.",
    "off-server": "Push notifications aren't switched on for Crosslore yet. Check back soon.", denied: "Notifications are blocked for this site. Allow them in your browser's site settings, then reload.",
  };
  return (
    <div className="space-y-3 text-sm">
      <p className="text-soft">Get a notification on this device for new messages, connection requests, replies and alerts for your saved searches.</p>
      {info[state] && <p className="rounded-lg bg-surface-2 p-3 text-xs text-soft">{info[state]}</p>}
      {state === "off" && <button type="button" disabled={busy} onClick={turnOn} className="rounded-lg bg-black px-4 py-2.5 text-xs font-semibold text-white disabled:opacity-50">Turn on notifications</button>}
      {state === "on" && <div className="flex flex-wrap gap-2"><button type="button" disabled={busy} onClick={test} className="rounded-lg border border-line px-4 py-2.5 text-xs font-semibold">Send a test</button><button type="button" disabled={busy} onClick={turnOff} className="rounded-lg border border-line px-4 py-2.5 text-xs font-semibold">Turn off</button></div>}
      {msg && <p role="status" className="text-xs font-medium">{msg}</p>}
    </div>
  );
}
