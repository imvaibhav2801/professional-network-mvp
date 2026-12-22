"use client";
import { T } from "@/lib/i18n";
import { Icon } from "@/components/Icon";

const steps = [
  ["Tell us who you need", "Describe a skill, a problem or a kind of person in plain words. No filters or job titles needed."],
  ["See why they fit", "Crosslore matches across industries and explains each match: shared skills, interests and goals."],
  ["Connect and build", "Message, join a collaboration room, book a mentor session or hire for a job, all in one place."],
];
const audiences: [string, string, string][] = [
  ["briefcase", "Professionals", "Show your work, grow your network and find opportunities beyond your own industry."],
  ["book", "Learners", "Find mentors, study groups and courses, and build a profile before your first job."],
  ["award", "Tradespeople and freelancers", "List services and rates, show a photo gallery of your work and get hired for local jobs."],
  ["grid", "Course providers", "Publish courses with tracked links and see which ones people actually open."],
  ["users", "Organisations", "Give your institution or company a home, and find talent and partners."],
];
const features: [string, string, string][] = [
  ["sparkles", "Cross-industry matching", "Ask in plain language. Every match comes with the reasons behind it."],
  ["share", "Collaboration rooms", "Chat, tasks, shared links and video calls for every project or study group."],
  ["users", "Mentors and skill swaps", "Opt in as a mentor, request sessions, or trade skills with someone."],
  ["briefcase", "Jobs, gigs and alerts", "Save a search and get notified when something new matches."],
  ["eye", "Profile analytics", "See who views your profile and what to improve next."],
  ["check", "Trust and verification", "Verified claims, blocking and reporting, and clear community rules."],
];

export default function LandingSections() {
  return (
    <div className="mx-auto max-w-[1180px] px-4 sm:px-6">
      <section className="py-16" aria-labelledby="how">
        <h2 id="how" className="text-3xl font-semibold tracking-tight"><T>How Crosslore works</T></h2>
        <p className="mt-2 max-w-xl text-soft"><T>From a plain-language request to a real conversation in three steps.</T></p>
        <ol className="mt-8 grid gap-4 md:grid-cols-3">{steps.map(([t, d], i) => (
          <li key={t} className="rounded-2xl border border-line bg-white p-6 shadow-sm"><span className="flex h-8 w-8 items-center justify-center rounded-full bg-[#f4ff3c] text-sm font-bold text-ink">{i + 1}</span><h3 className="mt-4 text-lg font-semibold"><T>{t}</T></h3><p className="mt-1.5 text-sm leading-6 text-soft"><T>{d}</T></p></li>
        ))}</ol>
      </section>

      <section className="py-4" aria-labelledby="who">
        <h2 id="who" className="text-3xl font-semibold tracking-tight"><T>Built for everyone who works or learns</T></h2>
        <p className="mt-2 max-w-xl text-soft"><T>Most professional networks are built for office careers. Crosslore is for the whole workforce.</T></p>
        <ul className="mt-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">{audiences.map(([ic, t, d]) => (
          <li key={t} className="flex gap-4 rounded-2xl border border-line bg-white p-5 shadow-sm"><span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-ink text-[#f4ff3c]"><Icon name={ic} size={19} /></span><div><h3 className="font-semibold"><T>{t}</T></h3><p className="mt-1 text-sm leading-6 text-soft"><T>{d}</T></p></div></li>
        ))}</ul>
      </section>

      <section className="py-16" aria-labelledby="feat">
        <h2 id="feat" className="text-3xl font-semibold tracking-tight"><T>Everything in one place</T></h2>
        <div className="mt-8 grid gap-px overflow-hidden rounded-2xl border border-line bg-line sm:grid-cols-2 lg:grid-cols-3">{features.map(([ic, t, d]) => (
          <div key={t} className="bg-white p-6"><Icon name={ic} size={20} className="text-ink" /><h3 className="mt-3 font-semibold"><T>{t}</T></h3><p className="mt-1 text-sm leading-6 text-soft"><T>{d}</T></p></div>
        ))}</div>
      </section>

      <section className="cl-on-dark mb-4 rounded-3xl bg-ink px-6 py-12 text-center sm:px-12" aria-labelledby="cta">
        <h2 id="cta" className="mx-auto max-w-2xl text-3xl font-semibold tracking-tight text-white"><T>Join people building across every field.</T></h2>
        <p className="mx-auto mt-3 max-w-lg text-sm leading-6 text-white/70"><T>Free to join. Create your profile in a few minutes.</T></p>
        <div className="mt-7 flex flex-wrap justify-center gap-3"><a href="/login?mode=register" className="rounded-full bg-[#f4ff3c] px-6 py-3 text-sm font-semibold text-ink hover:bg-[#fbff7a]"><T>Create free account</T></a><a href="/investors" className="rounded-full border border-white/30 px-6 py-3 text-sm font-semibold text-white hover:bg-white/10"><T>For investors</T></a></div>
      </section>
    </div>
  );
}
