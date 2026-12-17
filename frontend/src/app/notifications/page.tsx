"use client";
import {useEffect,useState} from "react";
const API=(process.env.NEXT_PUBLIC_API_URL||"https://professional-network-mvp.onrender.com").replace(/\/$/,"");
type Notice={id:number;kind:string;message:string;is_read:boolean;created_at:string};
type Request={id:number;sender_id:number;receiver_id:number;status:string;message:string;created_at:string};
export default function NotificationsPage(){
 const [items,setItems]=useState<Notice[]>([]),[requests,setRequests]=useState<Request[]>([]),[userId,setUserId]=useState<number|null>(null),[error,setError]=useState(""),[busy,setBusy]=useState<number|null>(null);
 const token=()=>localStorage.getItem("crosslore_token");
 async function load(){
  const t=token();if(!t){setError("Sign in to view notifications and connection requests.");return;}
  const headers={Authorization:`Bearer ${t}`};
  try{
   const [nr,cr,ur]=await Promise.all([fetch(`${API}/api/v1/notifications`,{headers}),fetch(`${API}/api/v1/connections/`,{headers}),fetch(`${API}/api/v1/auth/me`,{headers})]);
   const nd=await nr.json(),cd=await cr.json(),ud=await ur.json();
   if(!nr.ok)throw new Error(nd.detail||"Could not load notifications");
   if(!cr.ok)throw new Error(cd.detail||"Could not load connection requests");
   if(!ur.ok)throw new Error(ud.detail||"Could not identify your account");
   setUserId(Number(ud.id));setItems(nd);setRequests(cd);
  }catch(e){setError(e instanceof Error?e.message:"Could not load your inbox");}
 }
 useEffect(()=>{load();},[]);
 async function mark(id:number){const t=token();await fetch(`${API}/api/v1/notifications/${id}/read`,{method:"PATCH",headers:{Authorization:`Bearer ${t}`}});setItems(v=>v.map(n=>n.id===id?{...n,is_read:true}:n));}
 async function decide(id:number,status:"accepted"|"declined"){
  const t=token();setBusy(id);try{const r=await fetch(`${API}/api/v1/connections/${id}`,{method:"PATCH",headers:{"Content-Type":"application/json",Authorization:`Bearer ${t}`},body:JSON.stringify({status})});const d=await r.json();if(!r.ok)throw new Error(d.detail||"Could not update request");setRequests(v=>v.map(x=>x.id===id?d:x));}catch(e){setError(e instanceof Error?e.message:"Could not update request");}finally{setBusy(null);}
 }
 const incoming=requests.filter(r=>r.receiver_id===userId&&r.status==="pending");
 return <main className="min-h-screen bg-[#f6f7f9] px-5 py-8 text-slate-800"><div className="mx-auto max-w-3xl"><a href="/" className="text-2xl font-extrabold text-[#1b3152]">crosslore<span className="text-blue-500">.</span></a><h1 className="mt-8 text-3xl font-bold">Your inbox</h1><p className="mt-2 text-sm text-slate-500">Connection requests and important updates from your professional network.</p>{error&&<p className="mt-5 rounded-lg bg-amber-50 p-3 text-sm text-amber-800">{error}</p>}
 <section className="mt-7"><h2 className="text-xl font-bold">Connection requests</h2><div className="mt-3 space-y-3">{incoming.map(r=><article key={r.id} className="rounded-xl border border-blue-200 bg-white p-4"><p className="font-semibold">New request from member #{r.sender_id}</p><p className="mt-1 text-sm text-slate-600">{r.message||"I'd like to connect with you."}</p><p className="mt-2 text-xs text-slate-400">{new Date(r.created_at).toLocaleString()}</p><div className="mt-4 flex gap-2"><button disabled={busy===r.id} onClick={()=>decide(r.id,"accepted")} className="rounded-lg bg-[#294f83] px-4 py-2 text-sm font-semibold text-white disabled:opacity-50">Accept</button><button disabled={busy===r.id} onClick={()=>decide(r.id,"declined")} className="rounded-lg border border-slate-300 px-4 py-2 text-sm font-semibold disabled:opacity-50">Decline</button></div></article>)}</div>{incoming.length===0&&<p className="mt-3 rounded-xl bg-white p-4 text-sm text-slate-500">No pending connection requests.</p>}</section>
 <section className="mt-8"><h2 className="text-xl font-bold">Notifications</h2><div className="mt-3 space-y-3">{items.map(n=><article key={n.id} className={`rounded-xl border bg-white p-4 ${n.is_read?"border-slate-200":"border-blue-200"}`}><div className="flex items-start justify-between gap-4"><div><span className="text-[10px] font-bold uppercase tracking-wider text-blue-700">{n.kind}</span><p className="mt-1 text-sm">{n.message}</p><time className="mt-2 block text-xs text-slate-400">{new Date(n.created_at).toLocaleString()}</time></div>{!n.is_read&&<button onClick={()=>mark(n.id)} className="text-xs font-semibold text-blue-700">Mark read</button>}</div></article>)}</div>{items.length===0&&<p className="mt-3 text-sm text-slate-500">No notifications yet.</p>}</section>
 </div></main>;
}
