import type { Metadata } from "next";
import Logo from "@/components/Logo";
import FounderSection from "@/components/FounderSection";

export const metadata: Metadata = {
  title: "About Crosslore",
  description: "Crosslore helps people from different industries meet, exchange knowledge and collaborate. Meet the founder.",
};

export default function AboutPage() {
  return (
    <main className="cl-page min-h-screen text-ink">
      <header className="cl-page-header sticky top-0 z-30 border-b border-line">
        <div className="mx-auto flex h-[66px] max-w-[1386px] items-center justify-between px-4 sm:px-7">
          <Logo />
          <a href="/" className="text-sm font-semibold text-accent-ink">Back to Crosslore</a>
        </div>
      </header>
      <FounderSection />
    </main>
  );
}
