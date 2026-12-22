"use client";

import { useEffect, useMemo, useState } from "react";
import AppHeader from "@/components/AppHeader";
import SiteFooter from "@/components/SiteFooter";
import { api, getToken } from "@/lib/api";
import { pay, paymentsEnabled } from "@/lib/razorpay";

type Plan = {
  name: string; audience: string; monthly: number; description: string;
  badge?: string; features: string[]; cta: string; business?: boolean;
};

const plans: Plan[] = [
  { name: "Free", audience: "For everyone getting started", monthly: 0, description: "Build your presence and take part in the Crosslore network.", cta: "Create free account", features: ["Professional profile and portfolio", "Discover people across industries", "Connect, message and join communities", "Publish posts and explore opportunities", "Basic course and event discovery"] },
  { name: "Premium", audience: "For ambitious individuals", monthly: 299, description: "Get more insight and make your professional network work harder.", badge: "Popular", cta: "Join the waitlist", features: ["Everything in Free", "Advanced profile analytics and visitor insights", "Advanced discovery filters and saved searches", "AI-powered introductions and career assistance", "Priority profile visibility", "More portfolio and profile customisation"] },
  { name: "Pro", audience: "For freelancers and power users", monthly: 699, description: "Turn your expertise into more meaningful opportunities.", cta: "Join the waitlist", features: ["Everything in Premium", "Enhanced Crosslore Connect visibility", "Professional service and portfolio showcase tools", "More collaboration and project-management capacity", "Lead and enquiry insights", "Priority support"] },
  { name: "Recruiter", audience: "For hiring teams and agencies", monthly: 4999, description: "Find, evaluate and engage the right people for your work.", cta: "Talk to us", business: true, features: ["Recruiter and agency workspace", "Advanced talent and professional search", "Shortlists and candidate pipeline", "Hiring and collaboration opportunities", "Team access and shared notes", "Hiring activity analytics"] },
  { name: "Organisation", audience: "For institutions and communities", monthly: 2499, description: "Bring your institution or organisation together in one place.", cta: "Talk to us", business: true, features: ["Dedicated organisation presence", "Community and member management", "Announcements, events and updates", "Assignments and opportunity publishing", "Admin and moderator controls", "Organisation engagement insights"] },
];

function money(value: number) { return value === 0 ? "Free" : "₹" + value.toLocaleString("en-IN"); }

