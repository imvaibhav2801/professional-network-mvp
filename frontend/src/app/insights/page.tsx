import type { Metadata } from "next";
import Link from "next/link";
import { insights } from "./content";

export const metadata: Metadata = {
  title: "Crosslore Insights | Practical guides for work and collaboration",
  description: "Original practical guides on professional development, portfolios, collaboration, independent work and evaluating opportunities.",
  alternates: { canonical: "https://crosslore.vercel.app/insights" },
};

export default function InsightsPage() {
  return <main className="min-h-screen bg-[var(--background)] text-[var(--foreground)]">
    <header className="border-b border-[var(--border)]"><div className="mx-auto flex max-w-5xl items-center justify-between px-5 py-5"><Link href="/" className="font-bold tracking-tight">crosslore.</Link><Link href="/" className="text-sm font-semibold">← Home</Link></div></header>
    <div className="mx-auto max-w-5xl px-5 py-14">
      <p className="text-sm font-bold uppercase tracking-[.18em] text-[var(--muted-foreground)]">Knowledge & perspectives</p>
      <h1 className="mt-3 max-w-3xl text-4xl font-bold tracking-tight sm:text-5xl">Ideas for building meaningful professional connections.</h1>
      <p className="mt-5 max-w-2xl text-base leading-7 text-[var(--muted-foreground)]">Practical, independently written guides from Crosslore on developing your work, finding collaborators and evaluating opportunities. We focus on clear steps, honest expectations and useful questions.</p>
      <div className="mt-12 grid gap-5 md:grid-cols-2">
        {insights.map((item) => <article key={item.slug} className="rounded-2xl border border-[var(--border)] p-6">
          <p className="text-xs font-semibold uppercase tracking-wider text-[var(--muted-foreground)]">{item.category} · {item.readTime}</p>
          <h2 className="mt-3 text-xl font-bold leading-snug">{item.title}</h2>
          <p className="mt-3 text-sm leading-6 text-[var(--muted-foreground)]">{item.description}</p>
          <Link href={`/insights/${item.slug}`} className="mt-5 inline-flex font-semibold text-sm underline underline-offset-4">Read the guide →</Link>
        </article>)}
      </div>
      <p className="mt-12 border-t border-[var(--border)] pt-6 text-sm leading-6 text-[var(--muted-foreground)]">These guides are general educational information, not legal, financial, career-placement or professional advice. Verify details independently before acting on an opportunity.</p>
    </div>
  </main>;
}
