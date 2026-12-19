"use client";

import { useEffect, useMemo, useState } from "react";
import { useRouter } from "next/navigation";
import AppHeader from "@/components/AppHeader";
import Avatar from "@/components/Avatar";
import ChipPicker from "@/components/ChipPicker";
import { api, getToken } from "@/lib/api";
import * as C from "@/lib/catalog";

type Item = Record<string, string>;
type Core = { id?: number; display_name: string; headline: string; industry: string; role: string; location: string; about: string; skills: string[]; interests: string[]; collaboration_goals: string[] };
type Showcase = { experience: Item[]; education: Item[]; services: Item[]; portfolio: Item[]; achievements: Item[]; links: Item[]; availability: string };
type Extra = { pronouns: string; identity_type: string; experience_stage: string; secondary_industries: string[]; languages: Item[]; certifications: Item[]; volunteering: Item[]; website: string };

const emptyCore: Core = { display_name: "", headline: "", industry: "", role: "", location: "", about: "", skills: [], interests: [], collaboration_goals: [] };
const emptySc: Showcase = { experience: [], education: [], services: [], portfolio: [], achievements: [], links: [], availability: "" };
const emptyEx: Extra = { pronouns: "", identity_type: "", experience_stage: "", secondary_industries: [], languages: [], certifications: [], volunteering: [], website: "" };

type Field = { key: string; label: string; kind?: "text" | "area" | "select" | "date" | "year" | "current"; options?: string[]; placeholder?: string; wide?: boolean; list?: string };
type Section = { id: string; source: "showcase" | "extra"; key: string; title: string; hint: string; fields: Field[]; summary: (i: Item) => string };

const period = (i: Item, p = "") => {
  const s = [i[p + "start_month"], i[p + "start_year"]].filter(Boolean).join(" ");
  const e = i[p + "current"] === "yes" ? "Present" : [i[p + "end_month"], i[p + "end_year"]].filter(Boolean).join(" ");
  return [s, e].filter(Boolean).join(" – ");
};

