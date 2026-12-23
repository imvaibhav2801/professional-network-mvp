"use client";
import { useEffect, useState } from "react";

const KEY = "crosslore_ads_consent";
const ADS_SRC = "https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-3710136080354767";

function read(): "granted" | "denied" | null {
  try { const v = localStorage.getItem(KEY); return v === "granted" || v === "denied" ? v : null; } catch { return null; }
}

function loadAds() {
  if (document.querySelector("script[data-ads]")) return;
  const s = document.createElement("script");
  s.async = true; s.src = ADS_SRC; s.crossOrigin = "anonymous"; s.dataset.ads = "1";
  document.head.appendChild(s);
}

/** Advertising and its cookies load only after the visitor agrees. The choice can be changed from the footer. */
export default function ConsentBanner() {
  const [open, setOpen] = useState(false);
  useEffect(() => {
    const v = read();
    if (v === "granted") loadAds(); else if (v === null) setOpen(true);
    const reopen = () => setOpen(true);
    window.addEventListener("crosslore:cookie-settings", reopen);
    return () => window.removeEventListener("crosslore:cookie-settings", reopen);
  }, []);
  if (!open) return null;
  const choose = (v: "granted" | "denied") => {
    try { localStorage.setItem(KEY, v); } catch {}
    if (v === "granted") loadAds(); else if (document.querySelector("script[data-ads]")) location.reload();
    setOpen(false);
  };
  return (
    <div role="dialog" aria-label="Cookie choices" data-testid="consent-banner" className="fixed inset-x-3 bottom-20 z-50 mx-auto max-w-xl rounded-2xl border border-line bg-surface p-4 shadow-lg lg:bottom-6">
      <p className="text-sm font-semibold">Ads and cookies</p>
      <p className="mt-1 text-xs leading-5 text-soft">Crosslore is free to use because of ads. With your OK, Google AdSense may use cookies to show and measure ads. Without it, you see no ads from us and nothing is loaded. Read our <a href="/privacy" className="underline">privacy policy</a>.</p>
      <div className="mt-3 flex flex-wrap gap-2">
        <button type="button" onClick={() => choose("granted")} className="rounded-lg bg-accent-grad px-4 py-2 text-xs font-semibold">Allow ads</button>
        <button type="button" onClick={() => choose("denied")} className="rounded-lg border border-line bg-surface-2 px-4 py-2 text-xs font-semibold">No thanks</button>
      </div>
    </div>
  );
}
