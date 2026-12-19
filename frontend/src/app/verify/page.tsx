"use client";
import { useEffect, useState } from "react";
import Logo from "@/components/Logo";
import { api } from "@/lib/api";

export default function VerifyPage() {
  const [state, setState] = useState<"working" | "ok" | "fail">("working");
  const [msg, setMsg] = useState("");
  useEffect(() => {
    const token = new URLSearchParams(window.location.search).get("token") || "";
    if (!token) { setState("fail"); setMsg("This link is missing its token. Open the link from your email again."); return; }
    api("/auth/verify/confirm", { method: "POST", body: { token }, auth: false }).then(() => setState("ok")).catch((e) => { setState("fail"); setMsg(e.message); });
  }, []);
  return (
    <main className="min-h-screen px-5 py-12 text-ink"><div className="mx-auto max-w-md"><Logo />
      <section className="mt-8 rounded-2xl border border-line bg-surface p-7">
        <h1 className="text-2xl font-bold">{state === "ok" ? "Email confirmed" : state === "fail" ? "Link didn't work" : "Confirming your email"}</h1>
        <p className="mt-3 text-sm text-soft">{state === "ok" ? "Your account is confirmed. You can now send connection requests and post." : state === "fail" ? msg : "One moment."}</p>
        <a href={state === "fail" ? "/settings" : "/"} className="mt-5 inline-block rounded-lg bg-accent-grad px-5 py-2.5 text-xs font-semibold text-white">{state === "fail" ? "Request a new link in Settings" : "Go to Crosslore"}</a>
      </section></div></main>
  );
}
