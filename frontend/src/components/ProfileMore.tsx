"use client";
import { useEffect, useState } from "react";
import ChipPicker from "@/components/ChipPicker";
import { api } from "@/lib/api";
import * as C from "@/lib/catalog";

type Item = Record<string, string>;
type Core = { display_name: string; headline: string; industry: string; role: string; location: string; about: string; skills: string[]; interests: string[]; collaboration_goals: string[] };
type Extra = { pronouns: string; identity_type: string; experience_stage: string; secondary_industries: string[]; languages: Item[]; certifications: Item[]; volunteering: Item[]; website: string };
const input = "mt-1.5 w-full rounded-lg border border-line bg-surface px-3 py-2.5 text-sm outline-none focus:border-accent-ink";

/** Quick-pick details (skills, interests, identity, certifications, volunteering) saved to their own endpoints. */
export default function ProfileMore() {
  const [core, setCore] = useState<Core | null>(null);
  const [ex, setEx] = useState<Extra | null>(null);
  const [msg, setMsg] = useState("");
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    Promise.all([api<Core>("/profiles/me"), api<Extra>("/profiles/me/extra")]).then(([c, e]) => { setCore(c); setEx(e); }).catch(() => setMsg("Could not load your details."));
  }, []);
  if (!core || !ex) return msg ? <p className="mt-6 rounded-lg bg-surface-2 p-3 text-sm text-accent-ink">{msg}</p> : null;
  const setC = <K extends keyof Core>(k: K, v: Core[K]) => setCore((c) => (c ? { ...c, [k]: v } : c));
  const setE = <K extends keyof Extra>(k: K, v: Extra[K]) => setEx((e) => (e ? { ...e, [k]: v } : e));
  const setList = (k: "certifications" | "volunteering", i: number, f: string, v: string) => setE(k, ex[k].map((x, n) => (n === i ? { ...x, [f]: v } : x)));
  async function save() {
    if (!core || !ex) return;
    setBusy(true); setMsg("");
    try {
      await api("/profiles/me", { method: "PUT", body: { ...core } });
      const saved = await api<Extra>("/profiles/me/extra", { method: "PUT", body: { ...ex, certifications: ex.certifications.filter((x) => x.name), volunteering: ex.volunteering.filter((x) => x.role) } });
      setEx(saved); setMsg("Details saved.");
    } catch (e) { setMsg(e instanceof Error ? e.message : "Could not save."); } finally { setBusy(false); }
  }
  const rows = (k: "certifications" | "volunteering", title: string, fields: [string, string][]) => (
    <div>
      <div className="flex items-center justify-between"><h3 className="text-xs font-semibold text-soft">{title}</h3><button type="button" onClick={() => setE(k, [...ex[k], {}])} className="text-xs font-semibold text-accent-ink">＋ Add</button></div>
      {ex[k].map((it, i) => (
        <div key={i} className="mt-2 grid gap-2 rounded-xl border border-line bg-surface-2 p-3 sm:grid-cols-2">
          {fields.map(([f, label]) => <input key={f} aria-label={label} placeholder={label} value={it[f] || ""} onChange={(e) => setList(k, i, f, e.target.value)} className="rounded-lg border border-line bg-surface px-3 py-2 text-sm" />)}
          <button type="button" onClick={() => setE(k, ex[k].filter((_, n) => n !== i))} className="text-left text-xs text-rose-600">Remove</button>
        </div>
      ))}
    </div>
  );
  return (
    <div className="mt-6 rounded-2xl border border-line bg-surface p-5">
      <h2 className="text-sm font-semibold">Skills, interests and details</h2>
      <p className="mt-1 text-xs text-muted">Pick from suggestions or type your own. These help people and matches find you.</p>
      <div className="mt-4 grid gap-4 sm:grid-cols-2">
        <label className="text-xs font-medium text-soft">Pronouns<select value={ex.pronouns} onChange={(e) => setE("pronouns", e.target.value)} className={input}><option value="">Not shown</option>{C.PRONOUNS.map((p) => <option key={p}>{p}</option>)}</select></label>
        <label className="text-xs font-medium text-soft">Website<input value={ex.website} maxLength={200} onChange={(e) => setE("website", e.target.value)} placeholder="yourname.com" className={input} /></label>
        <label className="text-xs font-medium text-soft">I identify primarily as<select value={ex.identity_type} onChange={(e) => setE("identity_type", e.target.value)} className={input}><option value="">Choose</option>{C.IDENTITY_TYPES.map((p) => <option key={p}>{p}</option>)}</select></label>
        <label className="text-xs font-medium text-soft">Experience level<select value={ex.experience_stage} onChange={(e) => setE("experience_stage", e.target.value)} className={input}><option value="">Choose</option>{C.EXPERIENCE_STAGES.map((p) => <option key={p}>{p}</option>)}</select></label>
      </div>
      <div className="mt-4 space-y-4">
        <ChipPicker label="Other industries you work in" hint="Up to 3." value={ex.secondary_industries} onChange={(v) => setE("secondary_industries", v)} options={C.INDUSTRIES} max={3} />
        <ChipPicker label="Skills" hint="Start with your top five." value={core.skills} onChange={(v) => setC("skills", v)} groups={C.SKILL_GROUPS} max={30} />
        <ChipPicker label="Interests" value={core.interests} onChange={(v) => setC("interests", v)} options={C.INTERESTS} max={30} />
        <ChipPicker label="What you want from Crosslore" value={core.collaboration_goals} onChange={(v) => setC("collaboration_goals", v)} options={C.GOALS} max={12} />
        {rows("certifications", "Licences & certifications", [["name", "Name"], ["issuer", "Issued by"], ["year", "Year"], ["url", "Credential link"]])}
        {rows("volunteering", "Volunteering", [["role", "Role"], ["organization", "Organisation"], ["period", "Time period"], ["description", "What you did"]])}
      </div>
      <div className="mt-5 flex items-center gap-3"><button type="button" onClick={save} disabled={busy} className="rounded-lg bg-accent-grad px-5 py-2.5 text-sm font-semibold text-white disabled:opacity-50">{busy ? "Saving…" : "Save these details"}</button>{msg && <span role="status" className="text-sm text-accent-ink">{msg}</span>}</div>
    </div>
  );
}
