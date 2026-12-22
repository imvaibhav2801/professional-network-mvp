"use client";
import { useCallback, useEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { usePathname } from "next/navigation";
import Logo from "@/components/Logo";
import { Icon } from "@/components/Icon";
import { api, getToken, signOutLocally } from "@/lib/api";
import { useT, LanguageSwitcher } from "@/lib/i18n";

type Unread={messages:number;notifications:number;requests:number;latest_notification_id?:number};
type Notice={id:number;kind:string;message:string;is_read:boolean;created_at:string};
const links:{href:string;label:string;icon:string;badge?:keyof Unread}[]=[
 {href:"/",label:"Home",icon:"home"},
 {href:"/network",label:"Network",icon:"users",badge:"requests"},
 {href:"/jobs",label:"Jobs",icon:"briefcase"},
 {href:"/learn",label:"Learn",icon:"book"},
 {href:"/messages",label:"Messaging",icon:"mail",badge:"messages"},
];
const moreLinks:[string,string,string][]=[["Discover","/discover","search"],["Explore Crosslore","/world","grid"],["Hire a pro","/gigs","briefcase"],["Ask the network","/ask","users"],["Invite people","/invite","users"],["Rooms, mentors & alerts","/engage","share"],["Opportunities","/opportunities","award"],["Connect (AI)","/connect","sparkles"],["Topics & digest","/topics","bookmark"],["Progress stories","/stories","award"],["Events & projects","/hub","calendar"],["Member community","/community","users"],["Collaborate","/collaboration","share"],["Ecosystem","/ecosystem","users"],["Agencies","/agencies","briefcase"],["Institutions","/institutions","grid"],["Resume builder","/resume","edit"],["Growth Compass (AI)","/growth","sparkles"],["Career Navigator","/career-assistant","sparkles"],["Profile analytics","/analytics","eye"],["Who viewed me","/who-viewed-me","eye"],["Crosslore news","/news","bell"],["Trust & verification","/trust","check"],["Saved items","/saved","bookmark"],["Plans & pricing","/pricing","sparkles"]];
const tabCls=(on:boolean)=>`relative flex h-[62px] min-w-[60px] flex-col items-center justify-center gap-0.5 border-b-2 px-2.5 text-[11px] font-medium transition-colors ${on?"border-ink text-ink":"border-transparent text-soft hover:text-ink"}`;
const menuCls="absolute right-0 top-full z-50 mt-1 overflow-hidden rounded-xl border border-line bg-surface shadow-xl";
const API=(process.env.NEXT_PUBLIC_API_URL||"https://professional-network-mvp.onrender.com").replace(/\/$/,"");
function ago(value:string){const seconds=Math.max(0,Math.floor((Date.now()-new Date(value).getTime())/1000));if(seconds<60)return "Just now";if(seconds<3600)return Math.floor(seconds/60)+"m ago";if(seconds<86400)return Math.floor(seconds/3600)+"h ago";return Math.floor(seconds/86400)+"d ago";}
export default function AppHeader({active}:{active?:string}){
 const pathname=usePathname();const {t}=useT();
 const [unread,setUnread]=useState<Unread|null>(null),[q,setQ]=useState(""),[signedIn,setSignedIn]=useState(false);
 const [open,setOpen]=useState(false),[recent,setRecent]=useState<Notice[]>([]),[menu,setMenu]=useState<""|"more"|"me">("");
 const [mounted,setMounted]=useState(false);useEffect(()=>setMounted(true),[]);
 const [isAdmin,setIsAdmin]=useState(false);useEffect(()=>{if(!getToken())return;api<{is_admin:boolean}>("/admin/me").then(d=>setIsAdmin(d.is_admin)).catch(()=>{});},[]);
 useEffect(()=>{if(!getToken())return;try{const last=Number(localStorage.getItem("cl_alerts_at")||0);if(Date.now()-last<30*60*1000)return;localStorage.setItem("cl_alerts_at",String(Date.now()));}catch{}api("/engage/saved-searches/refresh",{method:"POST"}).catch(()=>{});},[]);
 const cur=active??pathname;const isOn=(h:string)=>h==="/"?cur==="/":cur===h||cur.startsWith(h+"/");
 const menuRef=useRef<HTMLDivElement>(null);
 useEffect(()=>{if(!menu)return;const o=(e:MouseEvent)=>{if(menuRef.current&&!menuRef.current.contains(e.target as Node))setMenu("");};const k=(e:KeyboardEvent)=>{if(e.key==="Escape")setMenu("");};document.addEventListener("mousedown",o);document.addEventListener("keydown",k);return()=>{document.removeEventListener("mousedown",o);document.removeEventListener("keydown",k);};},[menu]);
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
 return <><header className="cl-topbar sticky top-0 z-40 border-b border-line bg-surface/95 shadow-[0_1px_0_rgba(0,0,0,.02)] backdrop-blur-xl">
  <div className="mx-auto flex h-[62px] max-w-[1180px] items-center gap-3 px-4"><Logo/>
   <form onSubmit={submit} role="search" className="relative hidden flex-1 sm:block sm:max-w-[300px]"><Icon name="search" size={15} className="absolute left-3 top-1/2 -translate-y-1/2 text-muted"/><input value={q} onChange={e=>setQ(e.target.value)} aria-label="Search Crosslore" placeholder={t("Search people, posts, jobs")} className="h-10 w-full rounded-full border border-line bg-surface-2 pl-9 pr-4 text-sm outline-none placeholder:text-muted focus:bg-surface"/></form>
   <div className="ml-auto flex items-center gap-1 sm:hidden">
    <a href="/search" aria-label="Search" className="flex h-11 w-11 items-center justify-center rounded-full text-soft"><Icon name="search" size={21}/></a>
    {signedIn?<a href="/profile/me" aria-label="Your profile" className="flex h-11 w-11 items-center justify-center rounded-full text-soft"><Icon name="user" size={21}/></a>:<a href="/login?mode=login" className="rounded-full bg-accent-grad px-4 py-2 text-sm font-semibold text-white">Sign in</a>}
   </div>
   <nav className="ml-auto hidden items-stretch gap-0.5 sm:flex" aria-label="Main">
    {links.map(l=>{const n:number=l.badge&&unread?(unread[l.badge]??0):0;return <a key={l.href} href={l.href} aria-current={isOn(l.href)?"page":undefined} className={tabCls(isOn(l.href))}><Icon name={l.icon} size={22}/><span className="hidden md:block">{t(l.label)}</span>{n>0&&<span className="absolute right-1.5 top-2 min-w-4 rounded-full bg-rose-600 px-1 text-center text-[10px] font-bold leading-4 text-white">{n>9?"9+":n}</span>}</a>;})}
    {signedIn&&<div className="relative" ref={panel}><button type="button" onClick={()=>{setOpen(v=>!v);if(!open)refreshRecent();}} aria-label="Open notifications" aria-expanded={open} className={tabCls(isOn("/notifications")||open)}><Icon name="bell" size={22}/><span className="hidden md:block">{t("Notifications")}</span>{notificationCount>0&&<span className="absolute right-1.5 top-2 min-w-4 rounded-full bg-rose-600 px-1 text-center text-[10px] font-bold leading-4 text-white">{notificationCount>9?"9+":notificationCount}</span>}</button>
     {open&&<div className="absolute right-0 top-full mt-3 w-[min(92vw,380px)] overflow-hidden rounded-2xl border border-black/15 bg-white shadow-2xl"><div className="flex items-center justify-between border-b border-line px-4 py-3"><div><p className="text-sm font-bold text-ink">Notifications</p><p className="text-[11px] text-muted">{notificationCount} unread updates</p></div><a href="/notifications" onClick={()=>setOpen(false)} className="text-xs font-semibold text-ink underline">View all</a></div><div className="max-h-[420px] overflow-y-auto">{recent.length?recent.map(n=><button key={n.id} onClick={()=>markRead(n)} className={`block w-full border-b border-line px-4 py-3 text-left transition hover:bg-surface-2 ${n.is_read?"bg-white":"bg-[#fffef0]"}`}><div className="flex items-start gap-2"><span className={`mt-1.5 h-2 w-2 shrink-0 rounded-full ${n.is_read?"bg-neutral-200":"bg-black"}`}/><span className="min-w-0 flex-1"><span className="block text-xs font-semibold text-ink">{n.kind.replace(/[_-]/g," ")}</span><span className="mt-1 block text-xs leading-5 text-soft">{n.message}</span><span className="mt-1 block text-[10px] text-muted">{ago(n.created_at)}</span></span></div></button>):<div className="px-5 py-9 text-center"><p className="text-sm font-semibold text-ink">You're all caught up</p><p className="mt-1 text-xs text-muted">New updates will appear here.</p></div>}</div><a href="/notifications" onClick={()=>setOpen(false)} className="block bg-surface-2 px-4 py-3 text-center text-xs font-semibold text-ink hover:bg-[#f5ff72]">Open notification centre</a></div>}
    </div>}
    {signedIn&&<div className="ml-1 flex items-stretch border-l border-line pl-1" ref={menuRef}>
     <div className="relative flex"><button type="button" aria-haspopup="menu" aria-expanded={menu==="me"} onClick={()=>setMenu(m=>m==="me"?"":"me")} className={tabCls(menu==="me")}><span className="flex h-[22px] w-[22px] items-center justify-center rounded-full border border-line bg-surface-2 text-[10px] font-bold text-ink"><Icon name="user" size={13}/></span><span className="hidden md:block">{t("Me ▾")}</span></button>
      {menu==="me"&&<div role="menu" className={menuCls+" w-56"}>{[["View profile","/profile/me"],["Edit profile","/profile/edit"],["Saved items","/saved"],["Settings & privacy","/settings"]].map(([l,h])=><a key={h} role="menuitem" href={h} className="block border-b border-line px-4 py-2.5 text-sm text-soft hover:bg-surface-2 hover:text-ink">{t(l)}</a>)}<div className="border-b border-line px-4 py-2.5"><LanguageSwitcher/></div><button role="menuitem" type="button" onClick={()=>{signOutLocally();window.location.href="/login?mode=login";}} className="block w-full px-4 py-2.5 text-left text-sm font-semibold text-ink hover:bg-surface-2">{t("Sign out")}</button></div>}</div>
     <div className="relative flex"><button type="button" aria-haspopup="menu" aria-expanded={menu==="more"} onClick={()=>setMenu(m=>m==="more"?"":"more")} className={tabCls(menu==="more")}><Icon name="grid" size={22}/><span className="hidden md:block">{t("More ▾")}</span></button>
      {menu==="more"&&<div role="menu" className={menuCls+" w-[min(92vw,420px)] p-2"}><div className="grid grid-cols-2 gap-1">{(isAdmin?[...moreLinks,["Admin","/admin","check"] as [string,string,string]]:moreLinks).map(([l,h,ic])=><a key={h} role="menuitem" href={h} className="flex items-center gap-2.5 rounded-lg border border-transparent px-3 py-2.5 text-[13px] font-medium text-soft hover:border-line hover:bg-surface-2 hover:text-ink"><Icon name={ic} size={16}/>{t(l)}</a>)}</div></div>}</div>
    </div>}
    {!signedIn&&<><a href="/pricing" className="my-auto ml-2 rounded-full px-3 py-2 text-sm font-semibold text-ink hover:bg-surface-2">{t("Pricing")}</a><LanguageSwitcher className="my-auto ml-1"/><a href="/login" className="my-auto ml-1 rounded-full bg-accent-grad px-5 py-2 text-sm font-semibold text-white">{t("Sign in")}</a></>}
   </nav>
  </div>
  </header>
  {/* Drawn at the end of the page, not inside the header or a page wrapper: a blurred or animated parent would otherwise pin this bar to itself instead of the bottom of the screen. */}
  {mounted&&createPortal(<nav aria-label="Mobile navigation" className="cl-mobile-nav fixed inset-x-0 bottom-0 z-50 grid grid-cols-5 border-t border-black/10 bg-white/95 px-1 pb-[max(env(safe-area-inset-bottom),8px)] pt-2 shadow-[0_-8px_24px_rgba(0,0,0,.08)] backdrop-blur-xl sm:hidden">{([{href:"/",label:"Home",icon:"home"},{href:"/network",label:"Network",icon:"users",badge:"requests"},{href:"/jobs",label:"Jobs",icon:"briefcase"},{href:"/messages",label:"Messages",icon:"mail",badge:"messages"},{href:signedIn?"/notifications":"/login?mode=login",label:signedIn?"Alerts":"Sign in",icon:signedIn?"bell":"user",badge:"notifications"}] as {href:string;label:string;icon:string;badge?:keyof Unread}[]).map(item=>{const n:number=item.badge&&unread?Number(unread[item.badge]??0):0;return <a key={item.label} href={item.href} aria-current={isOn(item.href)?"page":undefined} className={`relative flex min-h-[48px] min-w-0 flex-col items-center justify-center gap-1 rounded-lg py-1 text-[10px] font-semibold ${isOn(item.href)?"text-black":"text-neutral-500"}`}><Icon name={item.icon} size={21}/><span>{item.label}</span>{n>0&&<span className="absolute right-[18%] top-0 min-w-4 rounded-full bg-rose-600 px-1 text-center text-[10px] font-bold leading-4 text-white">{n>9?"9+":n}</span>}</a>;})}</nav>,document.body)}
 </>;
}