const SECTIONS: Section[] = [
  { id: "experience", source: "showcase", key: "experience", title: "Experience", hint: "Jobs, businesses, freelance work, internships and independent practice.", summary: (i) => [i.title, i.organization].filter(Boolean).join(" at "),
    fields: [{ key: "title", label: "Title *", placeholder: "Product Designer", list: "roles" }, { key: "organization", label: "Company or client", placeholder: "Company, studio or independent" }, { key: "type", label: "Employment type", kind: "select", options: C.EMPLOYMENT_TYPES }, { key: "location", label: "Location", placeholder: "City or Remote", list: "cities" }, { key: "start", label: "Start date", kind: "date" }, { key: "end", label: "End date", kind: "date" }, { key: "current", label: "I currently work here", kind: "current", wide: true }, { key: "description", label: "What did you do?", kind: "area", wide: true, placeholder: "Responsibilities, outcomes and work you are proud of" }] },
  { id: "education", source: "showcase", key: "education", title: "Education", hint: "Degrees, schools, courses, bootcamps and self-directed learning.", summary: (i) => [i.degree, i.institution].filter(Boolean).join(", "),
    fields: [{ key: "institution", label: "School or provider *", placeholder: "College, academy or platform" }, { key: "degree", label: "Qualification", kind: "select", options: C.DEGREES }, { key: "field", label: "Field of study", placeholder: "Computer Science, Music production…" }, { key: "start_year", label: "Start year", kind: "year" }, { key: "end_year", label: "End year (or expected)", kind: "year" }, { key: "grade", label: "Grade (optional)", placeholder: "8.5 CGPA, First class…" }, { key: "description", label: "Activities and details", kind: "area", wide: true }] },
  { id: "certifications", source: "extra", key: "certifications", title: "Licences & certifications", hint: "Professional certificates, licences and completed courses.", summary: (i) => [i.name, i.issuer].filter(Boolean).join(", "),
    fields: [{ key: "name", label: "Name *", placeholder: "AWS Solutions Architect" }, { key: "issuer", label: "Issued by", placeholder: "Organisation" }, { key: "year", label: "Year", kind: "year" }, { key: "url", label: "Credential link", placeholder: "https://…" }] },
  { id: "volunteering", source: "extra", key: "volunteering", title: "Volunteering", hint: "Causes, mentoring, community work and unpaid leadership.", summary: (i) => [i.role, i.organization].filter(Boolean).join(" at "),
    fields: [{ key: "role", label: "Role *", placeholder: "Mentor" }, { key: "organization", label: "Organisation", placeholder: "Charity, club or community" }, { key: "period", label: "Time period", placeholder: "2023 – Present" }, { key: "description", label: "Details", kind: "area", wide: true }] },
  { id: "services", source: "showcase", key: "services", title: "Services", hint: "What people can hire, commission or book you for.", summary: (i) => i.title || "",
    fields: [{ key: "title", label: "Service *", placeholder: "Website design, Live performance…" }, { key: "type", label: "Category", placeholder: "Design, Music, Business…" }, { key: "price", label: "Rate (optional)", placeholder: "Starting at ₹…, Negotiable" }, { key: "description", label: "Description", kind: "area", wide: true }] },
  { id: "portfolio", source: "showcase", key: "portfolio", title: "Projects & portfolio", hint: "Products, research, videos, writing, performances and other work.", summary: (i) => i.title || "",
    fields: [{ key: "title", label: "Project title *" }, { key: "type", label: "Format", placeholder: "Website, Video, Research…" }, { key: "url", label: "Link", placeholder: "https://…" }, { key: "description", label: "About this work", kind: "area", wide: true }] },
  { id: "achievements", source: "showcase", key: "achievements", title: "Honours & awards", hint: "Awards, publications, records and notable milestones.", summary: (i) => i.title || "",
    fields: [{ key: "title", label: "Title *" }, { key: "issuer", label: "Awarded by" }, { key: "date", label: "Year", kind: "year" }, { key: "description", label: "Details", kind: "area", wide: true }] },
  { id: "links", source: "showcase", key: "links", title: "Links", hint: "Your website, socials, channels and booking pages.", summary: (i) => i.label || "",
    fields: [{ key: "label", label: "Type *", kind: "select", options: C.LINK_LABELS }, { key: "url", label: "URL", placeholder: "https://…" }] },
];

const input = "mt-1.5 w-full rounded-lg border border-line bg-surface px-3 py-2.5 text-sm outline-none focus:ring-2 focus:ring-line";

function EntryField({ f, item, set }: { f: Field; item: Item; set: (k: string, v: string) => void }) {
  if (f.kind === "current") return <label className="flex items-center gap-2 text-xs font-medium sm:col-span-2"><input type="checkbox" checked={item.current === "yes"} onChange={(e) => set("current", e.target.checked ? "yes" : "")} className="h-4 w-4 accent-black" />{f.label}</label>;
  if (f.kind === "date") {
    if (f.key === "end" && item.current === "yes") return <div className="text-xs text-muted">End date: Present</div>;
    return <fieldset className="text-xs font-medium"><legend>{f.label}</legend><div className="mt-1.5 grid grid-cols-2 gap-2">
      <select aria-label={`${f.label} month`} value={item[f.key + "_month"] || ""} onChange={(e) => set(f.key + "_month", e.target.value)} className="rounded-lg border border-line bg-surface px-2 py-2.5 text-sm"><option value="">Month</option>{C.MONTHS.map((m) => <option key={m}>{m}</option>)}</select>
      <select aria-label={`${f.label} year`} value={item[f.key + "_year"] || ""} onChange={(e) => set(f.key + "_year", e.target.value)} className="rounded-lg border border-line bg-surface px-2 py-2.5 text-sm"><option value="">Year</option>{C.YEARS.map((y) => <option key={y}>{y}</option>)}</select></div></fieldset>;
  }
  const cls = `text-xs font-medium text-soft ${f.wide ? "sm:col-span-2" : ""}`;
  if (f.kind === "area") return <label className={cls}>{f.label}<textarea rows={3} maxLength={300} value={item[f.key] || ""} onChange={(e) => set(f.key, e.target.value)} placeholder={f.placeholder} className={input} /></label>;
  if (f.kind === "select") return <label className={cls}>{f.label}<select value={item[f.key] || ""} onChange={(e) => set(f.key, e.target.value)} className={input}><option value="">Select</option>{f.options!.map((o) => <option key={o}>{o}</option>)}</select></label>;
  if (f.kind === "year") return <label className={cls}>{f.label}<select value={item[f.key] || ""} onChange={(e) => set(f.key, e.target.value)} className={input}><option value="">Select</option>{C.YEARS.map((y) => <option key={y}>{y}</option>)}</select></label>;
  return <label className={cls}>{f.label}<input value={item[f.key] || ""} maxLength={300} list={f.list} onChange={(e) => set(f.key, e.target.value)} placeholder={f.placeholder} className={input} /></label>;
}

