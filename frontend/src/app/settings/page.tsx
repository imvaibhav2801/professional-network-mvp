"use client";
import { useCallback, useEffect, useRef, useState } from "react";
import AppHeader from "@/components/AppHeader";
import Avatar from "@/components/Avatar";
import { api, getToken } from "@/lib/api";
import TwoFactorCard from "@/components/TwoFactorCard";
import PushToggle from "@/components/PushToggle";
import { useT } from "@/lib/i18n";
import PaymentHistory from "@/components/PaymentHistory";

type Settings = { profile_visibility: "public" | "members"; private_mode: boolean; email_notifications: boolean; open_to: string[]; open_note: string; open_to_choices: string[] };

/** Resize and re-encode in the browser so uploads stay well under the 150 KB limit. */
function toJpeg(file: File, edge = 256): Promise<string> {
  return new Promise((resolve, reject) => {
    const url = URL.createObjectURL(file);
    const img = new Image();
    img.onload = () => {
      const side = Math.min(img.width, img.height);
      const canvas = document.createElement("canvas");
      canvas.width = canvas.height = edge;
      const ctx = canvas.getContext("2d");
      if (!ctx) return reject(new Error("Your browser can't process images."));
      ctx.drawImage(img, (img.width - side) / 2, (img.height - side) / 2, side, side, 0, 0, edge, edge);
      URL.revokeObjectURL(url);
      resolve(canvas.toDataURL("image/jpeg", 0.85));
    };
    img.onerror = () => reject(new Error("That file isn't an image we can read. Use a JPG or PNG."));
    img.src = url;
  });
}

function Card({ title, children }: { title: string; children: React.ReactNode }) {
  const { t } = useT();
  return <section className="rounded-2xl border border-line bg-surface p-5"><h2 className="text-[1rem] font-semibold">{t(title)}</h2><div className="mt-3 space-y-3">{children}</div></section>;
}
function Toggle({ label, hint, value, onChange }: { label: string; hint?: string; value: boolean; onChange: (v: boolean) => void }) {
  const { t } = useT();
  return <label className="flex cursor-pointer items-start justify-between gap-4"><span><b className="block text-sm">{t(label)}</b>{hint && <span className="text-xs text-muted">{t(hint)}</span>}</span><input type="checkbox" role="switch" checked={value} onChange={(e) => onChange(e.target.checked)} className="mt-1 h-5 w-5 accent-black" /></label>;
}

