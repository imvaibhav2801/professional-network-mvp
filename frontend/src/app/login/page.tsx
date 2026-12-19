"use client";

import Logo from "@/components/Logo";
import { FormEvent, useEffect, useState } from "react";
import { useRouter } from "next/navigation";

const API = (process.env.NEXT_PUBLIC_API_URL || "https://professional-network-mvp.onrender.com").replace(/\/$/, "");

export default function LoginPage() {
  const router = useRouter();
  const [mode, setMode] = useState<"register" | "login">("register");
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);
  const [memberType, setMemberType] = useState<"professional" | "learner" | "both">("professional");
  const [ref, setRef] = useState("");
  useEffect(() => {
    const q = new URLSearchParams(window.location.search);
    if (q.get("mode") === "login") setMode("login");
    const r = q.get("ref");
    if (r) { setRef(r); try { localStorage.setItem("crosslore_ref", r); } catch { /* ignore */ } }
    else { try { setRef(localStorage.getItem("crosslore_ref") || ""); } catch { /* ignore */ } }
  }, []);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setMessage("");
    try {
      const response = await fetch(`${API}/api/v1/auth/${mode}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(mode === "register" ? { display_name: name, email, password, member_type: memberType, ...(ref ? { ref } : {}) } : { email, password }),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Something went wrong. Please try again.");
      localStorage.setItem("crosslore_token", data.access_token);
      try { localStorage.removeItem("crosslore_ref"); } catch { /* ignore */ }
      const meResponse = await fetch(`${API}/api/v1/auth/me`, {
        headers: { Authorization: `Bearer ${data.access_token}` },
      });
      if (!meResponse.ok) throw new Error("Your account was created, but we couldn't load your profile.");
      const profileResponse = await fetch(`${API}/api/v1/profiles/me`, {
        headers: { Authorization: `Bearer ${data.access_token}` },
      });
      const profile = profileResponse.ok ? await profileResponse.json() : null;
      if (!profile || !profile.industry || !profile.role) {
        router.push(mode === "register" ? "/onboarding" : "/onboarding");
      } else {
        router.push("/");
      }
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Unable to connect to Crosslore.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="min-h-screen bg-transparent px-5 py-12 text-ink">
      <div className="mx-auto max-w-md">
        <Logo/>
        <section className="mt-8 rounded-2xl border border-line bg-surface p-7 shadow-sm">
          
          <h1 className="mt-3 text-2xl font-bold">{mode === "register" ? "Create your account" : "Welcome back"}</h1>
          <p className="mt-2 text-sm text-muted">Meet people beyond your industry and build meaningful professional relationships.</p>
          <div className="mt-6 grid grid-cols-2 rounded-lg bg-chip p-1 text-sm">
            <button type="button" onClick={() => { setMode("register"); setMessage(""); }} className={`rounded-md py-2 ${mode === "register" ? "bg-surface font-semibold shadow-sm" : "text-muted"}`}>Create account</button>
            <button type="button" onClick={() => { setMode("login"); setMessage(""); }} className={`rounded-md py-2 ${mode === "login" ? "bg-surface font-semibold shadow-sm" : "text-muted"}`}>Sign in</button>
          </div>
          <form onSubmit={submit} className="mt-5 space-y-4">
            {mode === "register" && <label className="block text-sm font-medium">Full name<input required minLength={2} maxLength={80} value={name} onChange={e => setName(e.target.value)} className="mt-1.5 w-full rounded-lg border border-line px-3 py-2.5 outline-none focus:border-blue-400" placeholder="Your name" /></label>}
            {mode === "register" && <fieldset className="text-sm"><legend className="font-medium">I am joining as</legend><div className="mt-1.5 grid grid-cols-3 gap-2">{([["professional", "Professional"], ["learner", "Learner"], ["both", "Both"]] as const).map(([v, l]) => <label key={v} className={`cursor-pointer rounded-lg border px-3 py-2 text-center text-xs font-semibold ${memberType === v ? "border-ink bg-surface-2" : "border-line"}`}><input type="radio" name="member_type" value={v} checked={memberType === v} onChange={() => setMemberType(v)} className="sr-only" />{l}</label>)}</div></fieldset>}
            <label className="block text-sm font-medium">Email address<input required type="email" value={email} onChange={e => setEmail(e.target.value)} className="mt-1.5 w-full rounded-lg border border-line px-3 py-2.5 outline-none focus:border-blue-400" placeholder="you@example.com" /></label>
            <label className="block text-sm font-medium">Password<input required minLength={8} type="password" value={password} onChange={e => setPassword(e.target.value)} className="mt-1.5 w-full rounded-lg border border-line px-3 py-2.5 outline-none focus:border-blue-400" placeholder="At least 8 characters" /></label>
            <button disabled={busy} className="w-full rounded-lg bg-accent-grad px-4 py-3 text-sm font-semibold text-white disabled:opacity-60">{busy ? "Please wait…" : mode === "register" ? "Create account" : "Sign in"}</button>
          </form>
          {mode === "login" && <a href="/forgot-password" className="mt-3 block text-center text-xs font-semibold text-accent-ink underline">Forgot your password?</a>}
          {ref && mode === "register" && <p className="mt-3 text-center text-xs text-muted">You were invited by a Crosslore member.</p>}
          {message && <p role="status" className="mt-4 rounded-lg bg-chip p-3 text-sm text-accent-ink">{message}</p>}
          <p className="mt-5 text-xs leading-5 text-muted">By continuing, you agree to the <a href="/guidelines" className="underline">community guidelines</a> and the <a href="/privacy" className="underline">privacy notice</a>.</p>
        </section>
      </div>
    </main>
  );
}
