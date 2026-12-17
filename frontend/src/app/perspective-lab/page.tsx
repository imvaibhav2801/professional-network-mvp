"use client";
import { useState } from "react";
const API=(process.env.NEXT_PUBLIC_API_URL||"https://professional-network-mvp.onrender.com").replace(/\/$/,"");
type Lens={industry:string;perspective:string;practical_experiment:string};
type Person={expertise:string;why_they_help:string;question_to_ask:string};
type Result={mode:string;reframe:string;lenses:Lens[];people_to_meet:Person[];next_move:string};
export default function PerspectiveLab(){
 const [challenge,setChallenge]=useState("");
 const [field,setField]=useState("Any industry");
 const [result,setResult]=useState<Result|null>(null);
 const [loading,setLoading]=useState(false);
 const [error,setError]=useState("");
 async function explore(){
  const token=localStorage.getItem("crosslore_token");
  if(!token){setError("Please sign in first so the Lab can use your professional profile.");return;}
  if(challenge.trim().length<10){setError("Describe the challenge in at least 10 characters.");return;}
  setLoading(true);setError("");setResult(null);
  try{
   const response=await fetch(`${API}/api/v1/ai/perspective-lab`,{method:"POST",headers:{"Content-Type":"application/json",Authorization:`Bearer ${token}`},body:JSON.stringify({challenge:challenge.trim(),field})});
   const data=await response.json();
   if(!response.ok)throw new Error(data.detail||"The Perspective Lab couldn't complete this request.");
   setResult(data);
  }catch(e){setError(e instanceof Error?e.message:"Something went wrong. Please try again.");}
  finally{setLoading(false);}
 }
 return <main className="min-h-screen bg-[#f6f7f9] px-4 py-8 text-slate-800 sm:px-6">
  <div className="mx-auto max-w-5xl">
   <a href="/" className="text-2xl font-extrabold tracking-tight text-[#1b3152]">crosslore<span className="text-blue-500">.</span></a>
   <div className="mt-9 overflow-hidden rounded-3xl bg-gradient-to-br from-[#142b49] via-[#234875] to-[#3971a4] p-7 text-white sm:p-10">
    <div className="text-[10px] font-bold tracking-[.24em] text-blue-200">CROSSL ORE INTELLIGENCE / 04</div>
    <h1 className="mt-4 max-w-2xl text-3xl font-bold leading-tight sm:text-4xl">See your challenge through a different industry's eyes.</h1>
    <p className="mt-4 max-w-2xl text-sm leading-7 text-blue-100">Perspective Lab uses AI to bring together ideas from unrelated fields, suggest practical experiments and show you the kinds of people worth meeting.</p>
   </div>
   <section className="mt-6 rounded-2xl border border-slate-200 bg-white p-5 sm:p-7">
    <label className="block text-sm font-semibold">What problem or idea are you working on?</label>
    <textarea value={challenge} onChange={e=>setChallenge(e.target.value)} rows={4} maxLength={1200} placeholder="Example: How might we make public transport more reliable for people travelling short distances across a city?" className="mt-3 w-full rounded-xl border border-slate-200 bg-slate-50 p-4 text-sm leading-6 outline-none focus:border-blue-400"/>
    <div className="mt-4 flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
     <div><label className="block text-xs font-semibold text-slate-600">Any industry you'd like to explore?</label><select value={field} onChange={e=>setField(e.target.value)} className="mt-2 w-full rounded-lg border border-slate-200 bg-white px-3 py-2.5 text-sm sm:w-64"><option>Any industry</option><option>Healthcare</option><option>Education</option><option>Technology</option><option>Design</option><option>Finance</option><option>Climate and sustainability</option><option>Arts and culture</option><option>Public policy</option></select></div>
     <button onClick={explore} disabled={loading||challenge.trim().length<10} className="rounded-xl bg-[#294f83] px-6 py-3 text-sm font-semibold text-white disabled:cursor-not-allowed disabled:opacity-40">{loading?"Exploring perspectives…":"Explore perspectives →"}</button>
    </div>
    {error&&<p className="mt-4 rounded-lg bg-rose-50 p-3 text-sm text-rose-700">{error}</p>}
   </section>
   {result&&<div className="mt-7 space-y-6">
    <section className="rounded-2xl border border-blue-100 bg-blue-50 p-6"><div className="text-[10px] font-bold tracking-widest text-blue-700">A NEW WAY TO FRAME IT</div><p className="mt-3 text-lg font-semibold leading-8 text-slate-800">{result.reframe}</p></section>
    <section><div className="mb-4"><div className="text-[10px] font-bold tracking-widest text-slate-400">FOUR DIFFERENT LENSES</div><h2 className="mt-1 text-2xl font-bold">Borrow a perspective.</h2></div><div className="grid gap-4 md:grid-cols-2">{(result.lenses||[]).map((lens,i)=><article key={lens.industry+i} className="rounded-2xl border border-slate-200 bg-white p-5"><div className="text-xs font-bold text-blue-700">0{i+1} / {lens.industry}</div><p className="mt-3 text-sm leading-7 text-slate-700">{lens.perspective}</p><div className="mt-4 rounded-xl bg-slate-50 p-4"><div className="text-[10px] font-bold tracking-widest text-slate-400">TRY THIS EXPERIMENT</div><p className="mt-2 text-sm leading-6 text-slate-700">{lens.practical_experiment}</p></div></article>)}</div></section>
    <section><div className="text-[10px] font-bold tracking-widest text-slate-400">WHO COULD HELP YOU THINK DIFFERENTLY?</div><h2 className="mt-1 text-2xl font-bold">People worth meeting.</h2><div className="mt-4 grid gap-3 md:grid-cols-3">{(result.people_to_meet||[]).map((person,i)=><article key={person.expertise+i} className="rounded-2xl border border-slate-200 bg-white p-5"><div className="text-xl text-blue-700">✳</div><h3 className="mt-3 font-semibold">{person.expertise}</h3><p className="mt-2 text-sm leading-6 text-slate-600">{person.why_they_help}</p><p className="mt-4 border-t border-slate-100 pt-3 text-xs italic leading-6 text-slate-500">“{person.question_to_ask}”</p></article>)}</div></section>
    <section className="rounded-2xl bg-[#172f4e] p-6 text-white"><div className="text-[10px] font-bold tracking-widest text-blue-200">YOUR NEXT MOVE</div><p className="mt-3 text-lg font-semibold leading-7">{result.next_move}</p><a href="/ai-networking" className="mt-5 inline-flex rounded-lg bg-white px-4 py-2.5 text-xs font-bold text-[#172f4e]">Find people with AI Discovery →</a><span className="ml-3 text-[10px] text-blue-200">{result.mode==="gemini-ai"?"Generated with Gemini AI":"Guided framework"}</span></section>
   </div>}
   <div className="mt-8 flex flex-wrap gap-4 border-t border-slate-200 pt-5 text-xs text-slate-500"><a href="/">← Back to home</a><a href="/ai-networking">AI Discovery</a><a href="/ai-collaboration">AI Collaboration Studio</a></div>
  </div>
 </main>;
}
