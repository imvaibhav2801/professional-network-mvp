import type { Metadata } from "next";
import Logo from "@/components/Logo";
import SiteFooter from "@/components/SiteFooter";
import FounderSection from "@/components/FounderSection";

export const metadata: Metadata = {
  title: "About Crosslore | A Professional Discovery & Collaboration Network",
  description: "Learn why Crosslore exists: to help students, professionals, creators, freelancers, agencies and service providers discover one another and collaborate across industries.",
  alternates: { canonical: "https://crosslore.vercel.app/about" },
  openGraph: {
    title: "About Crosslore and its founder",
    description: "The mission, product philosophy and founder story behind Crosslore.",
    url: "https://crosslore.vercel.app/about",
    siteName: "Crosslore",
    type: "profile",
  },
};

export default function AboutPage() {
  return (
    <main className="cl-page min-h-screen text-ink">
      <header className="cl-page-header sticky top-0 z-30 border-b border-line">
        <div className="mx-auto flex h-[66px] max-w-[1386px] items-center justify-between px-4 sm:px-7">
          <Logo />
          <a href="/" className="text-sm font-semibold text-accent-ink">← Back to Crosslore</a>
        </div>
      </header>
      <section className="mx-auto max-w-[1386px] px-4 pb-10 pt-14 sm:px-7">
        <p className="text-xs font-bold uppercase tracking-[.18em] text-muted">About Crosslore</p>
        <h1 className="mt-4 max-w-4xl text-4xl font-extrabold leading-tight tracking-tight text-ink sm:text-6xl">A professional world where different fields can find each other.</h1>
        <p className="mt-6 max-w-3xl text-lg leading-8 text-soft">Crosslore is a professional discovery and collaboration platform built for more than one industry or career path. It brings students, experienced professionals, freelancers, creators, mentors, agencies, institutions and local service providers into one searchable ecosystem.</p>
        <div className="mt-8 grid gap-4 sm:grid-cols-3">
          <article className="rounded-2xl border border-line bg-surface p-5"><h2 className="font-bold text-ink">Discover expertise</h2><p className="mt-2 text-sm leading-6 text-soft">Search by skills, interests, profession and the problem you are trying to solve—not only by job title.</p></article>
          <article className="rounded-2xl border border-line bg-surface p-5"><h2 className="font-bold text-ink">Build together</h2><p className="mt-2 text-sm leading-6 text-soft">Find collaborators, exchange knowledge, join communities and turn an introduction into a practical next step.</p></article>
          <article className="rounded-2xl border border-line bg-surface p-5"><h2 className="font-bold text-ink">Keep growing</h2><p className="mt-2 text-sm leading-6 text-soft">Explore opportunities, professional resources and AI-assisted guidance while keeping people—not algorithms—in control.</p></article>
        </div>
      </section>
      <FounderSection />
      <SiteFooter />
    </main>
  );
}
