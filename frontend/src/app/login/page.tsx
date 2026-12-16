"use client";

import { FormEvent, useState } from "react";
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

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setMessage("");
    try {
      const response = await fetch(`${API}/api/v1/auth/${mode}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(mode === "register" ? { display_name: name, email, password } : { email, password }),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Something went wrong. Please try again.");
      localStorage.setItem("crosslore_token", data.access_token);
      const meResponse = await fetch(`${API}/api/v1/auth/me`, {
        headers: { Authorization: `Bearer ${data.access_token}` },
      });
      if (!meResponse.ok) throw new Error("Your account was created, but we couldn't load your profile.");
      const profileResponse = await fetch(`${API}/api/v1/profiles/me`, {
        headers: { Authorization: `Bearer ${data.access_token}` },
      });
      const profile = profileResponse.ok ? await profileResponse.json() : null;
      if (!profile || !profile.industry || !profile.role) {
        router.push("/onboarding");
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
    <main className="min-h-screen bg-[#f6f7f9] px-5 py-12 text-slate-800">
      <div className="mx-auto max-w-md">
        <a href="/" className="text-2xl font-extrabold tracking-tight text-[#1b3152]">crosslore<span className="text-blue-500">.</span></a>
        <section className="mt-8 rounded-2xl border border-slate-200 bg-white p-7 shadow-sm">
          <p className="text-xs font-bold tracking-[.18em] text-blue-700">YOUR NEXT CONNECTION STARTS HERE</p>
          <h1 className="mt-3 text-2xl font-bold">{mode === "register" ? "Create your account" : "Welcome back"}</h1>
          <p className="mt-2 text-sm text-slate-500">Meet people beyond your industry and build meaningful professional relationships.</p>
          <div className="mt-6 grid grid-cols-2 rounded-lg bg-slate-100 p-1 text-sm">
            <button type="button" onClick={() => { setMode("register"); setMessage(""); }} className={`rounded-md py-2 ${mode === "register" ? "bg-white font-semibold shadow-sm" : "text-slate-500"}`}>Create account</button>
            <button type="button" onClick={() => { setMode("login"); setMessage(""); }} className={`rounded-md py-2 ${mode === "login" ? "bg-white font-semibold shadow-sm" : "text-slate-500"}`}>Sign in</button>
          </div>
          <form onSubmit={submit} className="mt-5 space-y-4">
            {mode === "register" && <label className="block text-sm font-medium">Full name<input required minLength={2} maxLength={80} value={name} onChange={e => setName(e.target.value)} className="mt-1.5 w-full rounded-lg border border-slate-200 px-3 py-2.5 outline-none focus:border-blue-400" placeholder="Your name" /></label>}
            <label className="block text-sm font-medium">Email address<input required type="email" value={email} onChange={e => setEmail(e.target.value)} className="mt-1.5 w-full rounded-lg border border-slate-200 px-3 py-2.5 outline-none focus:border-blue-400" placeholder="you@example.com" /></label>
            <label className="block text-sm font-medium">Password<input required minLength={8} type="password" value={password} onChange={e => setPassword(e.target.value)} className="mt-1.5 w-full rounded-lg border border-slate-200 px-3 py-2.5 outline-none focus:border-blue-400" placeholder="At least 8 characters" /></label>
            <button disabled={busy} className="w-full rounded-lg bg-[#294f83] px-4 py-3 text-sm font-semibold text-white disabled:opacity-60">{busy ? "Please wait…" : mode === "register" ? "Create account" : "Sign in"}</button>
          </form>
          {message && <p role="status" className="mt-4 rounded-lg bg-blue-50 p-3 text-sm text-blue-800">{message}</p>}
          <p className="mt-5 text-xs leading-5 text-slate-400">By continuing, you agree to use Crosslore respectfully. Keep your password private.</p>
        </section>
      </div>
    </main>
  );
}
