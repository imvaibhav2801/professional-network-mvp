import type { Metadata } from "next";
import AppHeader from "@/components/AppHeader";
import SiteFooter from "@/components/SiteFooter";
import InvestorClient from "./InvestorClient";

export const metadata: Metadata = {
  title: "Investors | Crosslore",
  description: "Crosslore is a professional network for people in every kind of work. See what is built, how it will earn, where it is going, and get in touch.",
};

const built = [
  "Profiles with portfolios, services and rates, and photo galleries for non-office work",
  "Cross-industry discovery with an AI assistant that explains each match",
  "Connections, messaging, groups, events and collaboration rooms",
  "Jobs board, a Hire-a-pro board for local and freelance work, and saved-search alerts",
  "Mentor listings with scheduled sessions, skill swaps and an Ask-the-network board",
  "Course-provider publishing with bulk import, tracked links and analytics",
  "Profile analytics, trust and verification, blocking and reporting",
  "Google sign-in, email digests and a hosted, tested backend",
];
const revenue: [string, string][] = [
  ["Individual subscriptions", "Premium (₹299 a month) and Pro (₹699 a month) add analytics, visibility and professional tools."],
  ["Recruiters and agencies", "A hiring workspace with talent search and outreach tools (₹4,999 a month)."],
  ["Organisations", "A home for institutions and communities with member and event tools (₹2,499 a month)."],
  ["Course providers", "Free publishing today, with paid promotion and richer analytics planned."],
  ["Local work", "A service fee on Hire-a-pro jobs once payments are added."],
];
const roadmap: [string, string][] = [
  ["Now", "Harden the core: reliability, moderation and onboarding. Grow the first communities."],
  ["Next", "Turn on payments for subscriptions. Add push notifications and a mobile app."],
  ["Later", "Verified credentials, escrow for local jobs, an API for course providers and employers."],
];

export default function InvestorsPage() {
  return (
    <main className="cl-page min-h-screen text-ink">
      <AppHeader active="/investors" />
      <div className="mx-auto max-w-[1000px] px-4 sm:px-6">
        <section className="py-14">
          <p className="text-sm font-semibold text-soft">Investors</p>
          <h1 className="mt-2 max-w-3xl text-4xl font-semibold leading-[1.1] tracking-tight sm:text-5xl">A professional network for the whole workforce.</h1>
          <p className="mt-5 max-w-2xl text-lg leading-8 text-soft">Crosslore connects professionals and learners from the same or different industries, so a nurse can meet a designer, a plumber can find work and a student can find a mentor, in one place.</p>
          <div className="mt-7 flex flex-wrap gap-3"><a href="#contact" className="rounded-full bg-ink px-6 py-3 text-sm font-semibold text-white hover:bg-[#2a2a2a]">Get in touch</a><a href="/about" className="rounded-full border border-line bg-white px-6 py-3 text-sm font-semibold hover:bg-surface-2">Meet the founder</a></div>
        </section>

        <InvestorClient part="stats" />

        <section className="grid gap-8 py-12 md:grid-cols-2" aria-labelledby="why">
          <div><h2 id="why" className="text-2xl font-semibold tracking-tight">The problem</h2><p className="mt-3 leading-7 text-soft">Professional networks are organised around job titles, degrees and one industry at a time. That leaves out people in trades, local services and informal work, and it makes it hard for people in different fields to find each other, even when they could help each other.</p></div>
          <div><h2 className="text-2xl font-semibold tracking-tight">Our approach</h2><p className="mt-3 leading-7 text-soft">Describe what you need in plain words and Crosslore finds people across fields, with the reasons shown. Profiles work for a portfolio or a photo gallery of finished jobs, not only a résumé. Collaboration, mentoring and hiring live in the same place.</p></div>
        </section>

        <section className="py-6" aria-labelledby="built">
          <h2 id="built" className="text-2xl font-semibold tracking-tight">What is built today</h2>
          <ul className="mt-5 grid gap-3 sm:grid-cols-2">{built.map((b) => <li key={b} className="flex gap-3 rounded-xl border border-line bg-white p-4 text-sm leading-6 text-soft shadow-sm"><span aria-hidden className="mt-2 h-1.5 w-1.5 shrink-0 rounded-full bg-ink" />{b}</li>)}</ul>
        </section>

        <section className="py-12" aria-labelledby="rev">
          <h2 id="rev" className="text-2xl font-semibold tracking-tight">How Crosslore will earn</h2>
          <p className="mt-2 text-sm text-muted">Prices are the planned launch prices. Checkout is not switched on yet, and there is no revenue to report.</p>
          <dl className="mt-5 divide-y divide-line overflow-hidden rounded-2xl border border-line bg-white shadow-sm">{revenue.map(([t, d]) => <div key={t} className="grid gap-1 p-5 sm:grid-cols-[240px_1fr] sm:gap-6"><dt className="font-semibold">{t}</dt><dd className="text-sm leading-6 text-soft">{d}</dd></div>)}</dl>
        </section>

        <section className="py-6" aria-labelledby="road">
          <h2 id="road" className="text-2xl font-semibold tracking-tight">Where we are going</h2>
          <ol className="mt-5 grid gap-4 md:grid-cols-3">{roadmap.map(([t, d]) => <li key={t} className="rounded-2xl border border-line bg-white p-5 shadow-sm"><span className="rounded-full bg-[#f4ff3c] px-3 py-1 text-xs font-bold">{t}</span><p className="mt-3 text-sm leading-6 text-soft">{d}</p></li>)}</ol>
        </section>

        <section className="py-12" aria-labelledby="team">
          <h2 id="team" className="text-2xl font-semibold tracking-tight">Team</h2>
          <div className="mt-5 rounded-2xl border border-line bg-white p-6 shadow-sm"><p className="font-semibold">Vaibhav Agarwal <span className="font-normal text-muted">· Founder</span></p><p className="mt-2 max-w-2xl text-sm leading-6 text-soft">Vaibhav designed and built Crosslore end to end. <a href="/about" className="font-semibold underline">Read the founder story</a>.</p></div>
        </section>

        <InvestorClient part="form" />

        <p className="mt-10 text-xs leading-5 text-muted">This page is for information only. It is not an offer to sell, or a request to buy, any security. Statements about plans and pricing are intentions and may change. Platform numbers above are live counts from the product, not projections.</p>
      </div>
      <SiteFooter />
    </main>
  );
}
