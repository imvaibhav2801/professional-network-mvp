"use client";

import AppHeader from "@/components/AppHeader";

const areas = [
  {eyebrow:"DISCOVER",title:"Find the right people",description:"Search across professions, skills and locations. Describe what you need in natural language and explore relevant matches.",href:"/connect",action:"Open AI Connect",tags:["AI matchmaking","People discovery"]},
  {eyebrow:"BUILD",title:"Create something together",description:"Publish a project, explain the skills you need and invite people from completely different industries to collaborate.",href:"/collaboration",action:"Explore collaborations",tags:["Project teams","Co-founders"]},
  {eyebrow:"OPPORTUNITY",title:"Turn skills into opportunities",description:"Find freelance work, paid projects, internships and meaningful ways to contribute.",href:"/opportunities",action:"Browse opportunities",tags:["Projects","Work"]},
  {eyebrow:"SERVICES",title:"Offer what you do best",description:"Showcase your services and connect with people looking for specialists, creators and independent professionals.",href:"/gigs",action:"Explore services",tags:["Freelancers","Creators"]},
  {eyebrow:"LEARN",title:"Learn from people, not just courses",description:"Discover courses, mentors, learning partners and skill exchanges across communities.",href:"/learn",action:"Explore learning",tags:["Courses","Mentorship"]},
  {eyebrow:"COMMUNITY",title:"Find your people",description:"Join communities, institutions and interest groups where members share knowledge and opportunities.",href:"/hub",action:"Visit communities",tags:["Groups","Institutions"]},
  {eyebrow:"SHOWCASE",title:"Make your work visible",description:"Build a professional identity around real projects, creative work, experience and achievements.",href:"/profile/me",action:"View your profile",tags:["Portfolio","Projects"]},
  {eyebrow:"TRUST",title:"Build a reputation that means something",description:"Strengthen your profile with verification requests, recommendations and evidence of your work.",href:"/trust",action:"Explore verification",tags:["Verification","Credibility"]},
  {eyebrow:"GROW",title:"Plan your next move",description:"Get career guidance, understand your progress and find practical next steps for your professional growth.",href:"/career-assistant",action:"Open growth assistant",tags:["Career guidance","Progress"]},
  {eyebrow:"GATHER",title:"Meet beyond the feed",description:"Discover events, workshops, competitions and project meetups hosted by people and communities.",href:"/hub",action:"Find events",tags:["Events","Workshops"]},
];

const paths = [
  ["I need a designer for my startup","/connect?q=I%20need%20a%20designer%20for%20my%20startup"],
  ["Find a mentor in product management","/connect?q=Find%20a%20mentor%20in%20product%20management"],
  ["I want to join a creative project","/collaboration"],
  ["Find courses in a new skill","/learn"],
];

export default function CrossloreWorldPage(){
  return <main className="min-h-screen bg-transparent text-ink">
    <AppHeader/>
    <div className="mx-auto max-w-6xl px-4 py-10 sm:px-6">
      <section className="overflow-hidden rounded-[28px] bg-[#111827] px-6 py-10 text-white sm:px-10 sm:py-14">
        <p className="text-xs font-bold tracking-[.22em] text-[#c5d2ff]">THE CROSSLORE ECOSYSTEM</p>
        <h1 className="mt-4 max-w-3xl text-4xl font-semibold tracking-tight sm:text-6xl">Your next connection could change what comes next.</h1>
        <p className="mt-5 max-w-2xl text-sm leading-7 text-slate-300">Discover people, exchange knowledge, find opportunities and build things together. One professional identity, many ways to move forward.</p>
        <div className="mt-8 flex flex-wrap gap-3">
          <a href="/connect" className="rounded-full bg-white px-5 py-3 text-sm font-semibold text-slate-950">Find someone with AI</a>
          <a href="/collaboration" className="rounded-full border border-white/30 px-5 py-3 text-sm font-semibold text-white hover:bg-white/10">Start a collaboration</a>
        </div>
      </section>
      <section className="mt-10">
        <div className="flex flex-wrap items-end justify-between gap-3"><div><p className="text-xs font-bold tracking-[.16em] text-muted">EXPLORE THE PLATFORM</p><h2 className="mt-2 text-2xl font-semibold tracking-tight sm:text-3xl">Everything connects here.</h2></div><p className="max-w-md text-sm leading-6 text-muted">Choose what you want to do today. Each space is designed to turn discovery into a useful next step.</p></div>
        <div className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {areas.map((item,index)=><article key={item.title} className="flex min-h-[245px] flex-col rounded-2xl border border-line bg-surface p-5 transition hover:-translate-y-0.5 hover:shadow-lg">
            <div className="flex items-center justify-between"><span className="text-[10px] font-bold tracking-[.18em] text-muted">{item.eyebrow}</span><span className="text-xs text-muted">0{index+1}</span></div>
            <h3 className="mt-5 text-lg font-semibold">{item.title}</h3><p className="mt-2 flex-1 text-sm leading-6 text-muted">{item.description}</p>
            <div className="mt-4 flex flex-wrap gap-2">{item.tags.map(tag=><span key={tag} className="rounded-full bg-surface-2 px-2.5 py-1 text-[11px] text-soft">{tag}</span>)}</div>
            <a href={item.href} className="mt-5 inline-flex items-center gap-2 text-sm font-semibold text-ink hover:underline">{item.action}<span aria-hidden>→</span></a>
          </article>)}
        </div>
      </section>
      <section className="mt-10 rounded-2xl border border-line bg-surface p-6 sm:p-8">
        <p className="text-xs font-bold tracking-[.16em] text-muted">START WITH A GOAL</p><h2 className="mt-2 text-2xl font-semibold">What are you trying to do?</h2><p className="mt-2 text-sm text-muted">Jump straight into a common Crosslore journey.</p>
        <div className="mt-5 flex flex-wrap gap-2">{paths.map(([label,href])=><a key={label} href={href} className="rounded-full border border-line px-4 py-2.5 text-sm font-medium text-soft transition hover:border-ink hover:text-ink">{label} ↗</a>)}</div>
      </section>
      <p className="mx-auto mt-8 max-w-3xl text-center text-xs leading-6 text-muted">Crosslore is built around meaningful professional relationships. Recommendations and verification indicators should be based on profile information, member activity and reviewed evidence—not purchased popularity.</p>
    </div>
  </main>;
}
