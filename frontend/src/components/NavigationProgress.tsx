"use client";
import {useEffect,useState} from "react";
import {usePathname} from "next/navigation";
export default function NavigationProgress(){
 const [active,setActive]=useState(false),pathname=usePathname();
 useEffect(()=>{setActive(false);},[pathname]);
 useEffect(()=>{
  let timer:number|undefined;
  const onClick=(event:MouseEvent)=>{
   const target=event.target as HTMLElement|null;
   const anchor=target?.closest("a") as HTMLAnchorElement|null;
   if(!anchor||event.defaultPrevented||event.button!==0||event.metaKey||event.ctrlKey||event.shiftKey||event.altKey)return;
   const url=new URL(anchor.href,window.location.href);
   if(url.origin!==window.location.origin||url.pathname===window.location.pathname&&url.search===window.location.search||anchor.target==="_blank"||anchor.hasAttribute("download"))return;
   setActive(true);window.clearTimeout(timer);timer=window.setTimeout(()=>setActive(false),10000);
  };
  document.addEventListener("click",onClick,true);
  return()=>{document.removeEventListener("click",onClick,true);window.clearTimeout(timer);};
 },[]);
 if(!active)return null;
 return <div aria-hidden="true" className="pointer-events-none fixed inset-x-0 top-0 z-[100] h-[3px] overflow-hidden bg-transparent"><div className="h-full w-2/5 animate-[crosslore-progress_1.1s_ease-in-out_infinite] bg-[#e1ff00] shadow-[0_0_10px_rgba(0,0,0,.35)]"/></div>;
}
