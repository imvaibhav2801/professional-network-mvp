"use client";

import Logo from "@/components/Logo";
import { FormEvent, useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { safeNext } from "@/lib/api";
import { useT } from "@/lib/i18n";

const accountPaths=["Student / Learner","Professional / Employee","Founder / Business owner","Freelancer / Consultant","Creator / Artist","Educator / Researcher","Skilled worker / Service provider","Organisation / Institution","Exploring opportunities","Other"];

const API = (process.env.NEXT_PUBLIC_API_URL || "https://professional-network-mvp.onrender.com").replace(/\/$/, "");

export default function LoginPage() {
  const router = useRouter();
  const { t } = useT();
  const [mode, setMode] = useState<"register" | "login">("register");
  const [name, setName] = useState("");
  const [accountPath,setAccountPath]=useState("");
  const [otp, setOtp] = useState(""), [needOtp, setNeedOtp] = useState(false);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);
  const [showPassword, setShowPassword] = useState(false);
  const nextPath = useRef("/");
  const [googleId, setGoogleId] = useState("");
  const googleBox = useRef<HTMLDivElement>(null);
  const modeRef = useRef(mode);
  modeRef.current = mode;

  async function finish(token: string) {
    const meResponse = await fetch(`${API}/api/v1/auth/me`, { headers: { Authorization: `Bearer ${token}` } });
    if (!meResponse.ok) throw new Error("You are signed in, but we couldn't load your account. Please try again.");
    const profileResponse = await fetch(`${API}/api/v1/profiles/me`, { headers: { Authorization: `Bearer ${token}` } });
    const profile = profileResponse.ok ? await profileResponse.json() : null;
    try { localStorage.setItem("crosslore_returning", "1"); } catch {}
    router.push(!profile || !profile.industry || !profile.role ? "/onboarding" : nextPath.current);
  }

  async function onGoogle(credential: string) {
    setBusy(true); setMessage("");
    try {
      const r = await fetch(`${API}/api/v1/auth/google`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ credential }) });
      const d = await r.json();
      if (!r.ok) throw new Error(d.detail || "Google sign-in failed. Try again.");
      localStorage.setItem("crosslore_token", d.access_token);
      await finish(d.access_token);
    } catch (e) { setMessage(e instanceof Error ? e.message : "Google sign-in failed."); } finally { setBusy(false); }
  }

  useEffect(() => {
    const q = new URLSearchParams(window.location.search);
    nextPath.current = safeNext(q.get("next"));
    // Already signed in: there is nothing to do here, so go straight on.
    if (localStorage.getItem("crosslore_token")) { router.replace(nextPath.current); return; }
    // People who have signed in on this browser before see "Sign in" first; invite links and new visitors see sign-up.
    if (q.get("mode") === "login" || (!q.get("ref") && q.get("mode") !== "register" && localStorage.getItem("crosslore_returning"))) setMode("login");
    fetch(`${API}/api/v1/auth/providers`).then((r) => (r.ok ? r.json() : null)).then((d) => { if (d?.google && d.google_client_id) setGoogleId(d.google_client_id); }).catch(() => {});
  }, []);

  useEffect(() => {
    if (!googleId) return;
    const init = () => {
      const g = (window as any).google?.accounts?.id;
      if (!g || !googleBox.current) return;
      g.initialize({ client_id: googleId, callback: (resp: { credential: string }) => onGoogle(resp.credential) });
      g.renderButton(googleBox.current, { theme: "outline", size: "large", text: "continue_with", shape: "pill", width: 340 });
    };
    if ((window as any).google?.accounts?.id) { init(); return; }
    const s = document.createElement("script");
    s.src = "https://accounts.google.com/gsi/client"; s.async = true; s.onload = init;
    document.head.appendChild(s);
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [googleId]);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setMessage("");
    try {
      const response = await fetch(`${API}/api/v1/auth/${mode}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(mode === "register" ? { display_name: name, email, password } : { email, password, ...(needOtp ? { otp } : {}) }),
      });
      const data = await response.json();
      if (!response.ok) {
        if (data.detail === "two_factor_required") { setNeedOtp(true); setMessage(t("Enter the 6-digit code from your authenticator app, or a backup code.")); setBusy(false); return; }
        throw new Error(data.detail || "Something went wrong. Please try again.");
      }
      localStorage.setItem("crosslore_token", data.access_token);
      if(mode==="register" && accountPath) localStorage.setItem("crosslore_signup_type",accountPath);
      await finish(data.access_token);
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
          
          <h1 className="mt-3 text-2xl font-bold">{mode === "register" ? t("Create your account") : t("Welcome back")}</h1>
          <p className="mt-2 text-sm text-muted">{t("Meet people beyond your industry and build meaningful professional relationships.")}</p>
          <div className="mt-6 grid grid-cols-2 rounded-lg bg-chip p-1 text-sm">
            <button type="button" onClick={() => { setMode("register"); setMessage(""); }} className={`rounded-md py-2 ${mode === "register" ? "bg-surface font-semibold shadow-sm" : "text-muted"}`}>{t("Create account")}</button>
            <button type="button" onClick={() => { setMode("login"); setMessage(""); }} style={mode === "login" ? { backgroundColor: "#050505", color: "#ffffff" } : undefined} className={`rounded-md py-2 ${mode === "login" ? "font-semibold shadow-sm" : "text-muted"}`}>{t("Sign in")}</button>
          </div>
          {googleId && <div className="mb-5 mt-5"><div ref={googleBox} className="flex min-h-[44px] justify-center" /><div className="my-4 flex items-center gap-3 text-xs text-muted"><span className="h-px flex-1 bg-line" />{t("or use email")}<span className="h-px flex-1 bg-line" /></div></div>}
          <form onSubmit={submit} className="mt-5 space-y-4">
            {mode === "register" && <label className="block text-sm font-medium">{t("Full name")}<input required minLength={2} maxLength={80} value={name} onChange={e => setName(e.target.value)} className="mt-1.5 w-full rounded-lg border border-line px-3 py-2.5 outline-none focus:border-blue-400" placeholder={t("Your name")} /></label>}
            {mode === "register" && <label className="block text-sm font-medium">{t("I am joining Crosslore as")}<select required={mode==="register"} value={accountPath} onChange={e=>setAccountPath(e.target.value)} className="mt-1.5 w-full rounded-lg border border-line bg-surface px-3 py-2.5 text-sm"><option value="">{t("Choose your category")}</option>{accountPaths.map(x=><option key={x} value={x}>{t(x)}</option>)}</select><span className="mt-1 block text-xs font-normal text-muted">{t("You can add multiple roles and interests after creating your account.")}</span></label>}
            <label className="block text-sm font-medium">{t("Email address")}<input required type="email" autoComplete="email" value={email} onChange={e => setEmail(e.target.value)} className="mt-1.5 w-full rounded-lg border border-line px-3 py-2.5 outline-none focus:border-blue-400" placeholder="you@example.com" /></label>
            <label className="block text-sm font-medium">{t("Password")}<span className="relative mt-1.5 block"><input required minLength={8} type={showPassword ? "text" : "password"} autoComplete={mode === "register" ? "new-password" : "current-password"} value={password} onChange={e => setPassword(e.target.value)} className="w-full rounded-lg border border-line py-2.5 pl-3 pr-16 outline-none focus:border-blue-400" placeholder={mode === "register" ? t("At least 8 characters") : t("Your password")} /><button type="button" onClick={() => setShowPassword(v => !v)} aria-pressed={showPassword} className="absolute right-2 top-1/2 -translate-y-1/2 rounded-md px-2 py-1 text-xs font-semibold text-accent-ink">{showPassword ? t("Hide") : t("Show")}</button></span></label>
          {mode === "login" && needOtp && <label className="mt-4 block text-sm font-medium">{t("Authentication code")}<input required autoFocus inputMode="text" autoComplete="one-time-code" maxLength={12} value={otp} onChange={(e) => setOtp(e.target.value)} placeholder={t("123456 or backup code")} className="mt-1.5 w-full rounded-lg border border-line bg-surface px-3 py-3 text-sm" /></label>}
            <button disabled={busy} style={mode === "login" ? { backgroundColor: "#050505", backgroundImage: "none", color: "#ffffff" } : undefined} className="w-full rounded-lg bg-accent-grad px-4 py-3 text-sm font-semibold text-white disabled:opacity-60">{busy ? t("Please wait…") : mode === "register" ? t("Create account") : t("Sign in")}</button>
          </form>
          {mode === "login" && <a href="/forgot-password" className="mt-3 block text-center text-xs font-semibold text-accent-ink underline">{t("Forgot your password?")}</a>}
          {message && <p role="status" className="mt-4 rounded-lg bg-chip p-3 text-sm text-accent-ink">{message}</p>}
          <p className="mt-5 text-xs leading-5 text-muted">{t("By continuing, you agree to use Crosslore respectfully. Keep your password private.")}</p>
        </section>
      </div>
    </main>
  );
}
