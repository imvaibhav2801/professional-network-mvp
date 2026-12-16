"use client";

import { FormEvent, useEffect, useState } from "react";
import { useRouter } from "next/navigation";

const API = (process.env.NEXT_PUBLIC_API_URL || "https://professional-network-mvp.onrender.com").replace(/\/$/, "");
const industries = ["Technology", "Education", "Healthcare", "Finance", "Business", "Design", "Research", "Media & Communication", "Science", "Engineering", "Law & Policy", "Social Impact", "Other"];
const goals = ["Meet professionals", "Find a mentor", "Offer mentorship", "Learn a new skill", "Find collaborators", "Share knowledge", "Explore partnerships", "Build a community"];

export default function OnboardingPage() {
  const router = useRouter();
  const [name, setName] = useState("");
  const [headline, setHeadline] = useState("");
  const [industry, setIndustry] = useState("");
  const [role, setRole] = useState("");
  const [location, setLocation] = useState("");
  const [skills, setSkills] = useState("");
  const [interests, setInterests] = useState("");
  const [selectedGoals, setSelectedGoals] = useState<string[]>([]);
  const [about, setAbout] = useState("");
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    const token = localStorage.getItem("crosslore_token");
    if (!token) { router.replace("/login"); return; }
    fetch(`${API}/api/v1/profiles/me`, { headers: { Authorization: `Bearer ${token}` } })
      .then(async response => response.ok ? response.json() : null)
      .then(profile => {
        if (!profile) return;
        setName(profile.display_name || "");
        setHeadline(profile.headline || "");
        setIndustry(profile.industry || "");
        setRole(profile.role || "");
        setLocation(profile.location || "");
        setSkills((profile.skills || []).join(", "));
        setInterests((profile.interests || []).join(", "));
        setSelectedGoals(profile.collaboration_goals || []);
        setAbout(profile.about || "");
      }).catch(() => setMessage("We couldn't load your saved profile. You can still complete it below."));
  }, [router]);

  function toggleGoal(goal: string) {
    setSelectedGoals(current => current.includes(goal) ? current.filter(item => item !== goal) : [...current, goal]);
  }

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const token = localStorage.getItem("crosslore_token");
    if (!token) { router.replace("/login"); return; }
    setBusy(true); setMessage("");
    const split = (value: string) => [...new Set(value.split(",").map(item => item.trim()).filter(Boolean))];
    try {
      const response = await fetch(`${API}/api/v1/profiles/me`, {
        method: "PUT",
        headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
        body: JSON.stringify({ display_name: name, headline, industry, role, location, skills: split(skills), interests: split(interests), collaboration_goals: selectedGoals, about })
      });
      const data = await response.json();
      if (!response.ok) throw new Error(typeof data.detail === "string" ? data.detail : "Please check your details and try again.");
      router.push("/");
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Unable to save your profile right now.");
    } finally { setBusy(false); }
  }

  return (
    <main className="min-h-screen bg-[#f6f7f9] px-5 py-10 text-slate-800">
      <div className="mx-auto max-w-3xl">
        <a href="/" className="text-2xl font-extrabold tracking-tight text-[#1b3152]">crosslore<span className="text-blue-500">.</span></a>
        <div className="mt-8 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm md:p-9">
          <p className="text-xs font-bold tracking-[.18em] text-blue-700">LET'S GET TO KNOW YOU</p>
          <h1 className="mt-2 text-3xl font-bold tracking-tight">Build your professional profile</h1>
          <p className="mt-2 text-sm leading-6 text-slate-500">Tell the community what you do, what you're curious about and the connections you're hoping to make. You can update this any time.</p>
          <form onSubmit={submit} className="mt-8 space-y-6">
            <div className="grid gap-5 md:grid-cols-2">
              <label className="text-sm font-medium">Full name *<input required minLength={2} maxLength={80} value={name} onChange={e=>setName(e.target.value)} placeholder="Your name" className="mt-2 w-full rounded-lg border border-slate-200 px-3 py-3 outline-none focus:border-blue-400"/></label>
              <label className="text-sm font-medium">Current role *<input required maxLength={100} value={role} onChange={e=>setRole(e.target.value)} placeholder="e.g. Student, Founder, Researcher" className="mt-2 w-full rounded-lg border border-slate-200 px-3 py-3 outline-none focus:border-blue-400"/></label>
            </div>
            <label className="block text-sm font-medium">Professional headline<input maxLength={160} value={headline} onChange={e=>setHeadline(e.target.value)} placeholder="A short line about what you do or aspire to do" className="mt-2 w-full rounded-lg border border-slate-200 px-3 py-3 outline-none focus:border-blue-400"/></label>
            <div className="grid gap-5 md:grid-cols-2">
              <label className="text-sm font-medium">Industry *<select required value={industry} onChange={e=>setIndustry(e.target.value)} className="mt-2 w-full rounded-lg border border-slate-200 bg-white px-3 py-3"><option value="">Choose your industry</option>{industries.map(item=><option key={item}>{item}</option>)}</select></label>
              <label className="text-sm font-medium">Location<input maxLength={120} value={location} onChange={e=>setLocation(e.target.value)} placeholder="City, Country" className="mt-2 w-full rounded-lg border border-slate-200 px-3 py-3 outline-none focus:border-blue-400"/></label>
            </div>
            <label className="block text-sm font-medium">Skills and expertise <span className="font-normal text-slate-400">(comma separated)</span><input value={skills} onChange={e=>setSkills(e.target.value)} placeholder="e.g. Python, Product strategy, Research" className="mt-2 w-full rounded-lg border border-slate-200 px-3 py-3 outline-none focus:border-blue-400"/></label>
            <label className="block text-sm font-medium">Interests <span className="font-normal text-slate-400">(comma separated)</span><input value={interests} onChange={e=>setInterests(e.target.value)} placeholder="e.g. Climate, AI, Public policy, Design" className="mt-2 w-full rounded-lg border border-slate-200 px-3 py-3 outline-none focus:border-blue-400"/></label>
            <fieldset><legend className="text-sm font-medium">What would you like to do on Crosslore?</legend><p className="mt-1 text-xs text-slate-500">Choose all that apply.</p><div className="mt-3 flex flex-wrap gap-2">{goals.map(goal=><button key={goal} type="button" onClick={()=>toggleGoal(goal)} className={`rounded-full border px-3 py-2 text-xs font-medium transition ${selectedGoals.includes(goal)?"border-blue-700 bg-blue-50 text-blue-800":"border-slate-200 text-slate-600 hover:border-slate-400"}`}>{selectedGoals.includes(goal)?"✓ ":""}{goal}</button>)}</div></fieldset>
            <label className="block text-sm font-medium">A little about you<textarea maxLength={2000} rows={4} value={about} onChange={e=>setAbout(e.target.value)} placeholder="Share your background, what you're exploring, or the kind of perspective you bring..." className="mt-2 w-full rounded-lg border border-slate-200 px-3 py-3 outline-none focus:border-blue-400"/></label>
            {message && <p role="alert" className="rounded-lg bg-rose-50 p-3 text-sm text-rose-700">{message}</p>}
            <div className="flex flex-col-reverse justify-between gap-3 border-t border-slate-100 pt-5 sm:flex-row sm:items-center"><span className="text-xs text-slate-400">Fields marked * are required.</span><button disabled={busy} className="rounded-lg bg-[#294f83] px-6 py-3 text-sm font-semibold text-white disabled:opacity-50">{busy?"Saving profile…":"Save and continue →"}</button></div>
          </form>
        </div>
      </div>
    </main>
  );
}
