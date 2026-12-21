"use client";
import { useEffect, useState } from "react";
import AppHeader from "@/components/AppHeader";
import { api, getToken } from "@/lib/api";

export default function InvitePage() {
  const [d, setD] = useState<{ link: string; referred: number } | null>(null), [copied, setCopied] = useState(false), [canShare, setCanShare] = useState(false);
  useEffect(() => {
    if (!getToken()) { window.location.href = "/login?next=/invite"; return; }
    api<{ link: string; referred: number }>("/invites/me").then(setD).catch(() => {});
    setCanShare(typeof navigator !== "undefined" && !!navigator.share);
  }, []);
  const text = d ? `I'm using Crosslore to meet people across fields, find mentors and get work done. Join me: ${d.link}` : "";
  async function copy() { if (!d) return; try { await navigator.clipboard.writeText(d.link); setCopied(true); setTimeout(() => setCopied(false), 2000); } catch {} }
  const btn = "rounded-lg border border-line bg-surface px-4 py-2.5 text-xs font-semibold hover:bg-surface-2";
  return (
    <main className="cl-page min-h-screen bg-transparent text-ink"><AppHeader />
      <div className="mx-auto max-w-2xl px-4 py-10">
        <h1 className="text-3xl font-semibold tracking-tight">Invite people to Crosslore</h1>
        <p className="mt-2 text-soft">A network is only as useful as the people in it. Invite a colleague, classmate, client or mentor.</p>
        <section className="mt-7 rounded-2xl border border-line bg-surface p-5 shadow-sm" aria-labelledby="link-h">
          <h2 id="link-h" className="text-sm font-semibold">Your personal invite link</h2>
          <div className="mt-3 flex gap-2"><input readOnly value={d?.link ?? "Loading…"} onFocus={(e) => e.currentTarget.select()} aria-label="Your invite link" className="min-w-0 flex-1 rounded-lg border border-line bg-surface-2 px-3 py-2.5 text-sm" /><button type="button" onClick={copy} className="rounded-lg bg-accent-grad px-5 text-xs font-semibold text-white">{copied ? "Copied" : "Copy"}</button></div>
          <div className="mt-4 flex flex-wrap gap-2">
            <a className={btn} href={`https://wa.me/?text=${encodeURIComponent(text)}`} target="_blank" rel="noopener noreferrer">WhatsApp</a>
            <a className={btn} href={`mailto:?subject=${encodeURIComponent("Join me on Crosslore")}&body=${encodeURIComponent(text)}`}>Email</a>
            <a className={btn} href={`https://www.linkedin.com/sharing/share-offsite/?url=${encodeURIComponent(d?.link ?? "")}`} target="_blank" rel="noopener noreferrer">LinkedIn</a>
            {canShare && <button type="button" className={btn} onClick={() => navigator.share({ title: "Crosslore", text, url: d?.link }).catch(() => {})}>More…</button>}
          </div>
        </section>
        <section className="mt-5 rounded-2xl border border-line bg-surface p-5 shadow-sm"><p className="text-4xl font-semibold tabular-nums">{d?.referred ?? "–"}</p><p className="mt-1 text-sm text-soft">{d?.referred === 1 ? "person has" : "people have"} joined with your link. You get a notification and reputation points each time.</p></section>
      </div>
    </main>
  );
}
