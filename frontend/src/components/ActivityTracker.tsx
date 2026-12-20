"use client";
import {useEffect} from "react";
import {usePathname} from "next/navigation";
const sectionFor=(p:string)=>p.startsWith("/messages")?"Messaging":p.startsWith("/meetings")?"Meetings":p.startsWith("/connect")||p.startsWith("/discover")?"Discovery":p.startsWith("/profile")?"Profile":p.startsWith("/learn")?"Learning":p.startsWith("/hub")||p.startsWith("/institutions")?"Communities":p.startsWith("/opportunities")||p.startsWith("/jobs")?"Opportunities":p==="/"?"Home":"Other";
export default function ActivityTracker(){
 const pathname=usePathname();
 useEffect(()=>{
  const token=localStorage.getItem("crosslore_token");if(!token)return;
  let seconds=0;
  const flush=()=>{if(seconds<=0)return;const amount=Math.min(120,seconds);seconds-=amount;fetch((process.env.NEXT_PUBLIC_API_URL||"https://professional-network-mvp.onrender.com").replace(/\/$/,"")+"/api/v1/insights/activity",{method:"POST",headers:{"Content-Type":"application/json",Authorization:"Bearer "+token},body:JSON.stringify({activity_type:"website",duration_seconds:amount,section:sectionFor(pathname)})}).catch(()=>{});};
  const timer=window.setInterval(()=>{if(document.visibilityState==="visible")seconds+=15;if(seconds>=60)flush();},15000);
  const onHide=()=>{if(document.visibilityState==="hidden")flush();};
  document.addEventListener("visibilitychange",onHide);window.addEventListener("pagehide",flush);
  return()=>{window.clearInterval(timer);document.removeEventListener("visibilitychange",onHide);window.removeEventListener("pagehide",flush);flush();};
 },[pathname]);
 return null;
}
