"use client";

import {useEffect,useState} from "react";
import AppHeader from "@/components/AppHeader";
import {api,getToken} from "@/lib/api";

type Viewer={user_id:number;profile_id:number;display_name:string;headline:string;viewed_at:string};
type Views={private_mode:boolean;total_30d:number;recent:Viewer[];hidden?:number};

export default function WhoViewedPage(){
 const [data,setData]=useState<Views|null>(null);
 const [error,setError]=useState("");
 useEffect(()=>{
  if(!getToken()){setError("Sign in to see who viewed your profile.");return;}
  api<Views>("/profiles/me/views").then(setData).catch(e=>setError(e instanceof Error?e.message:"Could not load profile viewers."));
 },[]);
 return <><AppHeader/><main className="min-h-screen px-4 py-9 pb-24 text-ink"><div className="mx-auto max-w-3xl">
  <a href="/analytics" className="text-xs font-semibold text-muted hover:text-ink">← Profile analytics</a>
  <div className="mt-4 flex flex-wrap items-end justify-between gap-3"><div><p className="text-xs font-bold tracking-[.16em] text-muted">PROFILE DISCOVERY</p><h1 className="mt-2 text-3xl font-semibold">Who viewed your profile</h1><p className="mt-2 text-sm text-muted">See the Crosslore members who visited your profile in the last 30 days.</p></div>{data&&<div className="rounded-xl border border-line bg-surface px-5 py-3"><p className="text-xs text-muted">Unique viewers · 30 days</p><p className="text-2xl font-bold">{data.total_30d}</p></div>}</div>
  {error&&<p className="mt-6 rounded-xl border border-line bg-surface p-4 text-sm">{error} <a href="/login" className="font-semibold underline">Sign in</a></p>}
  {!data&&!error&&<p className="mt-6 text-sm text-muted">Loading profile viewers…</p>}
  {data?.private_mode&&<div className="mt-6 rounded-2xl border border-line bg-surface p-6"><h2 className="font-semibold">Private profile-viewing mode is on</h2><p className="mt-2 text-sm leading-6 text-muted">Your privacy setting currently hides the identities of profile viewers. Turn off private mode in Settings to see names when people view your profile.</p><a href="/settings" className="mt-4 inline-flex rounded-full bg-ink px-4 py-2.5 text-sm font-semibold text-white">Review privacy settings</a></div>}
  {data&&!data.private_mode&&<section className="mt-6 overflow-hidden rounded-2xl border border-line bg-surface"><div className="border-b border-line px-5 py-4"><h2 className="font-semibold">Recent viewers</h2><p className="mt-1 text-xs text-muted">Names are shown when the viewer's account is available and their privacy settings allow it.</p></div>{data.recent.length?<ul className="divide-y divide-line">{data.recent.map(v=><li key={v.user_id} className="flex items-center gap-3 px-5 py-4"><div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-full bg-surface-2 text-sm font-bold">{v.display_name.split(/\s+/).map(x=>x[0]).slice(0,2).join("").toUpperCase()}</div><div className="min-w-0 flex-1"><a href={`/profile/${v.profile_id}`} className="block truncate text-sm font-semibold hover:underline">{v.display_name}</a><p className="mt-1 truncate text-xs text-muted">{v.headline||"Crosslore member"}</p></div><time className="shrink-0 text-[11px] text-muted">{new Date(v.viewed_at).toLocaleString()}</time><a href={`/profile/${v.profile_id}`} className="hidden rounded-full border border-line px-3 py-2 text-xs font-semibold sm:inline-flex">View profile</a></li>)}</ul>:<div className="px-5 py-12 text-center"><h3 className="font-semibold">No named viewers yet</h3><p className="mt-2 text-sm text-muted">When someone visits your profile and allows their identity to be shown, they'll appear here.</p></div>}{!!data.hidden&&<p className="border-t border-line bg-surface-2 px-5 py-3 text-xs text-soft">{data.hidden} more recent viewer{data.hidden===1?"":"s"} hidden on the Free plan. <a href="/pricing" className="font-semibold underline">See plans</a></p>}</section>}
 </div></main></>;
}
