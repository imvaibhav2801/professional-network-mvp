import type { Metadata } from "next";
import { notFound } from "next/navigation";
import AppHeader from "@/components/AppHeader";
import SiteFooter from "@/components/SiteFooter";
import { API_BASE, SITE, ldJson } from "@/lib/seo";

type Job = { id: number; title: string; company: string; location: string; employment_type: string; workplace_type: string; description: string; skills: string[]; apply_url: string; created_at: string };

async function load(id: string): Promise<Job | null> {
  if (!/^\d+$/.test(id)) return null;
  try {
    const r = await fetch(`${API_BASE}/api/v1/professional/jobs/${id}`, { next: { revalidate: 900 } });
    return r.ok ? ((await r.json()) as Job) : null;
  } catch { return null; }
}

export async function generateMetadata({ params }: { params: Promise<{ id: string }> }): Promise<Metadata> {
  const { id } = await params;
  const j = await load(id);
  if (!j) return { title: "Job not found", robots: { index: false, follow: true } };
  const title = `${j.title} at ${j.company}`;
  const description = `${[j.employment_type, j.workplace_type, j.location].filter(Boolean).join(" · ")}. ${j.description.replace(/\s+/g, " ").slice(0, 120)}`.slice(0, 158);
  return { title, description, alternates: { canonical: `${SITE}/jobs/${id}` }, openGraph: { title, description, url: `${SITE}/jobs/${id}`, type: "article", siteName: "Crosslore" }, twitter: { card: "summary", title, description } };
}

const EMPLOYMENT: Record<string, string> = { "full-time": "FULL_TIME", "part-time": "PART_TIME", contract: "CONTRACTOR", internship: "INTERN", temporary: "TEMPORARY", freelance: "CONTRACTOR" };

export default async function JobPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const j = await load(id);
  if (!j) notFound();
  const remote = /remote/i.test(j.workplace_type) || /^remote$/i.test(j.location.trim());
  const posted = new Date(j.created_at.endsWith("Z") || /[+-]\d\d:\d\d$/.test(j.created_at) ? j.created_at : j.created_at + "Z");
  const ld = {
    "@context": "https://schema.org", "@type": "JobPosting", title: j.title, description: j.description.replace(/\n/g, "<br/>"),
    datePosted: posted.toISOString().slice(0, 10), validThrough: new Date(posted.getTime() + 60 * 864e5).toISOString(),
    employmentType: EMPLOYMENT[j.employment_type.trim().toLowerCase()] || "OTHER",
    hiringOrganization: { "@type": "Organization", name: j.company },
    ...(remote ? { jobLocationType: "TELECOMMUTE", applicantLocationRequirements: { "@type": "Country", name: "India" } } : {}),
    ...(j.location && !/^remote$/i.test(j.location.trim()) ? { jobLocation: { "@type": "Place", address: { "@type": "PostalAddress", addressLocality: j.location } } } : {}),
    ...(j.skills?.length ? { skills: j.skills.join(", ") } : {}),
    directApply: false, url: `${SITE}/jobs/${id}`,
  };
  const external = /^https?:\/\//i.test(j.apply_url) ? j.apply_url : "";
  return (
    <div className="min-h-screen text-ink">
      <AppHeader active="/jobs" />
      <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: ldJson(ld) }} />
      <main className="mx-auto max-w-2xl px-4 py-10">
        <nav aria-label="Breadcrumb" className="text-xs text-muted"><a href="/jobs" className="hover:underline">Jobs</a> / <span>{j.company}</span></nav>
        <h1 className="mt-3 text-3xl font-semibold tracking-tight">{j.title}</h1>
        <p className="mt-1 text-[1rem] font-medium text-soft">{j.company}</p>
        <p className="mt-1 text-sm text-muted">{[j.location, j.workplace_type, j.employment_type].filter(Boolean).join(" · ")} · Posted {posted.toLocaleDateString("en-IN", { day: "numeric", month: "short", year: "numeric" })}</p>
        <div className="mt-5 flex flex-wrap gap-2">
          {external && <a href={external} target="_blank" rel="noopener noreferrer nofollow" className="rounded-lg bg-accent-grad px-5 py-2.5 text-sm font-semibold">Apply on the company site</a>}
          <a href={`/login?next=${encodeURIComponent("/jobs")}`} className="rounded-lg border border-line bg-surface px-5 py-2.5 text-sm font-semibold">{external ? "Sign in to track applications" : "Sign in to apply"}</a>
        </div>
        <section className="mt-8"><h2 className="text-lg font-semibold">About the role</h2><p className="mt-2 whitespace-pre-line text-sm leading-7 text-soft">{j.description}</p></section>
        {j.skills?.length > 0 && <section className="mt-6"><h2 className="text-lg font-semibold">Skills</h2><ul className="mt-2 flex flex-wrap gap-2">{j.skills.map((s) => <li key={s} className="rounded-full border border-line bg-surface px-3 py-1 text-xs font-medium">{s}</li>)}</ul></section>}
        <p className="mt-10 text-sm"><a href="/jobs" className="font-semibold underline">See all open jobs</a></p>
      </main>
      <SiteFooter />
    </div>
  );
}
