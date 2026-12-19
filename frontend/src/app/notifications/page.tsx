"use client";
import AppHeader from "@/components/AppHeader";
import Avatar from "@/components/Avatar";
import { useCallback, useEffect, useMemo, useState } from "react";

const API=(process.env.NEXT_PUBLIC_API_URL||"https://professional-network-mvp.onrender.com").replace(/\/$/,"");
type Notice={id:number;kind:string;message:string;is_read:boolean;created_at:string};
type Request={id:number;sender_id:number;receiver_id:number;status:string;message:string;created_at:string;person?:{user_id:number;profile_id:number|null;display_name:string;headline?:string}};
function when(value:string){const d=new Date(value);if(Number.isNaN(d.getTime()))return "";return new Intl.DateTimeFormat(undefined,{dateStyle:"medium",timeStyle:"short"}).format(d);}
function kindLabel(kind:string){return kind.replace(/[_-]/g," ").replace(/\b\w/g,x=>x.toUpperCase());}
// Where a notification leads, so reading it and acting on it are one click.
function target(kind:string){if(kind==="message")return "/messages";if(kind==="connection"||kind==="referral")return "/network";if(kind==="comment"||kind==="reaction")return "/";if(kind.includes("job")||kind.includes("application"))return "/jobs";return "";}
function getStoredToken(){return typeof window!=="undefined"?localStorage.getItem("crosslore_token"):"";}
export default function NotificationsPage(){
 const [items,setItems]=useState<Notice[]>([]),[requests,setRequests]=useState<Request[]>([]);
 const [userId,setUserId]=useState<number|null>(null),[error,setError]=useState(""),[busy,setBusy]=useState<number|null>(null);
 const [loading,setLoading]=useState(true),[filter,setFilter]=useState<"all"|"unread">("all"),[markingAll,setMarkingAll]=useState(false);
 const load=useCallback(async()=>{
  const t=getStoredToken();if(!t){setError("Sign in to view your notifications and connection requests.");setLoading(false);return;}
  try{
   setError("");
   const headers={Authorization:`Bearer ${t}`};
   const [nr,cr,ur]=await Promise.all([fetch(`${API}/api/v1/notifications?limit=100`,{headers}),fetch(`${API}/api/v1/connections/`,{headers}),fetch(`${API}/api/v1/auth/me`,{headers})]);
   const [nd,cd,ud]=await Promise.all([nr.json(),cr.json(),ur.json()]);
   if(!nr.ok)throw new Error(nd.detail||"Could not load notifications.");
   if(!cr.ok)throw new Error(cd.detail||"Could not load connection requests.");
   if(!ur.ok)throw new Error(ud.detail||"Could not identify your account.");
   setUserId(Number(ud.id));setItems(Array.isArray(nd)?nd:[]);setRequests(Array.isArray(cd)?cd:[]);
  }catch(e){setError(e instanceof Error?e.message:"Could not load your inbox.");}
  finally{setLoading(false);}
 },[]);
 useEffect(()=>{load();},[load]);
 const unread=items.filter(n=>!n.is_read).length;
 const incoming=requests.filter(r=>r.receiver_id===userId&&r.status==="pending");
 const visible=useMemo(()=>filter==="unread"?items.filter(n=>!n.is_read):items,[items,filter]);
 async function mark(id:number){
  const t=getStoredToken();if(!t)return;
  const previous=items;setItems(v=>v.map(n=>n.id===id?{...n,is_read:true}:n));
  try{const r=await fetch(`${API}/api/v1/notifications/${id}/read`,{method:"PATCH",headers:{Authorization:`Bearer ${t}`}});if(!r.ok)throw new Error("Could not mark this notification as read.");window.dispatchEvent(new Event("crosslore:refresh-inbox"));}
  catch(e){setItems(previous);setError(e instanceof Error?e.message:"Could not update notification.");}
 }
 async function markAll(){
  const t=getStoredToken();if(!t)return;setMarkingAll(true);const previous=items;setItems(v=>v.map(n=>({...n,is_read:true})));
  try{const r=await fetch(`${API}/api/v1/notifications/read-all`,{method:"POST",headers:{Authorization:`Bearer ${t}`}});if(!r.ok)throw new Error("Could not mark notifications as read.");window.dispatchEvent(new Event("crosslore:refresh-inbox"));}
  catch(e){setItems(previous);setError(e instanceof Error?e.message:"Could not update notifications.");}
  finally{setMarkingAll(false);}
 }
 async function decide(id:number,status:"accepted"|"declined"){
  const t=getStoredToken();if(!t)return;setBusy(id);setError("");
  try{const r=await fetch(`${API}/api/v1/connections/${id}`,{method:"PATCH",headers:{"Content-Type":"application/json",Authorization:`Bearer ${t}`},body:JSON.stringify({status})});const d=await r.json();if(!r.ok)throw new Error(d.detail||"Could not update request.");setRequests(v=>v.map(x=>x.id===id?{...x,...d}:x));window.dispatchEvent(new Event("crosslore:refresh-inbox"));}
  catch(e){setError(e instanceof Error?e.message:"Could not update request.");}
  finally{setBusy(null);}
 }
 return <div className="min-h-screen text-ink"><AppHeader active="/notifications"/>
 <main className="mx-auto max-w-4xl px-4 py-8 sm:px-6">
  <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
   <div><p className="text-xs font-bold uppercase tracking-[.16em] text-muted">Your activity</p><h1 className="mt-2 text-3xl font-bold tracking-tight">Notifications</h1><p className="mt-2 max-w-xl text-sm leading-6 text-muted">Connection requests, professional updates and activity from your Crosslore network.</p></div>
   <div className="flex items-center gap-2"><span className="rounded-full bg-white px-3 py-2 text-xs font-semibold text-soft shadow-sm">{unread} unread</span><button onClick={load} className="rounded-xl border border-line bg-white px-3 py-2 text-xs font-semibold transition hover:border-black hover:bg-surface-2">Refresh</button></div>
  </div>
  {error&&<div role="alert" className="mt-5 flex items-center justify-between gap-3 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800"><span>{error}</span><button onClick={()=>setError("")} aria-label="Dismiss error">×</button></div>}
  <section className="mt-8">
   <div className="mb-3 flex items-center justify-between gap-3"><div><h2 className="text-lg font-bold">Connection requests</h2><p className="mt-1 text-xs text-muted">People who would like to connect with you.</p></div><a href="/network" className="text-xs font-semibold text-accent-ink hover:underline">View network ↗</a></div>
   {loading?<div className="h-24 animate-pulse rounded-2xl bg-white/70"/>:incoming.length? <div className="grid gap-3 sm:grid-cols-2">{incoming.map(r=><article key={r.id} className="rounded-2xl border border-line bg-white p-4 shadow-sm transition hover:-translate-y-0.5 hover:shadow-md"><div className="flex items-center gap-3"><Avatar id={r.person?.profile_id} name={r.person?.display_name||"Member"} size={44}/><div className="min-w-0"><a href={r.person?.profile_id?`/profile/${r.person.profile_id}`:"#"} className="font-semibold hover:underline">{r.person?.display_name||"A Crosslore member"}</a><p className="truncate text-xs text-muted">{r.person?.headline||"Wants to connect with you"}</p></div></div><p className="mt-3 text-sm leading-6 text-soft">{r.message||"I'd like to connect with you."}</p><time className="mt-2 block text-xs text-muted">{when(r.created_at)}</time><div className="mt-4 flex gap-2"><button disabled={busy===r.id} onClick={()=>decide(r.id,"accepted")} className="rounded-lg bg-black px-4 py-2 text-xs font-semibold text-white transition hover:bg-neutral-700 disabled:opacity-50">{busy===r.id?"Please wait…":"Accept"}</button><button disabled={busy===r.id} onClick={()=>decide(r.id,"declined")} className="rounded-lg border border-line px-4 py-2 text-xs font-semibold transition hover:border-black disabled:opacity-50">Decline</button></div></article>)}</div>:<div className="rounded-2xl border border-dashed border-line bg-white/70 px-5 py-7 text-center"><p className="text-sm font-semibold">You're all caught up on requests</p><p className="mt-1 text-xs text-muted">New connection requests will appear here.</p></div>}
  </section>
  <section className="mt-9">
   <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center"><div><h2 className="text-lg font-bold">Recent activity</h2><p className="mt-1 text-xs text-muted">Updates from people and communities across Crosslore.</p></div><div className="flex items-center gap-2"><div className="inline-flex rounded-xl bg-white p-1 shadow-sm" aria-label="Notification filter"><button onClick={()=>setFilter("all")} aria-pressed={filter==="all"} className={`rounded-lg px-3 py-2 text-xs font-semibold transition ${filter==="all"?"bg-black text-white":"text-soft hover:bg-surface-2"}`}>All</button><button onClick={()=>setFilter("unread")} aria-pressed={filter==="unread"} className={`rounded-lg px-3 py-2 text-xs font-semibold transition ${filter==="unread"?"bg-black text-white":"text-soft hover:bg-surface-2"}`}>Unread {unread? `(${unread})`:""}</button></div>{unread>0&&<button disabled={markingAll} onClick={markAll} className="text-xs font-semibold text-accent-ink underline disabled:opacity-50">{markingAll?"Updating…":"Mark all read"}</button>}</div></div>
   <div className="mt-4 space-y-2">
    {loading?Array.from({length:4}).map((_,i)=><div key={i} className="h-20 animate-pulse rounded-xl bg-white/70"/>):visible.map(n=><article key={n.id} className={`flex items-start gap-3 rounded-xl border p-4 transition hover:shadow-sm ${n.is_read?"border-line bg-white/75":"border-black/20 bg-white shadow-sm"}`}><span aria-hidden="true" className={`mt-1.5 h-2.5 w-2.5 shrink-0 rounded-full ${n.is_read?"bg-neutral-200":"bg-black"}`}/><div className="min-w-0 flex-1"><div className="flex flex-wrap items-center gap-2"><span className="text-[11px] font-bold uppercase tracking-wide text-muted">{kindLabel(n.kind)}</span>{!n.is_read&&<span className="rounded-full bg-[#f5ff72] px-2 py-0.5 text-[10px] font-bold text-black">NEW</span>}</div>{target(n.kind)?<a href={target(n.kind)} onClick={()=>{if(!n.is_read)mark(n.id);}} className="mt-1 block text-sm leading-6 text-ink hover:underline">{n.message}</a>:<p className="mt-1 text-sm leading-6 text-ink">{n.message}</p>}<time className="mt-1.5 block text-xs text-muted">{when(n.created_at)}</time></div>{!n.is_read&&<button onClick={()=>mark(n.id)} className="shrink-0 rounded-lg px-2 py-1 text-xs font-semibold text-accent-ink transition hover:bg-surface-2">Mark read</button>}</article>)}
    {!loading&&visible.length===0&&<div className="rounded-2xl border border-dashed border-line bg-white/70 px-5 py-10 text-center"><div className="text-2xl" aria-hidden="true">✦</div><p className="mt-2 text-sm font-semibold">{filter==="unread"?"No unread notifications":"No notifications yet"}</p><p className="mt-1 text-xs text-muted">{filter==="unread"?"You're up to date.":"Your important Crosslore updates will show up here."}</p>{filter==="unread"&&<button onClick={()=>setFilter("all")} className="mt-3 text-xs font-semibold underline">See all activity</button>}</div>}
   </div>
  </section>
  <p className="mt-8 text-center text-[11px] text-muted">Your inbox updates when you return to Crosslore and checks for new activity every 30 seconds.</p>
 </main></div>;
}
