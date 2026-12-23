"use client";
import { T } from "@/lib/i18n";
import { LanguageSwitcher } from "@/lib/i18n";
import Logo from "@/components/Logo";

const cols: { title: string; links: [string, string][] }[] = [
  { title: "Product", links: [["Discover people", "/discover"], ["Crosslore Connect (AI)", "/connect"], ["Hire a pro", "/gigs"], ["Ask the network", "/ask"], ["Learn", "/learn"]] },
  { title: "For", links: [["Professionals", "/login?mode=register"], ["Learners", "/login?mode=register"], ["Course providers", "/learn"], ["Organisations", "/institutions"], ["Recruiters", "/pricing"]] },
  { title: "Company", links: [["About the founder", "/about"], ["Investors", "/investors"], ["Pricing", "/pricing"], ["Insights", "/insights"], ["News", "/news"], ["Contact", "/contact"], ["Help", "/help"]] },
  { title: "Trust", links: [["Privacy", "/privacy"], ["Terms", "/terms"], ["Community guidelines", "/guidelines"], ["Trust & verification", "/trust"]] },
];

export default function SiteFooter() {
  return (
    <footer className="mt-16 border-t border-line bg-white">
      <div className="border-b border-line bg-[#f6f8b4]"><div className="mx-auto flex max-w-[1180px] flex-col justify-between gap-6 px-4 py-9 sm:px-6 md:flex-row md:items-end">
        <div><h2 className="text-2xl font-semibold tracking-tight"><T>Let’s build connections that matter.</T></h2><p className="mt-2 text-sm text-soft"><T>Questions, partnerships or feedback? Reach the founder directly.</T></p></div>
        <div className="grid gap-1.5 text-sm md:min-w-[340px]">
          <p className="font-semibold">Vaibhav Agarwal <span className="font-normal text-soft">· Founder, Crosslore</span></p>
          <a href="tel:+918669174054" className="text-soft hover:text-ink hover:underline">Phone: +91 86691 74054</a>
          <a href="mailto:agarwalvaibhav2801@gmail.com" className="text-soft hover:text-ink hover:underline">Email: agarwalvaibhav2801@gmail.com</a>
          <a href="/about" className="mt-1 font-semibold underline">About the founder ↗</a>
        </div>
      </div></div>
      <div className="mx-auto grid max-w-[1180px] gap-10 px-4 py-12 sm:px-6 md:grid-cols-[1.3fr_repeat(4,1fr)]">
        <div><Logo /><p className="mt-3 max-w-xs text-sm leading-6 text-soft"><T>A professional network for people in every kind of work, in every field, to meet, learn and build together.</T></p></div>
        {cols.map((c) => (
          <nav key={c.title} aria-label={c.title}>
            <h2 className="text-xs font-semibold text-muted"><T>{c.title}</T></h2>
            <ul className="mt-3 space-y-2">{c.links.map(([l, h]) => <li key={l}><a href={h} className="text-sm text-soft hover:text-ink hover:underline"><T>{l}</T></a></li>)}</ul>
          </nav>
        ))}
      </div>
      <div className="border-t border-line"><div className="mx-auto flex max-w-[1180px] flex-wrap items-center justify-between gap-2 px-4 py-4 text-xs text-muted sm:px-6"><span>© {new Date().getFullYear()} Crosslore. All rights reserved.</span><span className="flex items-center gap-4"><button type="button" onClick={() => window.dispatchEvent(new Event("crosslore:cookie-settings"))} className="hover:text-ink hover:underline">Cookie settings</button><LanguageSwitcher/></span></div></div>
    </footer>
  );
}
