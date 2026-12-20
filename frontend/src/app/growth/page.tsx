"use client";

import { useCallback, useEffect, useState } from "react";
import { api, getToken } from "@/lib/api";
import AppHeader from "@/components/AppHeader";

type Match = { reason: string; event?: { id:number; title:string; description:string; topic:string; location:string; starts_at:string }; opportunity?: { id:number; title:string; category:string; type:string; organizer:string; description:string; location:string; deadline:string; apply_url:string; verified:boolean } };
type Growth = {
  mode:string; summary:string; weekly_focus:string;
  skill_actions:{skill:string;current_signal:string;next_step:string;practice_task:string;timeframe:string;priority:string}[];
  interest_paths:{interest:string;exploration:string;proof_of_progress:string}[];
  event_matches:Match[]; opportunity_matches:Match[]; message?:string;
};

export default function GrowthPage() {
  const [data,setData]=useState<Growth|null>(null);
  const [loading,setLoading]=useState(false);
  const [error,setError]=useState("");
  const [signedIn,setSignedIn]=useState(false);
  const refresh=useCallback(async()=>{
    setLoading(true);setError("");
    try { const result=await api<Growth>("/ai/growth-recommendations",{method:"POST",body:{refresh_context:true}});setData(result); }
    catch(e){setError(e instanceof Error?e.message:"Could not load your recommendations.");}
    finally{setLoading(false);}
  },[]);
  useEffect(()=>{const active=!!getToken();setSignedIn(active);if(active)void refresh();},[refresh]);

  return <main className="min-h-screen px-4 py-10 text-ink sm:px-6"><AppHeader/>
    <div className="mx-auto max-w-6xl">
      <a href="/" className="text-sm text-muted hover:text-ink">← Crosslore</a>
      <section className="mt-7 overflow-hidden rounded-3xl bg-accent-grad p-7 text-white sm:p-10">
        <p className="text-xs font-bold uppercase tracking-[.2em] text-blue-100">Crosslore intelligence</p>
        <h1 className="mt-3 text-3xl font-semibold sm:text-4xl">Your Growth Compass</h1>
        <p className="mt-3 max-w-2xl text-sm leading-6 text-blue-100">Personalised next steps for the skills and interests on your profile, connected to events, competitions and opportunities listed on Crosslore.</p>
        <div className="mt-6 flex flex-wrap items-center gap-3">
          <button onClick={()=>void refresh()} disabled={loading||!signedIn} className="rounded-xl bg-white px-5 py-3 text-sm font-semibold text-slate-900 disabled:opacity-60">{loading?"Refreshing your plan…":"Refresh recommendations ↻"}</button>
          <a href="/profile/me" className="rounded-xl border border-white/40 px-5 py-3 text-sm font-semibold text-white">Update my profile ↗</a>
        </div>
      </section>
      {!signedIn&&<div className="mt-6 rounded-2xl border border-line bg-surface p-6"><h2 className="font-semibold">Sign in to personalise your plan</h2><p className="mt-2 text-sm text-muted">Crosslore uses the skills and interests saved on your profile to generate recommendations.</p><a href="/login?mode=login&next=%2Fgrowth" className="mt-4 inline-flex rounded-lg bg-black px-4 py-2.5 text-sm font-semibold text-white">Sign in</a></div>}
      {error&&<div className="mt-6 rounded-xl border border-amber-300 bg-amber-50 p-4 text-sm text-amber-900">{error}</div>}
      {loading&&!data&&<div className="mt-6 rounded-2xl border border-line bg-surface p-8 text-sm text-muted">Reading your profile and matching it with current Crosslore listings…</div>}
      {data&&<div className="mt-7 space-y-6">
        <section className="rounded-2xl border border-line bg-surface p-6"><div className="flex flex-wrap items-center justify-between gap-3"><h2 className="text-xl font-semibold">Your personalised direction</h2><span className="rounded-full bg-surface-2 px-3 py-1 text-xs font-semibold">{data.mode==="gemini-ai"?"AI-generated":"Profile-based"}</span></div><p className="mt-3 text-sm leading-7 text-muted">{data.summary}</p><p className="mt-4 rounded-xl bg-surface-2 p-4 text-sm"><b>This week:</b> {data.weekly_focus}</p></section>
        <section><div className="mb-3"><h2 className="text-xl font-semibold">Skills to strengthen</h2><p className="mt-1 text-sm text-muted">Practical actions based on what you have listed, not assumptions about your ability.</p></div><div className="grid gap-3 md:grid-cols-2">{data.skill_actions?.map((x,i)=><article key={i} className="rounded-2xl border border-line bg-surface p-5"><div className="flex items-start justify-between gap-3"><h3 className="font-semibold">{x.skill}</h3><span className="rounded-full bg-surface-2 px-2.5 py-1 text-xs text-muted">{x.priority||"Suggested"}</span></div><p className="mt-2 text-xs text-muted">{x.current_signal}</p><p className="mt-4 text-sm"><b>Next step:</b> {x.next_step}</p><p className="mt-2 text-sm text-muted"><b>Try:</b> {x.practice_task}</p><p className="mt-3 text-xs font-semibold text-accent-ink">{x.timeframe}</p></article>)}</div></section>
        <section><h2 className="text-xl font-semibold">Explore your interests</h2><div className="mt-3 grid gap-3 md:grid-cols-3">{data.interest_paths?.map((x,i)=><article key={i} className="rounded-2xl border border-line bg-surface p-5"><h3 className="font-semibold">{x.interest}</h3><p className="mt-2 text-sm leading-6 text-muted">{x.exploration}</p><p className="mt-3 text-xs"><b>Progress looks like:</b> {x.proof_of_progress}</p></article>)}</div></section>
        <section><div className="mb-3"><h2 className="text-xl font-semibold">Events & competitions for you</h2><p className="mt-1 text-sm text-muted">Matches come from listings currently published on Crosslore.</p></div>{data.event_matches?.length?<div className="grid gap-3 md:grid-cols-2">{data.event_matches.map((m,i)=>m.event&&<article key={m.event.id} className="rounded-2xl border border-line bg-surface p-5"><p className="text-xs font-semibold uppercase tracking-wide text-muted">{m.event.topic||"Event"} · {m.event.location||"Location not specified"}</p><h3 className="mt-2 font-semibold">{m.event.title}</h3><p className="mt-2 text-sm text-muted">{m.reason}</p>{m.event.starts_at&&<p className="mt-3 text-xs text-muted">Listed date: {m.event.starts_at}</p>}<a href="/hub" className="mt-4 inline-flex text-sm font-semibold text-accent-ink">Explore events ↗</a></article>)}</div>:<div className="rounded-2xl border border-dashed border-line p-5 text-sm text-muted">No directly matching events are listed right now. Check the opportunities area again as new listings are added.</div>}</section>
        <section><h2 className="text-xl font-semibold">Relevant opportunities & competitions</h2>{data.opportunity_matches?.length?<div className="mt-3 grid gap-3 md:grid-cols-2">{data.opportunity_matches.map((m,i)=>m.opportunity&&<article key={m.opportunity.id} className="rounded-2xl border border-line bg-surface p-5"><div className="flex flex-wrap gap-2 text-xs text-muted"><span>{m.opportunity.category}</span><span>·</span><span>{m.opportunity.type}</span>{m.opportunity.verified&&<span className="font-semibold text-emerald-700">Verified listing</span>}</div><h3 className="mt-2 font-semibold">{m.opportunity.title}</h3><p className="mt-2 text-sm text-muted">{m.reason}</p>{m.opportunity.deadline&&<p className="mt-3 text-xs text-muted">Deadline: {m.opportunity.deadline}</p>}<a href={m.opportunity.apply_url} target="_blank" rel="noreferrer" className="mt-4 inline-flex text-sm font-semibold text-accent-ink">View listing / apply ↗</a></article>)}</div>:<div className="mt-3 rounded-2xl border border-dashed border-line p-5 text-sm text-muted">No close matches among current listings. Browse all opportunities to discover more.</div>}</section>
        {data.message&&<p className="text-xs leading-5 text-muted">{data.message}</p>}
        <p className="text-xs leading-5 text-muted">Recommendations are guidance, not a judgement of your ability. Check event eligibility, dates and application details on the original listing before acting.</p>
      </div>}
    </div>
  </main>;
}