export default function ProfileEditor() {
  const router = useRouter();
  const [core, setCore] = useState<Core>(emptyCore);
  const [sc, setSc] = useState<Showcase>(emptySc);
  const [ex, setEx] = useState<Extra>(emptyEx);
  const [tab, setTab] = useState("basics");
  const [hasPhoto, setHasPhoto] = useState(false);
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState("");
  const [dirty, setDirty] = useState(false);

  useEffect(() => {
    if (!getToken()) { router.replace("/login"); return; }
    Promise.all([api<Core>("/profiles/me"), api<Showcase>("/profiles/me/showcase"), api<Extra>("/profiles/me/extra")]).then(async ([c, s, e]) => {
      setCore({ ...emptyCore, ...c }); setSc({ ...emptySc, ...s }); setEx({ ...emptyEx, ...e });
      try { const r = await fetch(`${process.env.NEXT_PUBLIC_API_URL || "https://professional-network-mvp.onrender.com"}/api/v1/profiles/${c.id}/avatar`, { headers: { Authorization: `Bearer ${getToken()}` } }); setHasPhoto(r.ok); } catch { /* no photo */ }
    }).catch((e) => setMsg(e instanceof Error ? e.message : "Could not load your profile."));
  }, [router]);

  useEffect(() => {
    const warn = (e: BeforeUnloadEvent) => { if (dirty) e.preventDefault(); };
    window.addEventListener("beforeunload", warn);
    return () => window.removeEventListener("beforeunload", warn);
  }, [dirty]);

  const strength = useMemo(() => C.profileStrength({ ...core, goals: core.collaboration_goals, experience: sc.experience, education: sc.education, hasPhoto, languages: ex.languages, links: sc.links }), [core, sc, ex, hasPhoto]);

  const touch = () => setDirty(true);
  const setC = <K extends keyof Core>(k: K, v: Core[K]) => { setCore((c) => ({ ...c, [k]: v })); touch(); };
  const setE = <K extends keyof Extra>(k: K, v: Extra[K]) => { setEx((c) => ({ ...c, [k]: v })); touch(); };

  function list(sec: Section): Item[] { return (sec.source === "showcase" ? sc[sec.key as keyof Showcase] : ex[sec.key as keyof Extra]) as Item[]; }
  function setList(sec: Section, items: Item[]) { touch(); if (sec.source === "showcase") setSc((s) => ({ ...s, [sec.key]: items })); else setEx((s) => ({ ...s, [sec.key]: items })); }

  async function save() {
    setMsg("");
    if (core.display_name.trim().length < 2) { setTab("basics"); setMsg("Add your name first."); return; }
    setBusy(true);
    try {
      const withPeriod = (arr: Item[], p = "") => arr.map((i) => ({ ...i, period: period(i, p) || i.period || "" }));
      const education: Item[] = sc.education.map((i) => ({ ...i, year: [i.start_year, i.end_year].filter(Boolean).join(" – ") || i.year || "" }));
      await api("/profiles/me", { method: "PUT", body: { display_name: core.display_name.trim(), headline: core.headline, industry: core.industry, role: core.role, location: core.location, about: core.about, skills: core.skills, interests: core.interests, collaboration_goals: core.collaboration_goals } });
      await api("/profiles/me/showcase", { method: "PUT", body: { ...sc, experience: withPeriod(sc.experience.filter((i) => i.title)), education: education.filter((i) => i.institution || i.degree), services: sc.services.filter((i) => i.title), portfolio: sc.portfolio.filter((i) => i.title), achievements: sc.achievements.filter((i) => i.title), links: sc.links.filter((i) => i.label && i.url) } });
      const saved = await api<Extra>("/profiles/me/extra", { method: "PUT", body: ex });
      setEx({ ...emptyEx, ...saved });
      setDirty(false); setMsg("Profile saved.");
    } catch (e) { setMsg(e instanceof Error ? e.message : "Could not save. Check the highlighted fields and try again."); }
    setBusy(false);
  }

  const tabs = [{ id: "basics", title: "Basics" }, { id: "skills", title: "Skills & interests" }, ...SECTIONS.map((s) => ({ id: s.id, title: s.title }))];
  const sec = SECTIONS.find((s) => s.id === tab);
  const counts: Record<string, number> = { skills: core.skills.length, ...Object.fromEntries(SECTIONS.map((s) => [s.id, list(s).length])) };

  return (
    <div className="min-h-screen text-ink">
      <AppHeader />
      <datalist id="roles">{C.ROLE_SUGGESTIONS.map((r) => <option key={r} value={r} />)}</datalist>
      <datalist id="cities">{C.CITIES.map((r) => <option key={r} value={r} />)}</datalist>
      <main className="mx-auto max-w-6xl px-4 py-6">
        <div className="flex flex-wrap items-end justify-between gap-3">
          <div><h1 className="text-3xl font-semibold tracking-tight">Edit your profile</h1><p className="mt-1 text-sm text-muted">Choose from the lists or add your own. Everything here is optional except your name.</p></div>
          {core.id && <a href={`/profile/${core.id}`} className="rounded-lg border border-line px-4 py-2 text-xs font-semibold">View profile</a>}
        </div>
        <div className="mt-6 grid gap-5 lg:grid-cols-[260px_minmax(0,1fr)]">
          <aside className="space-y-4 lg:sticky lg:top-24 lg:h-fit">
            <div className="rounded-2xl border border-line bg-surface p-4">
              <div className="flex items-center gap-3"><Avatar id={core.id} name={core.display_name || "You"} size={52} /><div><b className="text-sm">{strength.level}</b><p className="text-xs text-muted">Profile strength {strength.score}%</p></div></div>
              <div className="mt-3 h-2 rounded-full bg-surface-2" role="progressbar" aria-valuenow={strength.score} aria-valuemin={0} aria-valuemax={100} aria-label="Profile strength"><div className="h-2 rounded-full bg-ink transition-all" style={{ width: `${strength.score}%` }} /></div>
              {strength.next.length > 0 && <p className="mt-3 text-xs text-soft"><b>Next:</b> {strength.next[0]}</p>}
              {!hasPhoto && <a href="/settings" className="mt-2 block text-xs font-semibold text-accent-ink underline">Upload a photo in Settings</a>}
            </div>
            <nav aria-label="Profile sections" className="rounded-2xl border border-line bg-surface p-2">
              {tabs.map((t) => <button key={t.id} onClick={() => setTab(t.id)} aria-current={tab === t.id} className={`mb-0.5 flex w-full items-center justify-between rounded-xl px-3 py-2.5 text-left text-sm ${tab === t.id ? "bg-surface-2 font-semibold" : "text-soft hover:bg-surface-2"}`}>{t.title}{counts[t.id] > 0 && <span className="text-xs text-muted">{counts[t.id]}</span>}</button>)}
            </nav>
          </aside>
          <section className="rounded-2xl border border-line bg-surface p-5 sm:p-7">
            {tab === "basics" && <div className="space-y-5">
              <h2 className="text-xl font-semibold">Basics</h2>
              <div className="grid gap-4 sm:grid-cols-2">
                <label className="text-xs font-medium text-soft">Full name *<input value={core.display_name} maxLength={80} onChange={(e) => setC("display_name", e.target.value)} className={input} /></label>
                <label className="text-xs font-medium text-soft">Pronouns<select value={ex.pronouns} onChange={(e) => setE("pronouns", e.target.value)} className={input}><option value="">Not shown</option>{C.PRONOUNS.map((p) => <option key={p}>{p}</option>)}</select></label>
                <label className="text-xs font-medium text-soft sm:col-span-2">Headline<input value={core.headline} maxLength={160} onChange={(e) => setC("headline", e.target.value)} placeholder="e.g. Product designer helping health startups. Open to collaborations" className={input} /><span className="mt-1 block text-right text-[11px] text-muted">{core.headline.length}/160</span></label>
                <label className="text-xs font-medium text-soft">I identify primarily as<select value={ex.identity_type} onChange={(e) => setE("identity_type", e.target.value)} className={input}><option value="">Choose</option>{C.IDENTITY_TYPES.map((p) => <option key={p}>{p}</option>)}</select></label>
                <label className="text-xs font-medium text-soft">Experience level<select value={ex.experience_stage} onChange={(e) => setE("experience_stage", e.target.value)} className={input}><option value="">Choose</option>{C.EXPERIENCE_STAGES.map((p) => <option key={p}>{p}</option>)}</select></label>
                <label className="text-xs font-medium text-soft">Current role<input value={core.role} maxLength={100} list="roles" onChange={(e) => setC("role", e.target.value)} placeholder="Pick a suggestion or type your own" className={input} /></label>
                <label className="text-xs font-medium text-soft">Location<input value={core.location} maxLength={120} list="cities" onChange={(e) => setC("location", e.target.value)} placeholder="City, country or Remote" className={input} /></label>
                <label className="text-xs font-medium text-soft">Primary industry<select value={core.industry} onChange={(e) => setC("industry", e.target.value)} className={input}><option value="">Choose</option>{C.INDUSTRIES.map((p) => <option key={p}>{p}</option>)}{core.industry && !C.INDUSTRIES.includes(core.industry) && <option>{core.industry}</option>}</select></label>
                <label className="text-xs font-medium text-soft">Website<input value={ex.website} maxLength={200} onChange={(e) => setE("website", e.target.value)} placeholder="yourname.com" className={input} /></label>
              </div>
              <ChipPicker label="Other industries you work in" hint="Up to 3." value={ex.secondary_industries} onChange={(v) => setE("secondary_industries", v)} options={C.INDUSTRIES} max={3} />
              <label className="block text-xs font-medium text-soft">About<textarea rows={6} value={core.about} maxLength={2000} onChange={(e) => setC("about", e.target.value)} placeholder="Who are you, what do you do, and what are you looking for? Mention your strengths and what you want to learn." className={input} /><span className="mt-1 block text-right text-[11px] text-muted">{core.about.length}/2000</span></label>
              <div><label className="text-xs font-medium text-soft">Availability</label><select value={sc.availability} onChange={(e) => { setSc((s) => ({ ...s, availability: e.target.value })); touch(); }} className={input}><option value="">Not specified</option>{C.AVAILABILITY.map((a) => <option key={a}>{a}</option>)}</select></div>
            </div>}

            {tab === "skills" && <div className="space-y-7">
              <h2 className="text-xl font-semibold">Skills & interests</h2>
              <ChipPicker label="Skills" hint="Add the skills you want to be found for. Start with your top five." value={core.skills} onChange={(v) => setC("skills", v)} groups={C.SKILL_GROUPS} max={30} />
              <ChipPicker label="Interests" hint="Topics you care about, inside or outside work." value={core.interests} onChange={(v) => setC("interests", v)} options={C.INTERESTS} max={30} />
              <fieldset><legend className="text-sm font-medium">What are you here for?</legend><div className="mt-2 grid gap-2 sm:grid-cols-2">{C.GOALS.map((g) => { const on = core.collaboration_goals.includes(g); return <label key={g} className={`flex cursor-pointer items-center gap-2 rounded-xl border px-3 py-2.5 text-sm ${on ? "border-ink bg-surface-2 font-semibold" : "border-line"}`}><input type="checkbox" checked={on} onChange={() => setC("collaboration_goals", on ? core.collaboration_goals.filter((x) => x !== g) : [...core.collaboration_goals, g])} className="h-4 w-4 accent-black" />{g}</label>; })}</div></fieldset>
              <div><h3 className="text-sm font-medium">Languages</h3><div className="mt-2 space-y-2">{ex.languages.map((l, i) => <div key={i} className="grid grid-cols-[1fr_1fr_auto] gap-2"><select aria-label="Language" value={l.name || ""} onChange={(e) => { const a = [...ex.languages]; a[i] = { ...l, name: e.target.value }; setE("languages", a); }} className="rounded-lg border border-line bg-surface px-2 py-2.5 text-sm"><option value="">Language</option>{C.LANGUAGES.map((x) => <option key={x}>{x}</option>)}{l.name && !C.LANGUAGES.includes(l.name) && <option>{l.name}</option>}</select><select aria-label="Level" value={l.level || ""} onChange={(e) => { const a = [...ex.languages]; a[i] = { ...l, level: e.target.value }; setE("languages", a); }} className="rounded-lg border border-line bg-surface px-2 py-2.5 text-sm"><option value="">Level</option>{C.LANGUAGE_LEVELS.map((x) => <option key={x}>{x}</option>)}</select><button type="button" onClick={() => setE("languages", ex.languages.filter((_, j) => j !== i))} aria-label="Remove language" className="px-2 text-muted hover:text-ink">×</button></div>)}</div>
                {ex.languages.length < 15 && <button type="button" onClick={() => setE("languages", [...ex.languages, { name: "", level: "" }])} className="mt-2 text-xs font-semibold text-accent-ink">+ Add a language</button>}</div>
            </div>}

            {sec && <div>
              <div className="flex flex-wrap items-start justify-between gap-3"><div><h2 className="text-xl font-semibold">{sec.title}</h2><p className="mt-1 max-w-xl text-sm text-muted">{sec.hint}</p></div><button onClick={() => setList(sec, [...list(sec), {}])} className="rounded-lg bg-accent-grad px-4 py-2.5 text-xs font-semibold text-white">+ Add {sec.title.toLowerCase().replace(/ s$/, "")}</button></div>
              <div className="mt-5 space-y-4">
                {list(sec).map((item, idx) => <div key={idx} className="rounded-xl border border-line bg-surface-2 p-4">
                  <div className="mb-3 flex items-center justify-between"><span className="text-sm font-semibold">{sec.summary(item) || `New entry`}</span>
                    <span className="flex gap-3 text-xs"><button type="button" disabled={idx === 0} onClick={() => { const a = [...list(sec)]; [a[idx - 1], a[idx]] = [a[idx], a[idx - 1]]; setList(sec, a); }} aria-label="Move up" className="text-muted disabled:opacity-30">↑</button><button type="button" disabled={idx === list(sec).length - 1} onClick={() => { const a = [...list(sec)]; [a[idx + 1], a[idx]] = [a[idx], a[idx + 1]]; setList(sec, a); }} aria-label="Move down" className="text-muted disabled:opacity-30">↓</button><button type="button" onClick={() => setList(sec, list(sec).filter((_, j) => j !== idx))} className="font-medium text-muted hover:text-ink">Remove</button></span></div>
                  <div className="grid gap-3 sm:grid-cols-2">{sec.fields.map((f) => <EntryField key={f.key} f={f} item={item} set={(k, v) => setList(sec, list(sec).map((x, j) => (j === idx ? { ...x, [k]: v } : x)))} />)}</div>
                </div>)}
                {list(sec).length === 0 && <p className="rounded-xl border border-dashed border-line p-8 text-center text-sm text-muted">Nothing here yet. Use the button above to add your first entry.</p>}
              </div>
            </div>}

            <div className="mt-8 flex flex-wrap items-center justify-between gap-3 border-t border-line pt-5">
              <span className="text-xs text-muted">{dirty ? "You have unsaved changes." : "You control what you share on your profile."}</span>
              <button onClick={save} disabled={busy} className="rounded-lg bg-accent-grad px-6 py-3 text-sm font-semibold text-white disabled:opacity-50">{busy ? "Saving…" : "Save profile"}</button>
            </div>
            {msg && <p role="status" className="mt-4 rounded-lg bg-surface-2 p-3 text-sm">{msg}</p>}
          </section>
        </div>
      </main>
    </div>
  );
}