export default function SettingsPage() {
  const { t } = useT();
  const [s, setS] = useState<Settings | null>(null);
  const [profileId, setProfileId] = useState<number | null>(null);
  const [name, setName] = useState("");
  const [status, setStatus] = useState<{ email: string; email_verified: boolean } | null>(null);
  const [blocks, setBlocks] = useState<{ user_id: number; display_name: string }[]>([]);
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");
  const [photoKey, setPhotoKey] = useState(0);
  const [pw, setPw] = useState({ current_password: "", new_password: "" });
  const [del, setDel] = useState({ password: "", confirm: "", open: false });
  const [appearance, setAppearance] = useState<"light" | "dark" | "system">("system");
  const [compact, setCompact] = useState(false);
  const [reducedMotion, setReducedMotion] = useState(false);
  const [mediaAutoplay, setMediaAutoplay] = useState(true);
  const [sessions, setSessions] = useState<{id:string;device:string;ip_address:string;created_at:string;last_seen_at:string;is_current:boolean}[]>([]);
  const [securityActivity, setSecurityActivity] = useState<{id:string;device:string;ip_address:string;created_at:string;revoked_at:string|null;status:string}[]>([]);
  const file = useRef<HTMLInputElement>(null);

  useEffect(() => {
    try {
      const saved = JSON.parse(localStorage.getItem("crosslore_preferences") || "{}");
      if (["light", "dark", "system"].includes(saved.appearance)) setAppearance(saved.appearance);
      setCompact(!!saved.compact); setReducedMotion(!!saved.reducedMotion);
      setMediaAutoplay(saved.mediaAutoplay !== false);
    } catch { /* use defaults */ }
  }, []);
  useEffect(() => {
    const prefs = { appearance, compact, reducedMotion, mediaAutoplay };
    try { localStorage.setItem("crosslore_preferences", JSON.stringify(prefs)); } catch { /* storage may be unavailable */ }
    const dark = appearance === "dark" || (appearance === "system" && window.matchMedia("(prefers-color-scheme: dark)").matches);
    document.documentElement.dataset.theme = dark ? "dark" : "light";
    document.documentElement.dataset.compact = compact ? "true" : "false";
    document.documentElement.dataset.reducedMotion = reducedMotion ? "true" : "false";
  }, [appearance, compact, reducedMotion, mediaAutoplay]);

  const load = useCallback(async () => {
    if (!getToken()) { setErr(t("Sign in to manage your settings.")); return; }
    try {
      const [st, me, a, b, activeSessions, activity] = await Promise.all([api<Settings>("/account/settings"), api<any>("/profiles/me"), api<any>("/auth/status"), api<any[]>("/safety/blocks"), api<any[]>("/security/sessions"), api<any[]>("/security/activity")]);
      setS(st); setProfileId(me.id); setName(me.display_name || ""); setStatus(a); setBlocks(b); setSessions(activeSessions); setSecurityActivity(activity);
    } catch (e) { setErr(e instanceof Error ? e.message : "Could not load settings."); }
  }, []);
  useEffect(() => { load(); }, [load]);

  async function save(patch: Partial<Settings>) {
    if (!s) return;
    setS({ ...s, ...patch }); setErr("");
    try { setS(await api<Settings>("/account/settings", { method: "PUT", body: patch })); setMsg(t("Saved.")); } catch (e) { setErr(e instanceof Error ? e.message : "Could not save."); load(); }
  }
  async function upload(f?: File) {
    if (!f) return;
    setErr("");
    try { await api("/profiles/me/avatar", { method: "PUT", body: { data_url: await toJpeg(f) } }); setPhotoKey((k) => k + 1); setMsg(t("Photo updated.")); } catch (e) { setErr(e instanceof Error ? e.message : "Upload failed."); }
  }
  async function removePhoto() { try { await api("/profiles/me/avatar", { method: "DELETE" }); setPhotoKey((k) => k + 1); setMsg(t("Photo removed.")); } catch (e) { setErr(e instanceof Error ? e.message : "Could not remove."); } }
  async function changePw(e: React.FormEvent) {
    e.preventDefault(); setErr("");
    try { await api("/account/password", { method: "POST", body: pw }); setPw({ current_password: "", new_password: "" }); setMsg(t("Password changed.")); } catch (x) { setErr(x instanceof Error ? x.message : "Could not change password."); }
  }

  async function revokeSession(id: string) {
    try { await api(`/security/sessions/${id}`, { method: "DELETE" }); setSessions((v) => v.filter((x) => x.id !== id)); setMsg(t("Session signed out.")); }
    catch (e) { setErr(e instanceof Error ? e.message : "Could not revoke session."); }
  }
  async function revokeOthers() {
    try { const result = await api<{count:number}>("/security/sessions/revoke-others", { method: "POST" }); setSessions((v) => v.filter((x) => x.is_current)); setMsg(`${t("Signed out of other sessions:")} ${result.count}`); }
    catch (e) { setErr(e instanceof Error ? e.message : "Could not revoke other sessions."); }
  }
  async function verify() { try { await api("/auth/verify/request", { method: "POST" }); setMsg(t("Confirmation email sent. Check your inbox.")); } catch (e) { setErr(e instanceof Error ? e.message : "Could not send."); } }
  async function unblock(id: number) { try { await api(`/safety/block/${id}`, { method: "DELETE" }); setBlocks((v) => v.filter((b) => b.user_id !== id)); } catch (e) { setErr(e instanceof Error ? e.message : "Could not unblock."); } }
  async function exportData() {
    try {
      const d = await api("/account-data/export");
      const a = document.createElement("a");
      a.href = URL.createObjectURL(new Blob([JSON.stringify(d, null, 2)], { type: "application/json" }));
      a.download = "crosslore-data.json"; a.click();
    } catch (e) { setErr(e instanceof Error ? e.message : "Export failed."); }
  }
  async function deleteAccount(e: React.FormEvent) {
    e.preventDefault(); setErr("");
    try {
      await api("/account-data/delete", { method: "POST", body: { password: del.password, confirm: del.confirm } });
      try { localStorage.removeItem("crosslore_token"); } catch { /* ignore */ }
      window.location.href = "/";
    } catch (x) { setErr(x instanceof Error ? x.message : "Could not delete account."); }
  }

  const input = "w-full rounded-lg border border-line bg-surface px-3 py-2.5 text-sm";
  return (
    <div className="min-h-screen text-ink">
      <AppHeader active="/settings" />
      <main className="mx-auto max-w-2xl space-y-4 px-4 py-6">
        <h1 className="text-2xl font-semibold tracking-tight">{t("Settings")}</h1>
        {err && <p role="alert" className="rounded-lg border border-line bg-surface-2 p-3 text-sm">{err}</p>}
        {msg && !err && <p role="status" className="rounded-lg border border-line bg-surface-2 p-3 text-sm">{msg}</p>}
        <Card title="Appearance">
          <p className="text-xs text-muted">{t("Choose how Crosslore looks on this device. Your preference is saved locally.")}</p>
          <div className="grid grid-cols-3 gap-2">{(["light", "dark", "system"] as const).map((v) => <button key={v} onClick={() => setAppearance(v)} aria-pressed={appearance === v} className={`rounded-xl border px-3 py-3 text-sm font-semibold capitalize ${appearance === v ? "border-ink bg-ink text-white" : "border-line bg-surface"}`}>{t(v === "light" ? "Light" : v === "dark" ? "Dark" : "System")}</button>)}</div>
        </Card>
        <Card title="Accessibility & experience">
          <Toggle label="Compact layout" hint="Reduce spacing to fit more content on screen." value={compact} onChange={setCompact} />
          <Toggle label="Reduce animations" hint="Limit non-essential motion and transitions." value={reducedMotion} onChange={setReducedMotion} />
          <Toggle label="Autoplay videos" hint="Allow videos in the feed to start automatically where supported." value={mediaAutoplay} onChange={setMediaAutoplay} />
        </Card>
        {s && <>
          <Card title="Profile photo">
            <div className="flex items-center gap-4">
              <Avatar key={photoKey} id={profileId} name={name || "You"} size={72} />
              <div className="flex flex-wrap gap-2">
                <input ref={file} type="file" accept="image/png,image/jpeg,image/webp" className="hidden" onChange={(e) => upload(e.target.files?.[0])} />
                <button onClick={() => file.current?.click()} className="rounded-lg bg-accent-grad px-4 py-2 text-xs font-semibold text-white">{t("Upload photo")}</button>
                <button onClick={removePhoto} className="rounded-lg border border-line px-4 py-2 text-xs font-semibold">{t("Remove")}</button>
                <a href="/profile/edit" className="rounded-lg border border-line px-4 py-2 text-xs font-semibold">{t("Edit profile details")}</a>
              </div>
            </div>
          </Card>
          <Card title="Open to">
            <p className="text-xs text-muted">{t("Shown on your profile so people know how to approach you.")}</p>
            <div className="flex flex-wrap gap-2">{s.open_to_choices.map((c) => { const on = s.open_to.includes(c); return <button key={c} aria-pressed={on} onClick={() => save({ open_to: on ? s.open_to.filter((x) => x !== c) : [...s.open_to, c] })} className={`rounded-full border px-3.5 py-1.5 text-xs font-semibold ${on ? "border-ink bg-ink text-base" : "border-line"}`}>{t(c)}</button>; })}</div>
            <input defaultValue={s.open_note} maxLength={160} onBlur={(e) => e.target.value !== s.open_note && save({ open_note: e.target.value })} aria-label={t("Short note")} placeholder={t("Short note, e.g. Happy to review portfolios on weekends")} className={input} />
          </Card>
          <Card title="Privacy">
            <Toggle label="Only signed-in members can see my profile" hint="Hides your profile and photo from search engines and visitors who aren't signed in." value={s.profile_visibility === "members"} onChange={(v) => save({ profile_visibility: v ? "members" : "public" })} />
            <Toggle label="Private mode" hint="You won't appear in other people's profile views, and you won't see who viewed yours." value={s.private_mode} onChange={(v) => save({ private_mode: v })} />
            <Toggle label="Email me about activity" hint="Connection requests and messages." value={s.email_notifications} onChange={(v) => save({ email_notifications: v })} />
          </Card>
        </>}
        {status && <Card title="Email">
          <p className="text-sm">{status.email} · <b>{status.email_verified ? t("Confirmed") : t("Not confirmed")}</b></p>
          {!status.email_verified && <button onClick={verify} className="rounded-lg border border-line px-4 py-2 text-xs font-semibold">{t("Send confirmation email")}</button>}
        </Card>}
        {s && <Card title="Password">
          <form onSubmit={changePw} className="space-y-2">
            <input type="password" autoComplete="current-password" required value={pw.current_password} onChange={(e) => setPw({ ...pw, current_password: e.target.value })} aria-label={t("Current password")} placeholder={t("Current password")} className={input} />
            <input type="password" autoComplete="new-password" required minLength={8} value={pw.new_password} onChange={(e) => setPw({ ...pw, new_password: e.target.value })} aria-label={t("New password")} placeholder={t("New password (8+ characters)")} className={input} />
            <button className="rounded-lg bg-accent-grad px-4 py-2 text-xs font-semibold text-white">{t("Change password")}</button>
          </form>
        </Card>}

        {s && <Card title="Notifications on this device"><PushToggle /></Card>}
        {s && <Card title="Two-step login"><TwoFactorCard /></Card>}
        {s && <Card title="Security centre">
          <p className="text-xs text-muted">{t("Review devices currently signed in to your Crosslore account. Signing out a device revokes its session immediately.")}</p>
          <div className="flex flex-wrap items-center justify-between gap-2"><span className="text-sm font-semibold">{sessions.length} {t(sessions.length===1?"active session":"active sessions")}</span><button onClick={revokeOthers} disabled={!sessions.some((x)=>!x.is_current)} className="rounded-lg border border-line px-3 py-2 text-xs font-semibold disabled:opacity-40">{t("Sign out all other devices")}</button></div>
          <div className="space-y-2">{sessions.map((x)=><div key={x.id} className="flex flex-col gap-2 rounded-xl border border-line p-3 sm:flex-row sm:items-center sm:justify-between"><div className="min-w-0"><p className="break-words text-sm font-semibold">{x.device || t("Unknown device")} {x.is_current && <span className="ml-1 rounded-full bg-surface-2 px-2 py-0.5 text-[10px]">{t("This device")}</span>}</p><p className="text-xs text-muted">IP {x.ip_address || t("Unavailable")} · {t("Signed in")} {new Date(x.created_at).toLocaleString()}</p><p className="text-xs text-muted">{t("Last active")} {new Date(x.last_seen_at).toLocaleString()}</p></div>{!x.is_current && <button onClick={()=>revokeSession(x.id)} className="self-start rounded-lg border border-line px-3 py-2 text-xs font-semibold">{t("Sign out")}</button>}</div>)}
          {!sessions.length && <p className="text-sm text-muted">{t("No managed sessions found. Sign in again to register this device.")}</p>}</div>
          <div className="border-t border-line pt-3"><h3 className="text-sm font-semibold">{t("Recent sign-in history")}</h3><div className="mt-2 space-y-2">{securityActivity.slice(0,8).map((x)=><div key={x.id} className="flex items-center justify-between gap-3 text-xs"><div className="min-w-0"><p className="truncate font-medium">{x.device}</p><p className="text-muted">{x.ip_address || t("IP unavailable")} · {new Date(x.created_at).toLocaleString()}</p></div><span className={x.status==="active"?"text-emerald-700":"text-muted"}>{x.status==="active"?t("Active"):t("Signed out")}</span></div>)}{!securityActivity.length && <p className="text-xs text-muted">{t("No sign-in history yet.")}</p>}</div></div>
          <p className="text-xs text-muted">{t("Two-step verification is not enabled yet. It should be added with a verified email or authenticator app before being presented as active.")}</p>
        </Card>}
        {s && <Card title="Blocked people">
          {blocks.map((b) => <div key={b.user_id} className="flex items-center justify-between text-sm">{b.display_name}<button onClick={() => unblock(b.user_id)} className="rounded-lg border border-line px-3 py-1.5 text-xs">{t("Unblock")}</button></div>)}
          {!blocks.length && <p className="text-sm text-muted">{t("You haven't blocked anyone.")}</p>}
        </Card>}
        <PaymentHistory />
        {s && <Card title="Your data">
          <button onClick={exportData} className="rounded-lg border border-line px-4 py-2 text-xs font-semibold">{t("Download my data (JSON)")}</button>
          {!del.open ? <button onClick={() => setDel({ ...del, open: true })} className="block text-xs font-semibold text-muted underline">{t("Delete my account")}</button> :
            <form onSubmit={deleteAccount} className="space-y-2 rounded-xl border border-line p-4">
              <p className="text-sm">{t("This permanently deletes your profile, posts, messages and connections. It also deletes groups, projects and jobs you created. It can't be undone.")}</p>
              <input type="password" required value={del.password} onChange={(e) => setDel({ ...del, password: e.target.value })} aria-label={t("Your password")} placeholder={t("Your password")} className={input} />
              <input required value={del.confirm} onChange={(e) => setDel({ ...del, confirm: e.target.value })} aria-label={t("Type DELETE to confirm")} placeholder={t("Type DELETE to confirm")} className={input} />
              <div className="flex gap-2"><button disabled={del.confirm !== "DELETE"} className="rounded-lg bg-ink px-4 py-2 text-xs font-semibold text-base disabled:opacity-40">{t("Delete everything")}</button><button type="button" onClick={() => setDel({ password: "", confirm: "", open: false })} className="rounded-lg border border-line px-4 py-2 text-xs">{t("Cancel")}</button></div>
            </form>}
        </Card>}
        <button onClick={async () => { try { await api("/security/sessions/current", { method: "DELETE" }); } catch { /* always clear local credentials */ } try { localStorage.removeItem("crosslore_token"); } catch { /* ignore */ } window.location.href = "/"; }} className="text-sm font-semibold text-muted underline">{t("Sign out")}</button>
      </main>
    </div>
  );
}
