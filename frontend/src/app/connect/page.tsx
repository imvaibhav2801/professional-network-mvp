"use client";

import { FormEvent, useEffect, useMemo, useState } from "react";

const API = (process.env.NEXT_PUBLIC_API_URL || "https://professional-network-mvp.onrender.com").replace(/\/$/, "");
type Person = { id:number; user_id:number; display_name:string; headline?:string; industry?:string; role?:string; location?:string; skills:string[]; interests:string[]; about?:string };
type Listing = { id:number; title:string; description:string; skills_needed:string[]; status:string };

const categories = ["Everyone","Freelancers","Creators & artists","Professionals","Local providers","Businesses"];
const examples = ["Build a website for my business","Find a photographer nearby","Hire a video editor","Find a singer for an event","Find a business partner","Find a maths tutor"];

function words(value:string){ return value.toLowerCase().replace(/[^a-z0-9+#.\s-]/g," ").split(/\s+/).filter(x=>x.length>2); }
function scorePerson(p:Person, query:string){
  const terms=words(query);
  const hay=[p.display_name,p.headline,p.industry,p.role,p.location,...(p.skills||[]),...(p.interests||[]),p.about].join(" ").toLowerCase();
  const hits=terms.filter(t=>hay.includes(t));
  return {score:terms.length?Math.round(hits.length/terms.length*100):0,hits};
}

export default function ConnectPage(){
  const [query,setQuery]=useState("");
  const [location,setLocation]=useState("");
  const [category,setCategory]=useState("Everyone");
  const [people,setPeople]=useState<Person[]>([]);
  const [listings,setListings]=useState<Listing[]>([]);
  const [loading,setLoading]=useState(true);
  const [error,setError]=useState("");
  const [searched,setSearched]=useState(false);
  const [showRequirement,setShowRequirement]=useState(false);
  const [title,setTitle]=useState("");
  const [description,setDescription]=useState("");
  const [skills,setSkills]=useState("");
  const [saving,setSaving]=useState(false);
  const [notice,setNotice]=useState("");

  async function load(){
    setLoading(true); setError("");
    try{
      const [p,l]=await Promise.all([
        fetch(`${API}/api/v1/profiles/?limit=100`),
        fetch(`${API}/api/v1/next/showcase`)
      ]);
      if(!p.ok) throw new Error("People discovery is temporarily unavailable.");
      const pd=await p.json(); setPeople(Array.isArray(pd)?pd:[]);
      const ld=l.ok?await l.json():[]; setListings(Array.isArray(ld)?ld:[]);
    }catch(e){setError(e instanceof Error?e.message:"Could not load Connect.");}
    finally{setLoading(false);}
  }
  useEffect(()=>{load();},[]);

  const results=useMemo(()=>{
    const q=words(query);
    return people.map(p=>({...p,...scorePerson(p,query)}))
      .filter(p=>!location.trim()||((p.location||"").toLowerCase().includes(location.trim().toLowerCase())))
      .filter(p=>{
        if(category==="Everyone") return true;
        const text=[p.role,p.headline,p.industry,...(p.skills||[])].join(" ").toLowerCase();
        if(category==="Freelancers") return /freelanc|independent|contract/.test(text);
        if(category==="Creators & artists") return /creator|artist|music|singer|film|photo|design|writer|perform/.test(text);
        if(category==="Local providers") return !!p.location;
        if(category==="Businesses") return /business|founder|owner|agency|company/.test(text);
        return true;
      })
      .filter(p=>!q.length||p.score>0)
      .sort((a,b)=>b.score-a.score);
  },[people,query,location,category]);

  async function postRequirement(e:FormEvent){
    e.preventDefault();
    const token=localStorage.getItem("crosslore_token");
    if(!token){setNotice("Sign in to publish a requirement.");return;}
    setSaving(true);setNotice("");
    try{
      const r=await fetch(`${API}/api/v1/next/workspace/projects`,{method:"POST",headers:{"Content-Type":"application/json",Authorization:`Bearer ${token}`},body:JSON.stringify({title,description,skills_needed:skills.split(",").map(x=>x.trim()).filter(Boolean)})});
      const d=await r.json(); if(!r.ok) throw new Error(d.detail||"Could not publish your requirement.");
      setListings(v=>[{...d},...v]);setTitle("");setDescription("");setSkills("");setShowRequirement(false);setNotice("Your requirement has been published to the Crosslore project board.");
    }catch(e){setNotice(e instanceof Error?e.message:"Could not publish requirement.");}
    finally{setSaving(false);}
  }

  return <main className="min-h-screen bg-[#f5f7fa] text-[#1c2939]">
    <header className="sticky top-0 z-30 border-b border-[#e3e8ef] bg-white/95 backdrop-blur"><div className="mx-auto flex h-[68px] max-w-6xl items-center justify-between px-5">
      <a href="/" className="text-[26px] font-bold tracking-[-1.7px] text-[#183653]">crosslore<span className="text-[#6d91b8]">.</span></a>
      <nav className="flex items-center gap-5 text-sm text-[#647386]"><a href="/" className="hover:text-[#183653]">Home</a><a href="/discover" className="hover:text-[#183653]">Discover</a><a href="/collaboration" className="hover:text-[#183653]">Collaborate</a><a href="/messages" className="hover:text-[#183653]">Messages</a></nav>
    </div></header>
    <div className="mx-auto max-w-6xl px-5 py-9">
      <div className="mb-7"><p className="text-[11px] font-bold uppercase tracking-[.18em] text-[#6784a2]">CROSSL ORE CONNECT</p><h1 className="mt-2 text-3xl font-semibold tracking-tight sm:text-4xl">Who do you need?</h1><p className="mt-2 max-w-2xl text-sm leading-6 text-[#738195]">Describe what you're trying to do. Discover people with the skills, experience and perspective to help — nearby or anywhere.</p></div>
      <section className="rounded-3xl border border-[#e1e7ee] bg-white p-5 shadow-[0_8px_30px_rgba(30,55,80,.04)] sm:p-7">
        <label className="mb-2 block text-sm font-semibold">Describe what you're looking for</label>
        <textarea value={query} onChange={e=>setQuery(e.target.value)} rows={3} placeholder="e.g. I need someone to build an e-commerce website for my clothing business..." className="w-full resize-y rounded-2xl border border-[#dfe6ee] bg-[#fbfcfd] p-4 text-sm leading-6 outline-none transition focus:border-[#8ba6c1] focus:ring-4 focus:ring-[#edf3f8]"/>
        <div className="mt-4 grid gap-3 sm:grid-cols-[1fr_220px_auto]">
          <input value={location} onChange={e=>setLocation(e.target.value)} placeholder="Location (optional): e.g. Indiranagar, Bengaluru" className="rounded-xl border border-[#dfe6ee] px-4 py-3 text-sm outline-none focus:border-[#8ba6c1]"/>
          <select value={category} onChange={e=>setCategory(e.target.value)} className="rounded-xl border border-[#dfe6ee] bg-white px-4 py-3 text-sm">{categories.map(c=><option key={c}>{c}</option>)}</select>
          <button onClick={()=>setSearched(true)} className="rounded-xl bg-[#1e4569] px-7 py-3 text-sm font-semibold text-white hover:bg-[#173a5b]">Find people ↗</button>
        </div>
        <div className="mt-5"><p className="mb-2 text-[11px] font-semibold uppercase tracking-wider text-[#929eab]">Try a popular search</p><div className="flex flex-wrap gap-2">{examples.map(x=><button key={x} onClick={()=>{setQuery(x);setSearched(true);}} className="rounded-full border border-[#e1e7ee] px-3 py-2 text-xs text-[#617287] transition hover:border-[#9db1c6] hover:bg-[#f7f9fb]">{x}</button>)}</div></div>
      </section>

      {notice&&<div className="mt-4 flex items-center justify-between rounded-xl border border-[#dce7f0] bg-[#edf4fa] px-4 py-3 text-sm text-[#315779]">{notice}<button onClick={()=>setNotice("")}>×</button></div>}
      {error&&<p className="mt-4 rounded-xl bg-amber-50 p-4 text-sm text-amber-800">{error}</p>}

      <div className="mt-9 flex flex-wrap items-end justify-between gap-3"><div><p className="text-[11px] font-bold uppercase tracking-[.15em] text-[#8290a0]">{searched||query?"MATCHING PEOPLE":"DISCOVER TALENT"}</p><h2 className="mt-1 text-xl font-semibold">{query?"People who may be able to help":"Explore people on Crosslore"}</h2><p className="mt-1 text-xs text-[#8794a3]">Matches are based on profile information members have chosen to share.</p></div><button onClick={()=>setShowRequirement(v=>!v)} className="rounded-xl border border-[#cfdbe6] bg-white px-4 py-2.5 text-sm font-semibold text-[#315779]">＋ Post a requirement</button></div>
      {showRequirement&&<form onSubmit={postRequirement} className="mt-4 rounded-2xl border border-[#dfe6ee] bg-white p-5">
        <h3 className="font-semibold">Tell the community what you need</h3><p className="mt-1 text-xs text-[#8290a0]">Your requirement will appear on the collaboration board so people can discover it.</p>
        <input required minLength={3} value={title} onChange={e=>setTitle(e.target.value)} placeholder="Requirement title" className="mt-4 w-full rounded-xl border border-[#dfe6ee] px-4 py-3 text-sm"/>
        <textarea required value={description} onChange={e=>setDescription(e.target.value)} rows={3} placeholder="Describe the project, what you need and any context..." className="mt-3 w-full rounded-xl border border-[#dfe6ee] px-4 py-3 text-sm"/>
        <input value={skills} onChange={e=>setSkills(e.target.value)} placeholder="Skills needed, comma separated (optional)" className="mt-3 w-full rounded-xl border border-[#dfe6ee] px-4 py-3 text-sm"/>
        <div className="mt-3 flex justify-end gap-2"><button type="button" onClick={()=>setShowRequirement(false)} className="rounded-lg border px-4 py-2 text-sm">Cancel</button><button disabled={saving} className="rounded-lg bg-[#1e4569] px-5 py-2 text-sm font-semibold text-white disabled:opacity-50">{saving?"Publishing…":"Publish requirement"}</button></div>
      </form>}

      <div className="mt-5 grid gap-4 md:grid-cols-2">
        {loading&&<div className="rounded-2xl border border-[#e3e8ef] bg-white p-8 text-sm text-[#8290a0]">Loading people…</div>}
        {!loading&&results.slice(0,30).map(p=><article key={p.id} className="rounded-2xl border border-[#e3e8ef] bg-white p-5 transition hover:border-[#c5d3e0]">
          <div className="flex items-start gap-3"><div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-full bg-[#e8eef6] text-sm font-bold text-[#294d75]">{p.display_name.split(" ").map(x=>x[0]).slice(0,2).join("").toUpperCase()}</div><div className="min-w-0 flex-1"><h3 className="font-semibold">{p.display_name}</h3><p className="mt-1 text-xs leading-5 text-[#718095]">{p.headline||p.role||"Crosslore member"}</p><p className="mt-1 text-[11px] text-[#91a0af]">{p.industry||"Multiple interests"}{p.location?" · "+p.location:""}</p></div>{query&&<span className="rounded-full bg-[#edf4fa] px-2.5 py-1 text-[10px] font-semibold text-[#315779]">{p.score}% relevant</span>}</div>
          {p.about&&<p className="mt-4 line-clamp-3 text-xs leading-6 text-[#69798c]">{p.about}</p>}
          <div className="mt-3 flex flex-wrap gap-1.5">{(p.skills||[]).slice(0,7).map(s=><span key={s} className="rounded-full bg-[#f3f6f9] px-2.5 py-1 text-[10px] text-[#60758b]">{s}</span>)}</div>
          <div className="mt-5 flex gap-2"><a href={`/profile/${p.id}`} className="flex-1 rounded-lg bg-[#1e4569] px-3 py-2.5 text-center text-xs font-semibold text-white">View profile</a><a href="/messages" className="rounded-lg border border-[#dce4ec] px-4 py-2.5 text-xs font-semibold text-[#315779]">Message</a></div>
        </article>)}
      </div>
      {!loading&&results.length===0&&<div className="mt-5 rounded-2xl border border-dashed border-[#d7e0e9] bg-white p-10 text-center"><h3 className="font-semibold">No matching profiles yet</h3><p className="mt-2 text-sm text-[#8290a0]">Try a broader search, remove the location filter or post a requirement so interested people can find you.</p></div>}

      <section className="mt-12"><div className="flex items-end justify-between"><div><p className="text-[11px] font-bold uppercase tracking-[.15em] text-[#8290a0]">COLLABORATION BOARD</p><h2 className="mt-1 text-xl font-semibold">People looking to build something</h2></div><a href="/collaboration" className="text-xs font-semibold text-[#315779]">Open board ↗</a></div>
        <div className="mt-4 grid gap-3 md:grid-cols-2">{listings.slice(0,6).map(item=><article key={item.id} className="rounded-2xl border border-[#e3e8ef] bg-white p-5"><span className="rounded-full bg-[#f0f4f8] px-2.5 py-1 text-[10px] font-semibold text-[#607b96]">Open project</span><h3 className="mt-3 font-semibold">{item.title}</h3><p className="mt-2 line-clamp-3 text-xs leading-6 text-[#738195]">{item.description}</p><div className="mt-3 flex flex-wrap gap-1.5">{(item.skills_needed||[]).map(s=><span key={s} className="rounded-full border border-[#e3e8ef] px-2 py-1 text-[10px] text-[#718095]">{s}</span>)}</div></article>)}</div>
        {listings.length===0&&!loading&&<p className="mt-4 rounded-xl border border-dashed border-[#d7e0e9] bg-white p-6 text-center text-sm text-[#8290a0]">No public requirements yet. Be the first to post one.</p>}
      </section>
      <p className="mt-10 text-center text-[11px] text-[#a0aab5]">Crosslore Connect · Discover people by what they can help you achieve.</p>
    </div>
  </main>;
}
