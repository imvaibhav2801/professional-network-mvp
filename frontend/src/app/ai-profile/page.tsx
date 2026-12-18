"use client";

import Logo from "@/components/Logo";
import { useEffect, useState } from "react";

const API = (process.env.NEXT_PUBLIC_API_URL || "https://professional-network-mvp.onrender.com").replace(/\/$/, "");
type Profile = {
  id: number; display_name: string; headline: string; industry: string; role: string;
  location: string; skills: string[]; interests: string[]; collaboration_goals: string[]; about: string;
};
type Review = {
  mode: string; summary: string; strengths: string[]; improvements: string[];
  suggested_headline: string; suggested_about: string; suggested_skills: string[];
};
export default function AIProfilePage() {
  const [profile, setProfile] = useState<Profile | null>(null);
  const [review, setReview] = useState<Review | null>(null);
  const [busy, setBusy] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  useEffect(() => {
    const token = localStorage.getItem("crosslore_token");
    if (!token) { setError("Please sign in to review your profile."); return; }
    fetch(API + "/api/v1/profiles/me", { headers: { Authorization: "Bearer " + token } })
      .then(async r => { const d = await r.json(); if (!r.ok) throw new Error(d.detail || "Could not load profile."); setProfile(d); })
      .catch(e => setError(e instanceof Error ? e.message : "Could not load profile."));
  }, []);

  async function analyse() {
    setBusy(true); setError(""); setNotice(""); setReview(null);
    try {
      const token = localStorage.getItem("crosslore_token");
      const r = await fetch(API + "/api/v1/ai/profile-review", { method: "POST", headers: { Authorization: "Bearer " + token } });
      const d = await r.json();
      if (!r.ok) throw new Error(d.detail || "Profile review failed.");
      setReview(d);
    } catch (e) { setError(e instanceof Error ? e.message : "Profile review failed."); }
    finally { setBusy(false); }
  }

  async function applySuggestions() {
    if (!profile || !review) return;
    setSaving(true); setError(""); setNotice("");
    try {
      const token = localStorage.getItem("crosslore_token");
      const updated = { ...profile, headline: review.suggested_headline, about: review.suggested_about, skills: [...new Set([...(profile.skills || []), ...(review.suggested_skills || [])])] };
      const r = await fetch(API + "/api/v1/profiles/me", { method: "PUT", headers: { "Content-Type": "application/json", Authorization: "Bearer " + token }, body: JSON.stringify(updated) });
      const d = await r.json();
      if (!r.ok) throw new Error(d.detail || "Could not save suggestions.");
      setProfile(d); setNotice("Your profile has been updated with the suggestions you approved.");
    } catch (e) { setError(e instanceof Error ? e.message : "Could not save suggestions."); }
    finally { setSaving(false); }
  }

  return <main className="min-h-screen bg-transparent px-5 py-9 text-ink"><div className="mx-auto max-w-4xl">
    <Logo/>
    <section className="mt-9 rounded-3xl bg-accent-grad p-8 text-white"><h1 className="mt-3 text-3xl font-bold">Make your profile more meaningful.</h1><p className="mt-3 max-w-2xl text-sm leading-6 text-blue-100">Get practical feedback on how clearly your profile communicates your expertise, interests and the connections you want to make. Nothing changes until you approve it.</p><button onClick={analyse} disabled={busy || !profile} className="mt-6 rounded-xl bg-surface px-5 py-3 text-sm font-bold text-ink disabled:opacity-60">{busy ? "Reviewing your profile…" : "Review my profile"}</button></section>
    {error && <p role="alert" className="mt-5 rounded-xl bg-rose-50 p-4 text-sm text-rose-700">{error}</p>}
    {notice && <p className="mt-5 rounded-xl bg-emerald-50 p-4 text-sm text-emerald-800">{notice}</p>}
    {profile && <section className="mt-6 rounded-2xl border border-line bg-surface p-6"><h2 className="mt-2 text-xl font-bold">{profile.display_name}</h2><p className="mt-1 text-sm text-soft">{profile.headline || "No headline added yet"}</p><p className="mt-3 text-sm leading-6 text-muted">{profile.about || "No About section added yet."}</p><p className="mt-3 text-xs text-muted">Skills: {(profile.skills || []).join(", ") || "Not added"}</p></section>}
    {review && <div className="mt-6 space-y-5">
      <section className="rounded-2xl border border-line bg-surface p-6"><div className="flex flex-wrap items-center justify-between gap-2"><h2 className="text-lg font-bold">Your profile review</h2><span className="rounded-full bg-chip px-3 py-1 text-xs font-semibold text-accent-ink">{review.mode === "gemini-ai" ? "Gemini AI review" : "Profile review"}</span></div><p className="mt-3 text-sm leading-6 text-soft">{review.summary}</p><div className="mt-5 grid gap-5 md:grid-cols-2"><div><h3 className="font-semibold text-emerald-800">What's working</h3><ul className="mt-2 list-disc space-y-2 pl-5 text-sm text-soft">{(review.strengths || []).map((x,i)=><li key={i}>{x}</li>)}</ul></div><div><h3 className="font-semibold text-amber-200">Opportunities to improve</h3><ul className="mt-2 list-disc space-y-2 pl-5 text-sm text-soft">{(review.improvements || []).map((x,i)=><li key={i}>{x}</li>)}</ul></div></div></section>
      <section className="rounded-2xl border border-line bg-surface p-6"><h3 className="font-bold">Suggested headline</h3><p className="mt-2 rounded-xl bg-surface-2 p-4 text-sm">{review.suggested_headline}</p><h3 className="mt-5 font-bold">Suggested About section</h3><p className="mt-2 whitespace-pre-wrap rounded-xl bg-surface-2 p-4 text-sm leading-6">{review.suggested_about}</p><h3 className="mt-5 font-bold">Skills to highlight</h3><div className="mt-2 flex flex-wrap gap-2">{(review.suggested_skills || []).map((skill,i)=><span key={i} className="rounded-full border border-line px-3 py-1.5 text-xs text-soft">{skill}</span>)}{!review.suggested_skills?.length && <span className="text-sm text-muted">No additional skills suggested.</span>}</div><button onClick={applySuggestions} disabled={saving} className="mt-6 rounded-xl bg-accent-grad px-5 py-3 text-sm font-semibold text-white disabled:opacity-60">{saving ? "Saving…" : "Apply suggestions to my profile"}</button><p className="mt-2 text-xs text-muted">Review the suggestions above before applying. Your existing profile details are retained.</p></section>
    </div>}
    <a href="/ai-networking" className="mt-7 inline-block text-sm font-semibold text-accent-ink">← Back to AI Discovery</a>
  </div></main>;
}
