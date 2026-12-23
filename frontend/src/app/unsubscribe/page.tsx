"use client";
import { useEffect, useState } from "react";
import Logo from "@/components/Logo";
import { API } from "@/lib/api";

export default function UnsubscribePage() {
  const [state, setState] = useState<"ready" | "working" | "done" | "fail">("ready");
  const [msg, setMsg] = useState("");
  const [q, setQ] = useState("");
  useEffect(() => {
    const p = new URLSearchParams(window.location.search);
    const u = p.get("u"), t = p.get("t");
    if (!u || !t) { setState("fail"); setMsg("This link is missing details. Use the link in your email again, or turn the digest off in Engage."); return; }
    setQ(`u=${encodeURIComponent(u)}&t=${encodeURIComponent(t)}`);
  }, []);
  async function go() {
    setState("working");
    try {
      const r = await fetch(`${API}/api/v1/engage/digest/unsubscribe?${q}`, { method: "POST" });
      if (!r.ok) throw new Error((await r.json().catch(() => ({}))).detail || "Could not unsubscribe.");
      setState("done");
    } catch (e) { setState("fail"); setMsg(e instanceof Error ? e.message : "Could not unsubscribe."); }
  }
  return (
    <main className="min-h-screen px-5 py-12 text-ink"><div className="mx-auto max-w-md"><Logo />
      <section className="mt-8 rounded-2xl border border-line bg-surface p-7">
        <h1 className="text-2xl font-bold">{state === "done" ? "You're unsubscribed" : state === "fail" ? "That didn't work" : "Stop the weekly digest?"}</h1>
        <p className="mt-3 text-sm text-soft">
          {state === "done" ? "We won't send you the Crosslore digest email any more. You can turn it back on any time in Engage, under Email digest."
            : state === "fail" ? msg
            : "You'll stop getting the Crosslore digest email. Account and security emails, like password resets, will still reach you."}
        </p>
        {(state === "ready" || state === "working") && q && <button type="button" onClick={go} disabled={state === "working"} className="mt-5 rounded-lg bg-accent-grad px-5 py-2.5 text-xs font-semibold text-white disabled:opacity-60">{state === "working" ? "Unsubscribing…" : "Unsubscribe"}</button>}
        {(state === "done" || state === "fail") && <a href={state === "done" ? "/" : "/engage"} className="mt-5 inline-block rounded-lg bg-accent-grad px-5 py-2.5 text-xs font-semibold text-white">{state === "done" ? "Back to Crosslore" : "Open Engage"}</a>}
      </section></div></main>
  );
}
