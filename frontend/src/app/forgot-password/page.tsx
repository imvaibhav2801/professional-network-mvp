"use client";
import { useState } from "react";
import Logo from "@/components/Logo";
import { api } from "@/lib/api";

export default function ForgotPage() {
  const [email, setEmail] = useState("");
  const [sent, setSent] = useState(false);
  const [err, setErr] = useState("");
  async function submit(e: React.FormEvent) {
    e.preventDefault(); setErr("");
    try { await api("/auth/password/forgot", { method: "POST", body: { email }, auth: false }); setSent(true); } catch (x) { setErr(x instanceof Error ? x.message : "Could not send."); }
  }
  return (
    <main className="min-h-screen px-5 py-12 text-ink"><div className="mx-auto max-w-md"><Logo />
      <section className="mt-8 rounded-2xl border border-line bg-surface p-7">
        <h1 className="text-2xl font-bold">Reset your password</h1>
        {sent ? <p className="mt-3 text-sm text-soft">If an account exists for {email}, we have sent a reset link. It expires in 1 hour.</p> : <form onSubmit={submit} className="mt-4 space-y-3">
          <label className="block text-sm font-medium">Email address<input required type="email" value={email} onChange={(e) => setEmail(e.target.value)} className="mt-1.5 w-full rounded-lg border border-line px-3 py-2.5" /></label>
          <button className="w-full rounded-lg bg-accent-grad py-3 text-sm font-semibold text-white">Send reset link</button>
          {err && <p role="alert" className="text-sm text-muted">{err}</p>}
        </form>}
        <a href="/login?mode=login" className="mt-4 block text-xs font-semibold text-accent-ink underline">Back to sign in</a>
      </section></div></main>
  );
}
