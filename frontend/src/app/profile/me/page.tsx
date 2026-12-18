"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";

const API=(process.env.NEXT_PUBLIC_API_URL||"https://professional-network-mvp.onrender.com").replace(/\/$/,"");

export default function MyProfileRedirect(){
  const router=useRouter();
  const [message,setMessage]=useState("Opening your profile…");
  useEffect(()=>{
    const token=localStorage.getItem("crosslore_token");
    if(!token){router.replace("/login");return;}
    fetch(API+"/api/v1/profiles/me",{headers:{Authorization:"Bearer "+token}})
      .then(async r=>{const d=await r.json();if(!r.ok)throw new Error(d.detail||"Profile not found");return d;})
      .then(p=>router.replace("/profile/"+p.id))
      .catch(()=>{setMessage("Your profile is not set up yet.");router.replace("/onboarding");});
  },[router]);
  return <main className="min-h-screen bg-[#f4f6f9] p-8 text-sm text-[#627286]">{message}</main>;
}
