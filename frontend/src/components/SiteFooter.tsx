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
      <div className="mx-auto grid max-w-[1180px] gap-10 px-4 py-12 sm:px-6 md:grid-cols-[1.3fr_repeat(4,1fr)]">
        <div><Logo /><p className="mt-3 max-w-xs text-sm leading-6 text-soft">A professional network for people in every kind of work, in every field, to meet, learn and build together.</p></div>
        {cols.map((c) => (
          <nav key={c.title} aria-label={c.title}>
            <h2 className="text-xs font-semibold text-muted">{c.title}</h2>
            <ul className="mt-3 space-y-2">{c.links.map(([l, h]) => <li key={l}><a href={h} className="text-sm text-soft hover:text-ink hover:underline">{l}</a></li>)}</ul>
          </nav>
        ))}
      </div>
      <div className="border-t border-line"><div className="mx-auto flex max-w-[1180px] flex-wrap items-center justify-between gap-2 px-4 py-4 text-xs text-muted sm:px-6"><span>© {new Date().getFullYear()} Crosslore. All rights reserved.</span><span>Built in India for the world’s workforce.</span></div></div>
    </footer>
  );
}
