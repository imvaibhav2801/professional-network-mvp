"use client";
import { useEffect, useState } from "react";

type InstallEvent = Event & { prompt: () => Promise<void>; userChoice: Promise<{ outcome: string }> };
const KEY = "cl_install_dismissed";

/** Registers the service worker and offers "Add to home screen" once, never nagging after it is dismissed. */
export default function PwaBoot() {
  const [evt, setEvt] = useState<InstallEvent | null>(null), [ios, setIos] = useState(false);
  useEffect(() => {
    if ("serviceWorker" in navigator && process.env.NODE_ENV === "production") navigator.serviceWorker.register("/sw.js").catch(() => {});
    const standalone = window.matchMedia("(display-mode: standalone)").matches || (navigator as unknown as { standalone?: boolean }).standalone;
    let dismissed = false;
    try { dismissed = Date.now() - Number(localStorage.getItem(KEY) || 0) < 30 * 864e5; } catch {}
    if (standalone || dismissed || !localStorage.getItem("crosslore_token")) return;
    const onPrompt = (e: Event) => { e.preventDefault(); setEvt(e as InstallEvent); };
    window.addEventListener("beforeinstallprompt", onPrompt);
    const ua = navigator.userAgent;
    if (/iPhone|iPad|iPod/.test(ua) && /Safari/.test(ua) && !/CriOS|FxiOS/.test(ua)) setIos(true);
    const done = () => setEvt(null);
    window.addEventListener("appinstalled", done);
    return () => { window.removeEventListener("beforeinstallprompt", onPrompt); window.removeEventListener("appinstalled", done); };
  }, []);
  if (!evt && !ios) return null;
  const dismiss = () => { try { localStorage.setItem(KEY, String(Date.now())); } catch {} setEvt(null); setIos(false); };
  return (
    <div role="dialog" aria-label="Install Crosslore" className="fixed inset-x-3 bottom-20 z-50 mx-auto flex max-w-md items-center gap-3 rounded-2xl border border-line bg-white p-3 shadow-lg lg:bottom-6">
      <img src="/icons/icon-192.png" alt="" width={44} height={44} className="rounded-xl" />
      <div className="min-w-0 flex-1 text-sm"><p className="font-semibold">Install Crosslore</p><p className="text-xs text-soft">{evt ? "Open it from your home screen and get notifications." : "Tap Share, then “Add to Home Screen”."}</p></div>
      {evt && <button type="button" onClick={async () => { await evt.prompt(); await evt.userChoice.catch(() => null); dismiss(); }} className="rounded-lg bg-black px-3.5 py-2 text-xs font-semibold text-white">Install</button>}
      <button type="button" onClick={dismiss} aria-label="Dismiss" className="px-1 text-lg leading-none text-muted">×</button>
    </div>
  );
}
