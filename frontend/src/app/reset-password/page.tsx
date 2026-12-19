"use client";
import { useState } from "react";
import Logo from "@/components/Logo";
import { api } from "@/lib/api";

export default function ResetPage() {
  const [password, setPassword] = useState("");
  const [done, setDone] = useState(false);
  const [err, setErr] = useState("");
  async function submit(e: React.FormEvent) {
    e.preventDefault(); setErr("");
    const token = new URLSearchParams(window.location.search).get("token") || "";
    try { await api("/auth/password/reset", { method: "POST", body: { token, password }, auth: false }); setDone(true); } catch (x) { setErr(x instanceof Error ? x.message : "Could not reset."); }
  }
  return (
    <main className="min-h-screen px-5 py-12 text-ink"><div className="mx-auto max-w-md"><Logo />
      <section className="mt-8 rounded-2xl border border-line bg-surface p-7">
        <h1 className="text-2xl font-bold">Choose a new password</h1>
        {done ? <><p className="mt-3 text-sm text-soft">Your password is updated. Sign in with the new one.</p><a href="/login?mode=login" className="mt-4 inline-block rounded-lg bg-accent-grad px-5 py-2.5 text-xs font-semibold text-white">Sign in</a></> : <form onSubmit={submit} className="mt-4 space-y-3">
          <label className="block text-sm font-medium">New password<input required minLength={8} type="password" autoComplete="new-password" value={password} onChange={(e) => setPassword(e.target.value)} className="mt-1.5 w-full rounded-lg border border-line px-3 py-2.5" placeholder="At least 8 characters" /></label>
          <button className="w-full rounded-lg bg-accent-grad py-3 text-sm font-semibold text-white">Update password</button>
          {err && <p role="alert" className="text-sm text-muted">{err}</p>}
        </form>}
      </section></div></main>
  );
}