export default function PricingPage() {
  const [annual, setAnnual] = useState(false);
  const [live, setLive] = useState(false), [busy, setBusy] = useState(""), [msg, setMsg] = useState(""), [current, setCurrent] = useState("");
  useEffect(() => { paymentsEnabled().then(setLive); if (getToken()) api<{ plan: string }>("/payments/me").then((d) => setCurrent(d.plan)).catch(() => {}); }, []);
  async function buy(plan: string) {
    if (!getToken()) { window.location.href = "/login?next=/pricing"; return; }
    setBusy(plan); setMsg("");
    try {
      const order = await api("/payments/plan/order", { method: "POST", body: { plan, period: annual ? "yearly" : "monthly" } });
      await pay(order, `Crosslore ${plan} (${annual ? "yearly" : "monthly"})`);
      setCurrent(plan); setMsg(`Payment received. Your ${plan} plan is active.`);
    } catch (e) { setMsg(e instanceof Error ? e.message : "Could not complete the payment."); }
    setBusy("");
  }
  const [audience, setAudience] = useState<"all" | "individual" | "business">("all");
  const visible = useMemo(() => plans.filter(p => audience === "all" || (audience === "individual" ? !p.business : !!p.business)), [audience]);
  return <div className="cl-page min-h-screen">
    <AppHeader active="/pricing" />
    <main className="mx-auto max-w-[1180px] px-4 pb-20 pt-12 sm:px-6">
      <section className="relative overflow-hidden rounded-3xl border border-line bg-white px-6 py-12 text-center shadow-sm sm:px-12 sm:py-16">
        <div className="pointer-events-none absolute -right-20 -top-24 h-72 w-72 rounded-full bg-[#ffff00]/25 blur-3xl"/>
        <div className="pointer-events-none absolute -bottom-24 -left-16 h-64 w-64 rounded-full bg-[#ffff00]/15 blur-3xl"/>
        <div className="relative">
          <span className="inline-flex rounded-full border border-line bg-[#f6f8b4] px-3 py-1 text-xs font-semibold text-ink">Crosslore plans</span>
          <h1 className="mx-auto mt-5 max-w-3xl text-4xl font-extrabold leading-tight text-ink sm:text-5xl">The right tools for every kind of ambition.</h1>
          <p className="mx-auto mt-4 max-w-2xl text-base leading-7 text-soft">Start with a free professional network. Upgrade when you need deeper insights, more discovery, hiring tools or an organised community.</p>
          <div className="mt-8 inline-flex items-center gap-1 rounded-full border border-line bg-surface-2 p-1">
            <button onClick={() => setAnnual(false)} className={`rounded-full px-4 py-2 text-sm font-semibold ${!annual ? "bg-white text-ink shadow-sm" : "text-soft"}`}>Monthly</button>
            <button onClick={() => setAnnual(true)} className={`rounded-full px-4 py-2 text-sm font-semibold ${annual ? "bg-white text-ink shadow-sm" : "text-soft"}`}>Yearly <span className="ml-1 text-[10px] font-bold text-emerald-700">2 months free*</span></button>
          </div>
          <p className="mt-2 text-[11px] text-muted">{live ? "*Yearly is ten months' price for twelve. Payments are handled by Razorpay." : "*Illustrative annual billing; checkout is not enabled yet."}</p>{msg && <p role="status" className="mt-3 rounded-lg bg-surface-2 px-3 py-2 text-sm font-semibold text-ink">{msg}</p>}
        </div>
      </section>

      <div className="mt-9 flex flex-wrap items-center justify-center gap-2">
        {([{id:"all",label:"All plans"},{id:"individual",label:"Individuals"},{id:"business",label:"Businesses & institutions"}] as const).map(x =>
          <button key={x.id} onClick={() => setAudience(x.id)} className={`rounded-full border px-4 py-2 text-sm font-semibold ${audience===x.id ? "border-ink bg-ink text-white" : "border-line bg-white text-soft hover:border-ink"}`}>{x.label}</button>
        )}
      </div>

      <section className="mt-7 grid items-stretch gap-4 md:grid-cols-2 xl:grid-cols-3">
        {visible.map(plan => {
          const price = annual ? Math.round(plan.monthly * 10) : plan.monthly;
          return <article key={plan.name} className={`relative flex flex-col rounded-3xl border bg-white p-6 shadow-[0_10px_32px_rgba(42,62,111,.045)] ${plan.badge ? "border-[#858cf0] ring-2 ring-[#858cf0]/15" : "border-line"}`}>
            {plan.badge && <span className="absolute -top-3 left-6 rounded-full bg-accent-grad px-3 py-1 text-[11px] font-bold text-white">{plan.badge}</span>}
            <div className="text-xs font-bold uppercase tracking-[.12em] text-accent-ink">{plan.name}</div>
            <h2 className="mt-2 text-xl font-extrabold text-ink">{plan.audience}</h2>
            <p className="mt-2 min-h-[48px] text-sm leading-6 text-soft">{plan.description}</p>
            <div className="mt-6 flex items-baseline gap-1"><span className="text-4xl font-extrabold tracking-tight text-ink">{money(price)}</span>{plan.monthly>0&&<span className="text-sm text-muted">/{annual?"year":"month"}</span>}</div>
            {annual && plan.monthly>0 && <p className="mt-1 text-xs text-emerald-700">Equivalent to ₹{Math.round(price/12).toLocaleString("en-IN")}/month, billed annually</p>}
            {live && !plan.business && plan.monthly>0
              ? <button type="button" disabled={!!busy || current===plan.name} onClick={() => buy(plan.name)} className={`mt-6 inline-flex min-h-11 items-center justify-center rounded-xl px-4 py-3 text-sm font-bold ${plan.badge ? "bg-accent-grad text-white shadow-md" : plan.monthly===0 ? "border border-line bg-surface-2 text-ink" : "border border-[#cdd2f6] bg-[#f4f4ff] text-[#4d58bd]"}`+" disabled:opacity-60"}>{current===plan.name ? "Your current plan" : busy===plan.name ? "Opening payment…" : "Choose "+plan.name}</button>
              :             <a href={plan.monthly===0 ? "/login?mode=register" : plan.business ? "mailto:hello@crosslore.com?subject="+encodeURIComponent("Crosslore "+plan.name+" plan") : "mailto:hello@crosslore.com?subject="+encodeURIComponent("Crosslore "+plan.name+" early access")} className={`mt-6 inline-flex min-h-11 items-center justify-center rounded-xl px-4 py-3 text-sm font-bold ${plan.badge ? "bg-accent-grad text-white shadow-md" : plan.monthly===0 ? "border border-line bg-surface-2 text-ink" : "border border-[#cdd2f6] bg-[#f4f4ff] text-[#4d58bd]"}`}>{plan.cta}</a>}
            <div className="my-6 h-px bg-line"/>
            <p className="mb-3 text-xs font-bold uppercase tracking-[.1em] text-muted">What's included</p>
            <ul className="space-y-3">{plan.features.map(feature=><li key={feature} className="flex gap-2.5 text-sm leading-5 text-soft"><span className="mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-emerald-50 text-xs font-bold text-emerald-700">✓</span>{feature}</li>)}</ul>
          </article>;
        })}
      </section>

      <section className="mt-12 grid gap-5 rounded-3xl border border-line bg-white p-6 sm:grid-cols-2 sm:p-8">
        <div><p className="text-xs font-bold uppercase tracking-[.12em] text-accent-ink">Marketplace</p><h2 className="mt-2 text-2xl font-extrabold text-ink">Pay only when you transact.</h2><p className="mt-2 text-sm leading-6 text-soft">Course, workshop and professional-service transactions may carry a clearly disclosed platform commission. The rate will be shown before a seller publishes or a buyer pays.</p></div>
        <div className="rounded-2xl bg-surface-2 p-5"><p className="text-sm font-bold text-ink">Designed to stay accessible</p><p className="mt-2 text-sm leading-6 text-soft">Core networking, basic messaging and community participation remain free. Paid plans add optional productivity, discovery and organisation tools — they do not gatekeep the network.</p></div>
      </section>
      <p className="mx-auto mt-8 max-w-3xl text-center text-xs leading-5 text-muted">Pricing and included features are proposed launch plans and may change. Paid subscriptions and recurring billing are not yet available on this website. No payment will be collected through this page. Business plans can contact the Crosslore team to discuss early access.</p>
    </main>
    <SiteFooter/>
  </div>;
}
