"use client";

import Logo from "@/components/Logo";
import ChipPicker from "@/components/ChipPicker";
import { FormEvent, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { api, getToken } from "@/lib/api";
import * as C from "@/lib/catalog";

const field = "mt-2 w-full rounded-lg border border-line bg-surface px-3 py-3 text-sm";

export default function OnboardingPage() {
  const router = useRouter();
  const [identityType, setIdentityType] = useState("");
  const [stage, setStage] = useState("");
  const [name, setName] = useState("");
  const [headline, setHeadline] = useState("");
  const [industry, setIndustry] = useState("");
  const [role, setRole] = useState("");
  const [location, setLocation] = useState("");
  const [skills, setSkills] = useState<string[]>([]);
  const [interests, setInterests] = useState<string[]>([]);
  const [goals, setGoals] = useState<string[]>([]);
  const [about, setAbout] = useState("");
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (!getToken()) { router.replace("/login"); return; }
    try { setIdentityType(localStorage.getItem("crosslore_signup_type") || ""); } catch { /* ignore */ }
    api<any>("/profiles/me").then((p) => {
      setName(p.display_name || ""); setHeadline(p.headline || ""); setIndustry(p.industry || ""); setRole(p.role || "");
      setLocation(p.location || ""); setSkills(p.skills || []); setInterests(p.interests || []); setGoals(p.collaboration_goals || []); setAbout(p.about || "");
    }).catch(() => setMessage("We couldn't load your saved profile. You can still complete it below."));
    api<any>("/profiles/me/extra").then((e) => { if (e.identity_type) setIdentityType(e.identity_type); if (e.experience_stage) setStage(e.experience_stage); }).catch(() => {});
  }, [router]);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true); setMessage("");
    try {
      await api("/profiles/me", { method: "PUT", body: { display_name: name.trim(), headline, industry, role: role || identityType, location, skills, interests, collaboration_goals: goals, about } });
      const current = await api<any>("/profiles/me/extra").catch(() => ({}));
      await api("/profiles/me/extra", { method: "PUT", body: { ...current, identity_type: identityType, experience_stage: stage } });
      try { localStorage.removeItem("crosslore_signup_type"); } catch { /* ignore */ }
      router.push("/profile/edit");
    } catch (e) { setMessage(e instanceof Error ? e.message : "Unable to save your profile right now."); }
    setBusy(false);
  }

  return (
    <main className="min-h-screen bg-transparent px-5 py-10 text-ink">
      <datalist id="roles">{C.ROLE_SUGGESTIONS.map((r) => <option key={r} value={r} />)}</datalist>
      <datalist id="cities">{C.CITIES.map((r) => <option key={r} value={r} />)}</datalist>
      <div className="mx-auto max-w-3xl"><Logo />
        <div className="mt-8 rounded-2xl border border-line bg-surface p-6 shadow-sm md:p-9">
          <h1 className="text-3xl font-bold tracking-tight">Set up your profile</h1>
          <p className="mt-2 text-sm leading-6 text-muted">Pick from the lists or add your own. You can be a founder and a musician, a designer and a business owner. Next you can add experience, education and more.</p>
          <form onSubmit={submit} className="mt-8 space-y-6">
            <div className="grid gap-5 md:grid-cols-2">
              <label className="text-sm font-medium">Name *<input required minLength={2} maxLength={80} value={name} onChange={(e) => setName(e.target.value)} placeholder="Your name" className={field} /></label>
              <label className="text-sm font-medium">I identify primarily as *<select required value={identityType} onChange={(e) => setIdentityType(e.target.value)} className={field}><option value="">Choose</option>{C.IDENTITY_TYPES.map((x) => <option key={x}>{x}</option>)}</select></label>
              <label className="text-sm font-medium">Current role<input maxLength={100} list="roles" value={role} onChange={(e) => setRole(e.target.value)} placeholder="Pick a suggestion or type your own" className={field} /></label>
              <label className="text-sm font-medium">Experience level<select value={stage} onChange={(e) => setStage(e.target.value)} className={field}><option value="">Choose (optional)</option>{C.EXPERIENCE_STAGES.map((x) => <option key={x}>{x}</option>)}</select></label>
              <label className="text-sm font-medium">Industry *<select required value={industry} onChange={(e) => setIndustry(e.target.value)} className={field}><option value="">Choose</option>{C.INDUSTRIES.map((x) => <option key={x}>{x}</option>)}{industry && !C.INDUSTRIES.includes(industry) && <option>{industry}</option>}</select></label>
              <label className="text-sm font-medium">Location<input maxLength={120} list="cities" value={location} onChange={(e) => setLocation(e.target.value)} placeholder="City, country or Remote" className={field} /></label>
            </div>
            <label className="block text-sm font-medium">Headline<input maxLength={160} value={headline} onChange={(e) => setHeadline(e.target.value)} placeholder="e.g. Designer helping health startups. Open to collaborations" className={field} /></label>
            <ChipPicker label="Skills" hint="Add at least five. Search, or open Browse suggestions." value={skills} onChange={setSkills} groups={C.SKILL_GROUPS} />
            <ChipPicker label="Interests" value={interests} onChange={setInterests} options={C.INTERESTS} />
            <fieldset><legend className="text-sm font-medium">What would you like to do on Crosslore?</legend><p className="mt-1 text-xs text-muted">Choose all that apply.</p>
              <div className="mt-3 flex flex-wrap gap-2">{C.GOALS.map((g) => <button key={g} type="button" aria-pressed={goals.includes(g)} onClick={() => setGoals((v) => (v.includes(g) ? v.filter((x) => x !== g) : [...v, g]))} className={`rounded-full border px-3 py-2 text-xs font-medium ${goals.includes(g) ? "border-ink bg-surface-2 font-semibold text-ink" : "border-line text-soft"}`}>{goals.includes(g) ? "✓ " : ""}{g}</button>)}</div></fieldset>
            <label className="block text-sm font-medium">About you<textarea maxLength={2000} rows={4} value={about} onChange={(e) => setAbout(e.target.value)} placeholder="Your background, what you do, and what you're looking for" className={field} /></label>
            {message && <p role="alert" className="rounded-lg bg-surface-2 p-3 text-sm">{message}</p>}
            <div className="flex flex-col-reverse justify-between gap-3 border-t border-line pt-5 sm:flex-row sm:items-center"><span className="text-xs text-muted">Only name, identity and industry are required.</span><button disabled={busy} className="rounded-lg bg-accent-grad px-6 py-3 text-sm font-semibold text-white disabled:opacity-50">{busy ? "Saving…" : "Save and continue"}</button></div>
          </form>
        </div>
      </div>
    </main>
  );
}
