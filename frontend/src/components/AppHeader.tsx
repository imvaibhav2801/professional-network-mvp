"use client";
import { useCallback, useEffect, useRef, useState } from "react";
import { usePathname } from "next/navigation";
import Logo from "@/components/Logo";
import { Icon } from "@/components/Icon";
import { api, getToken } from "@/lib/api";

type Unread={messages:number;notifications:number;requests:number;latest_notification_id?:number};
type Notice={id:number;kind:string;message:string;is_read:boolean;created_at:string};
const links:{href:string;label:string;icon:string;badge?:keyof Unread}[]=[
 {href:"/",label:"Home",icon:"home"},
 {href:"/network",label:"Network",icon:"users",badge:"requests"},
 {href:"/opportunities",label:"Jobs",icon:"briefcase"},
 {href:"/learn",label:"Learn",icon:"book"},
 {href:"/messages",label:"Messages",icon:"mail",badge:"messages"},
 {href:"/settings",label:"Settings",icon:"settings"},
];
const API=(process.env.NEXT_PUBLIC_API_URL||"https://professional-network-mvp.onrender.com").replace(/\/$/,"");
function ago(value:string){const seconds=Math.max(0,Math.floor((Date.now()-new Date(value).getTime())/1000));if(seconds<60)return "Just now";if(seconds<3600)return Math.floor(seconds/60)+"m ago";if(seconds<86400)return Math.floor(seconds/3600)+"h ago";return Math.floor(seconds/86400)+"d ago";}
export default function AppHeader({active}:{active?:string}){
 const pathname=usePathname();
 const [unread,setUnread]=useState<Unread|null>(null),[q,setQ]=useState(""),[signedIn,setSignedIn]=useState(false);
 const [open,setOpen]=useState(false),[recent,setRecent]=useState<Notice[]>([]);
 const panel=useRef<HTMLDivElement>(null);
 const lastNoticeId=useRef<number|undefined>(undefined);
 const refreshUnread=useCallback(()=>{if(!getToken()){setSignedIn(false);setUnread(null);return;}setSignedIn(true);api<Unread>("/inbox/unread").then(setUnread).catch(()=>{});},[]);
 const refreshRecent=useCallback(()=>{if(!getToken())return;api<Notice[]>("/notifications?limit=6").then(setRecent).catch(()=>{});},[]);
 useEffect(()=>{
  refreshUnread();refreshRecent();
  let socket:WebSocket|null=null, retry:number|undefined,disposed=false;
  const connect=()=>{const token=getToken();if(!token||disposed)return;const wsUrl=API.replace(/^http/,"ws")+"/api/v1/inbox/ws?token="+encodeURIComponent(token);socket=new WebSocket(wsUrl);
   socket.onmessage=(event)=>{try{const state=JSON.parse(event.data) as Unread;setUnread(state);setSignedIn(true);if(state.latest_notification_id!==undefined&&state.latest_notification_id!==lastNoticeId.current){lastNoticeId.current=state.latest_notification_id;refreshRecent();}}catch{}};
   socket.onclose=()=>{if(!disposed)retry=window.setTimeout(connect,8000);};
   socket.onerror=()=>socket?.close();
  };connect();
  const fallback=window.setInterval(()=>{if(document.visibilityState==="visible")refreshUnread();},45000);
  const onFocus=()=>{refreshUnread();refreshRecent();};
  window.addEventListener("focus",onFocus);window.addEventListener("crosslore:refresh-inbox",onFocus);
  return()=>{disposed=true;socket?.close();if(retry)clearTimeout(retry);clearInterval(fallback);window.removeEventListener("focus",onFocus);window.removeEventListener("crosslore:refresh-inbox",onFocus);};
 },[refreshUnread,refreshRecent]);
 useEffect(()=>{if(!open)return;const outside=(e:MouseEvent)=>{if(panel.current&&!panel.current.contains(e.target as Node))setOpen(false);};const esc=(e:KeyboardEvent)=>{if(e.key==="Escape")setOpen(false);};document.addEventListener("mousedown",outside);document.addEventListener("keydown",esc);return()=>{document.removeEventListener("mousedown",outside);document.removeEventListener("keydown",esc);};},[open]);
 function submit(e:React.FormEvent){e.preventDefault();if(q.trim())window.location.href=`/search?q=${encodeURIComponent(q.trim())}`;}
 async function markRead(n:Notice){if(n.is_read)return;setRecent(v=>v.map(x=>x.id===n.id?{...x,is_read:true}:x));try{await api(`/notifications/${n.id}/read`,{method:"PATCH"});window.dispatchEvent(new Event("crosslore:refresh-inbox"));}catch{refreshRecent();}}
 const notificationCount=unread?.notifications||0;
 return <header className="sticky top-0 z-40 border-b border-line bg-surface/95 backdrop-blur-xl">
  <div className="mx-auto flex max-w-6xl items-center gap-3 px-4 py-3"><Logo/>
   <form onSubmit={submit} role="search" className="relative hidden flex-1 sm:block sm:max-w-xs"><Icon name="search" size={15} className="absolute left-3 top-1/2 -translate-y-1/2 text-muted"/><input value={q} onChange={e=>setQ(e.target.value)} aria-label="Search Crosslore" placeholder="Search people, posts, jobs" className="w-full rounded-xl bg-surface-2 py-2.5 pl-9 pr-3 text-sm outline-none placeholder:text-muted focus:ring-2 focus:ring-line"/></form>
   <nav className="ml-auto hidden items-center gap-1 sm:flex" aria-label="Main">
    {links.map(l=>{const n:number=l.badge&&unread?(unread[l.badge]??0):0;return <a key={l.href} href={l.href} aria-current={active===l.href?"page":undefined} className={`relative flex flex-col items-center rounded-lg px-2.5 py-1.5 text-[11px] font-medium transition-colors ${active===l.href?"bg-surface-2 text-ink":"text-soft hover:bg-surface-2"}`}><Icon name={l.icon} size={18}/><span className="hidden md:block">{l.label}</span>{n>0&&<span className="absolute right-0.5 top-0 min-w-4 rounded-full bg-accent px-1 text-center text-[10px] font-bold leading-4 text-ink">{n>9?"9+":n}</span>}</a>;})}
    {signedIn&&<div className="relative" ref={panel}><button type="button" onClick={()=>{setOpen(v=>!v);if(!open)refreshRecent();}} aria-label="Open notifications" aria-expanded={open} className={`relative flex flex-col items-center rounded-lg px-2.5 py-1.5 text-[11px] font-medium transition-colors ${active==="/notifications"?"bg-surface-2 text-ink":"text-soft hover:bg-surface-2"}`}><Icon name="bell" size={18}/><span className="hidden md:block">Alerts</span>{notificationCount>0&&<span className="absolute right-0.5 top-0 min-w-4 rounded-full bg-accent px-1 text-center text-[10px] font-bold leading-4 text-ink">{notificationCount>9?"9+":notificationCount}</span>}</button>
     {open&&<div className="absolute right-0 top-full mt-3 w-[min(92vw,380px)] overflow-hidden rounded-2xl border border-black/15 bg-white shadow-2xl"><div className="flex items-center justify-between border-b border-line px-4 py-3"><div><p className="text-sm font-bold text-ink">Notifications</p><p className="text-[11px] text-muted">{notificationCount} unread updates</p></div><a href="/notifications" onClick={()=>setOpen(false)} className="text-xs font-semibold text-ink underline">View all</a></div><div className="max-h-[420px] overflow-y-auto">{recent.length?recent.map(n=><button key={n.id} onClick={()=>markRead(n)} className={`block w-full border-b border-line px-4 py-3 text-left transition hover:bg-surface-2 ${n.is_read?"bg-white":"bg-[#fffef0]"}`}><div className="flex items-start gap-2"><span className={`mt-1.5 h-2 w-2 shrink-0 rounded-full ${n.is_read?"bg-neutral-200":"bg-black"}`}/><span className="min-w-0 flex-1"><span className="block text-xs font-semibold text-ink">{n.kind.replace(/[_-]/g," ")}</span><span className="mt-1 block text-xs leading-5 text-soft">{n.message}</span><span className="mt-1 block text-[10px] text-muted">{ago(n.created_at)}</span></span></div></button>):<div className="px-5 py-9 text-center"><p className="text-sm font-semibold text-ink">You're all caught up</p><p className="mt-1 text-xs text-muted">New updates will appear here.</p></div>}</div><a href="/notifications" onClick={()=>setOpen(false)} className="block bg-surface-2 px-4 py-3 text-center text-xs font-semibold text-ink hover:bg-[#f5ff72]">Open notification centre</a></div>}
    </div>}
    {!signedIn&&<a href="/login" className="ml-1 rounded-lg bg-accent-grad px-4 py-2 text-xs font-semibold text-white">Sign in</a>}
   </nav>
  </div>
  {pathname!=="/"&&<nav aria-label="Mobile navigation" className="fixed inset-x-0 bottom-0 z-50 grid grid-cols-6 border-t border-black/10 bg-white/95 px-1 pb-[max(env(safe-area-inset-bottom),8px)] pt-2 shadow-[0_-8px_24px_rgba(0,0,0,.08)] backdrop-blur-xl sm:hidden">{[{href:"/",label:"Home",icon:"home"},{href:"/discover",label:"Discover",icon:"search"},{href:"/learn",label:"Learn",icon:"book"},{href:"/opportunities",label:"Explore",icon:"arrow"},{href:"/messages",label:"Messages",icon:"mail"},{href:signedIn?"/notifications":"/login",label:signedIn?"Alerts":"Sign in",icon:signedIn?"bell":"settings"}].map(item=><a key={item.href} href={item.href} aria-current={pathname===item.href?"page":undefined} className={`flex min-w-0 flex-col items-center gap-1 rounded-lg py-1 text-[10px] font-semibold ${pathname===item.href?"text-black":"text-neutral-500"}`}><Icon name={item.icon} size={19}/><span>{item.label}</span>{item.href==="/notifications"&&notificationCount>0&&<span className="absolute right-[5%] top-1 h-2 w-2 rounded-full bg-[#e1ff00]"/>}</a>)}</nav>}
 </header>;
}
