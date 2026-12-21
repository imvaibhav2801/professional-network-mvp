"use client";
import { useEffect, useState } from "react";
import QRCode from "qrcode";
import { api } from "@/lib/api";

const input = "w-full rounded-lg border border-line bg-surface px-3 py-2.5 text-sm";

export default function TwoFactorCard() {
  const [st, setSt] = useState<{ enabled: boolean; backup_codes_left: number } | null>(null), [setup, setSetup] = useState<{ secret: string; otpauth_uri: string; qr: string } | null>(null);
  const [code, setCode] = useState(""), [pw, setPw] = useState(""), [codes, setCodes] = useState<string[] | null>(null), [err, setErr] = useState(""), [off, setOff] = useState(false);
  const load = () => api<typeof st>("/security/2fa/status").then(setSt).catch(() => {});
  useEffect(() => { load(); }, []);
  const fail = (e: unknown) => setErr(e instanceof Error ? e.message : "Something went wrong.");
  async function start() { setErr(""); try { const d = await api<{ secret: string; otpauth_uri: string }>("/security/2fa/setup", { method: "POST" }); setSetup({ ...d, qr: await QRCode.toDataURL(d.otpauth_uri, { margin: 1, width: 192 }) }); } catch (e) { fail(e); } }
  async function enable(e: React.FormEvent) { e.preventDefault(); setErr(""); try { const d = await api<{ backup_codes: string[] }>("/security/2fa/enable", { method: "POST", body: { code } }); setCodes(d.backup_codes); setSetup(null); setCode(""); load(); } catch (x) { fail(x); } }
  async function disable(e: React.FormEvent) { e.preventDefault(); setErr(""); try { await api("/security/2fa/disable", { method: "POST", body: { password: pw, code } }); setOff(false); setPw(""); setCode(""); setCodes(null); load(); } catch (x) { fail(x); } }
  if (!st) return null;
  return (
    <div className="space-y-3 text-sm">
      <p className="text-soft">{st.enabled ? "Two-step login is on. You need a code from your authenticator app each time you sign in with a password." : "Add a second step to sign-in with an authenticator app such as Google Authenticator or Authy, so a stolen password isn't enough."}</p>
      {codes && <div role="status" className="rounded-xl border border-ink bg-surface-2 p-4"><p className="font-semibold">Save these backup codes now</p><p className="mt-1 text-xs text-soft">Each works once if you lose your phone. They will not be shown again.</p><ul className="mt-3 grid grid-cols-2 gap-1.5 font-mono text-sm">{codes.map((c) => <li key={c}>{c}</li>)}</ul><button type="button" onClick={() => navigator.clipboard?.writeText(codes.join("\n"))} className="mt-3 rounded-lg border border-line px-3 py-1.5 text-xs font-semibold">Copy codes</button> <button type="button" onClick={() => setCodes(null)} className="ml-2 text-xs underline">I've saved them</button></div>}
      {!st.enabled && !setup && <button type="button" onClick={start} className="rounded-lg bg-black px-4 py-2.5 text-xs font-semibold text-white">Turn on two-step login</button>}
      {setup && <form onSubmit={enable} className="grid gap-4 sm:grid-cols-[192px_1fr]"><img src={setup.qr} width={192} height={192} alt="QR code to scan with your authenticator app" className="rounded-lg border border-line" />
        <div className="space-y-2"><p className="text-xs text-soft">1. Scan the code with your authenticator app, or enter this key by hand:</p><code className="block break-all rounded-lg bg-surface-2 p-2 text-xs">{setup.secret}</code><p className="text-xs text-soft">2. Enter the 6-digit code it shows.</p><input required inputMode="numeric" autoComplete="one-time-code" maxLength={6} value={code} onChange={(e) => setCode(e.target.value)} placeholder="123456" aria-label="6-digit code" className={input} /><button className="rounded-lg bg-black px-4 py-2.5 text-xs font-semibold text-white">Confirm and turn on</button></div></form>}
      {st.enabled && <p className="text-xs text-muted">{st.backup_codes_left} backup code{st.backup_codes_left === 1 ? "" : "s"} left.</p>}
      {st.enabled && !off && <button type="button" onClick={() => setOff(true)} className="rounded-lg border border-line px-4 py-2.5 text-xs font-semibold">Turn off</button>}
      {off && <form onSubmit={disable} className="grid max-w-sm gap-2"><input required type="password" autoComplete="current-password" value={pw} onChange={(e) => setPw(e.target.value)} placeholder="Your password" aria-label="Password" className={input} /><input required value={code} onChange={(e) => setCode(e.target.value)} placeholder="Authenticator or backup code" aria-label="Authenticator or backup code" className={input} /><div className="flex gap-2"><button className="rounded-lg bg-black px-4 py-2.5 text-xs font-semibold text-white">Turn off two-step login</button><button type="button" onClick={() => { setOff(false); setErr(""); }} className="text-xs underline">Cancel</button></div></form>}
      {err && <p role="alert" className="text-xs font-medium text-rose-700">{err}</p>}
      <p className="text-[11px] text-muted">Signing in with Google uses Google's own security instead.</p>
    </div>
  );
}
