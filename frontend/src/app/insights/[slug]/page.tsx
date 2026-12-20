import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { insights } from "../content";

export const dynamicParams = false;
export function generateStaticParams() { return insights.map((item) => ({ slug: item.slug })); }
export async function generateMetadata({ params }: { params: Promise<{ slug: string }> }): Promise<Metadata> {
  const { slug } = await params;
  const item = insights.find((entry) => entry.slug === slug);
  if (!item) return { title: "Guide not found | Crosslore" };
  return {
    title: item.title,
    description: item.description,
    alternates: { canonical: `https://crosslore.vercel.app/insights/${item.slug}` },
    openGraph: { title: item.title, description: item.description, type: "article", siteName: "Crosslore" },
  };
}
export default async function InsightArticle({ params }: { params: Promise<{ slug: string }> }) {
  const { slug } = await params;
  const item = insights.find((entry) => entry.slug === slug);
  if (!item) notFound();
  return <main className="min-h-screen bg-[var(--background)] text-[var(--foreground)]">
    <header className="border-b border-[var(--border)]"><div className="mx-auto flex max-w-3xl items-center justify-between px-5 py-5"><Link href="/" className="font-bold tracking-tight">crosslore.</Link><Link href="/insights" className="text-sm font-semibold">All insights</Link></div></header>
    <article className="mx-auto max-w-3xl px-5 py-14">
      <Link href="/insights" className="text-sm font-semibold underline underline-offset-4">← Crosslore Insights</Link>
      <p className="mt-9 text-xs font-bold uppercase tracking-[.18em] text-[var(--muted-foreground)]">{item.category} · {item.readTime}</p>
      <h1 className="mt-4 text-4xl font-bold leading-tight tracking-tight sm:text-5xl">{item.title}</h1>
      <p className="mt-6 text-lg leading-8 text-[var(--muted-foreground)]">{item.description}</p>
      <div className="mt-10 space-y-9">
        {item.sections.map(([heading, body]) => <section key={heading}><h2 className="text-2xl font-bold tracking-tight">{heading}</h2><p className="mt-3 text-base leading-8">{body}</p></section>)}
      </div>
      <aside className="mt-12 rounded-2xl border border-[var(--border)] p-6"><h2 className="text-lg font-bold">Put an idea into practice</h2><p className="mt-2 text-sm leading-6 text-[var(--muted-foreground)]">Crosslore helps people discover professional perspectives, communities and potential collaborators across disciplines.</p><Link href="/discover" className="mt-4 inline-flex text-sm font-semibold underline underline-offset-4">Explore Crosslore →</Link></aside>
      <p className="mt-8 text-xs leading-6 text-[var(--muted-foreground)]">Educational information only. Examples are general and should be adapted to your circumstances. Crosslore does not guarantee employment, client work, competition selection or collaboration outcomes.</p>
    </article>
  </main>;
}
