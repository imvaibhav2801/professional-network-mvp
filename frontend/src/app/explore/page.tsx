"use client";
import AppHeader from "@/components/AppHeader";
import { useMemo, useState } from "react";

const API=(process.env.NEXT_PUBLIC_API_URL||"https://professional-network-mvp.onrender.com").replace(/\/$/,"");
const kinds=[["people","People"],["projects","Projects"],["opportunities","Opportunities"],["gigs","Services & gigs"],["agencies","Agencies"],["institutions","Institutions"],["courses","Courses"],["communities","Communities"]] as const;
type Kind=typeof kinds[number][0];
type Result={kind:Kind;id:number;title:string;subtitle:string;description:string;score:number;matched_terms:string[];reason:string;href:string;verified:boolean|null};
const examples=["Find a designer who understands fintech and can collaborate on an app","I want to learn public speaking and find workshops","Find agencies that build websites for early-stage businesses","Find hackathons and competitions related to AI"];

export default function ExplorePage(){
 const [query,setQuery]=useState("");
 const [selected,setSelected]=useState<Kind[]>(kinds.map(x=>x[0]));
 const [results,setResults]=useState<Result[]>([]);
 const [mode,setMode]=useState("");
 const [notice,setNotice]=useState("");
 const [busy,setBusy]=useState(false);
 const [searched,setSearched]=useState(false);
 const [filter,setFilter]=useState<Kind|"all">("all");
 const visible=useMemo(()=>filter==="all"?results:results.filter(x=>x.kind===filter),[results,filter]);
 async function search(e?:React.FormEvent){
  e?.preventDefault(); if(query.trim().length<3){setNotice("Describe what you want to find in at least 3 characters.");return;}
  const token=localStorage.getItem("crosslore_token");if(!token){setNotice("Sign in to use Crosslore's unified discovery.");return;}
  setBusy(true);setNotice("");
  try{const r=await fetch(API+"/api/v1/ai/explore",{method:"POST",headers:{"Content-Type":"application/json",Authorization:"Bearer "+token},body:JSON.stringify({query:query.trim(),kinds:selected,limit:60})});const d=await r.json();if(!r.ok)throw new Error(d.detail||"Discovery could not complete.");setResults(d.results||[]);setMode(d.mode||"");setSearched(true);setFilter("all");if(!(d.results||[]).length)setNotice("No close matches yet. Try adding a specific skill, industry, role or outcome.");}
  catch(e){setNotice(e instanceof Error?e.message:"Something went wrong.");}finally{setBusy(false);}
 }
 function toggle(kind:Kind){setSelected(v=>v.includes(kind)?v.filter(x=>x!==kind):[...v,kind]);}
 const label=(kind:Kind)=>kinds.find(x=>x[0]===kind)?.[1]||kind;
 return <main className="min-h-screen bg-transparent text-ink"><AppHeader/><div className="mx-auto max-w-6xl px-4 py-8 sm:px-6">
  <div className="flex flex-wrap items-center justify-between gap-3"><div><p className="text-xs font-bold uppercase tracking-[.18em] text-muted">Crosslore discovery</p><h1 className="mt-2 text-3xl font-semibold tracking-tight sm:text-4xl">One search. A whole ecosystem.</h1><p className="mt-3 max-w-2xl text-sm leading-6 text-muted">Describe the person, project, opportunity, service, organisation or learning experience you need. Discover beyond job titles and industry boundaries.</p></div><a href="/ai-networking" className="rounded-xl border border-line bg-surface px-4 py-2.5 text-sm font-semibold">People matchmaker ↗</a></div>
  <form onSubmit={search} className="mt-7 rounded-3xl border border-line bg-surface p-5 shadow-sm sm:p-7"><label className="text-sm font-semibold" htmlFor="crosslore-query">What are you trying to find or achieve?</label><textarea id="crosslore-query" value={query} onChange={e=>setQuery(e.target.value)} rows={3} maxLength={500} placeholder="e.g. I need a product designer to collaborate with a developer on an accessible learning app…" className="mt-3 w-full resize-y rounded-2xl border border-line bg-surface-2 px-4 py-4 text-sm outline-none focus:ring-2 focus:ring-accent/40"/><div className="mt-3 flex flex-wrap gap-2">{examples.map(x=><button type="button" key={x} onClick={()=>setQuery(x)} className="rounded-full border border-line px-3 py-1.5 text-xs text-muted hover:bg-surface-2">{x}</button>)}</div><div className="mt-5"><p className="text-xs font-semibold text-muted">SEARCH ACROSS</p><div className="mt-2 flex flex-wrap gap-2">{kinds.map(([kind,name])=><label key={kind} className={"flex cursor-pointer items-center gap-2 rounded-full border px-3 py-2 text-xs "+(selected.includes(kind)?"border-accent bg-chip text-ink":"border-line text-muted")}><input type="checkbox" checked={selected.includes(kind)} onChange={()=>toggle(kind)} className="accent-current"/>{name}</label>)}</div></div><div className="mt-5 flex flex-wrap items-center justify-between gap-3"><p className="text-xs text-muted">Results are ranked by relevant profile and listing details. Blocked members are excluded.</p><button disabled={busy||selected.length===0} className="rounded-xl bg-accent-grad px-6 py-3 text-sm font-semibold text-white disabled:opacity-50">{busy?"Searching across Crosslore…":"Discover matches"}</button></div></form>
  {notice&&<div className="mt-4 rounded-xl bg-surface-2 px-4 py-3 text-sm text-muted">{notice}</div>}
  {searched&&<section className="mt-8"><div className="flex flex-wrap items-end justify-between gap-3"><div><h2 className="text-xl font-semibold">{results.length} potential matches</h2><p className="mt-1 text-xs text-muted">{mode==="gemini-expanded"?"AI-assisted keyword expansion with explainable matching":"Explainable profile and listing relevance"}</p></div><select value={filter} onChange={e=>setFilter(e.target.value as Kind|"all")} className="rounded-lg border border-line bg-surface px-3 py-2 text-sm"><option value="all">All categories</option>{kinds.map(([k,n])=><option key={k} value={k}>{n}</option>)}</select></div><div className="mt-4 grid gap-3 md:grid-cols-2">{visible.map((item,i)=><article key={item.kind+"-"+item.id} className="rounded-2xl border border-line bg-surface p-5"><div className="flex items-start justify-between gap-3"><div className="min-w-0"><span className="text-[10px] font-bold uppercase tracking-wider text-muted">{label(item.kind)}{item.verified===true?" · Verified":item.verified===false?" · Community listing":""}</span><h3 className="mt-1 text-[1rem] font-semibold">{item.title}</h3><p className="mt-1 text-xs text-muted">{item.subtitle}</p></div><span className="shrink-0 rounded-full bg-chip px-3 py-1 text-xs font-bold text-accent-ink">{item.score}%</span></div><p className="mt-3 text-sm leading-6 text-soft">{item.description||item.reason}</p><p className="mt-3 text-xs text-muted">{item.reason}</p><div className="mt-3 flex flex-wrap gap-1.5">{item.matched_terms.map(term=><span key={term} className="rounded-full bg-surface-2 px-2 py-1 text-[10px] text-muted">{term}</span>)}</div><a href={item.href} className="mt-4 inline-flex rounded-lg bg-accent-grad px-4 py-2 text-xs font-semibold text-white">Explore {label(item.kind).toLowerCase()} ↗</a></article>)}</div>{visible.length===0&&<p className="mt-6 rounded-xl border border-dashed border-line p-8 text-center text-sm text-muted">No results in this category. Try another category or broaden your search.</p>}</section>}
 </div></main>;
}
