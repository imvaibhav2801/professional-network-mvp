import PwaBoot from "@/components/PwaBoot";
import type { Metadata, Viewport } from "next";
import "./globals.css";
import NavigationProgress from "@/components/NavigationProgress";
import ActivityTracker from "@/components/ActivityTracker";
import { I18nProvider } from "@/lib/i18n";
import ThemeKeeper from "@/components/ThemeKeeper";

const siteUrl = "https://crosslore.vercel.app";

export const metadata: Metadata = {
  metadataBase: new URL(siteUrl),
  title: {
    default: "Crosslore — Discover Professionals, Build Collaborations & Grow",
    template: "%s | Crosslore",
  },
  description: "Discover professionals, creators, freelancers, mentors and service providers across industries. Use AI-powered discovery to find expertise, build collaborations, join communities and explore opportunities on Crosslore.",
  keywords: ["professional networking", "discover professionals", "AI professional discovery", "freelancers", "creators", "professional collaboration", "career development", "professional communities"],
  alternates: { canonical: "/" },
  robots: { index: true, follow: true, googleBot: { index: true, follow: true, "max-image-preview": "large", "max-snippet": -1, "max-video-preview": -1 } },
  applicationName: "Crosslore",
  icons: {
    icon: [{ url: "/icon.svg", type: "image/svg+xml" }],
    shortcut: ["/icon.svg"],
    apple: [{ url: "/apple-icon.svg", type: "image/svg+xml" }],
  },
  manifest: "/manifest.webmanifest",
  openGraph: {
    type: "website",
    url: siteUrl,
    siteName: "Crosslore",
    title: "Crosslore — Discover Professionals & Build Cross-Industry Collaborations",
    description: "Find professionals, creators, freelancers, mentors and service providers. Discover expertise, join communities and turn shared interests into meaningful collaborations.",
  },
  twitter: {
    card: "summary",
    title: "Crosslore — Professional Discovery Across Every Field",
    description: "Discover people, expertise, communities and opportunities across every field.",
  },
};

export const viewport: Viewport = { themeColor: "#f0dc36", colorScheme: "light dark" };

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  const structuredData = {
    "@context": "https://schema.org",
    "@graph": [
      {
        "@type": "Organization",
        "@id": siteUrl + "/#organization",
        name: "Crosslore",
        url: siteUrl,
        description: "An AI-powered professional ecosystem for discovering people, expertise, communities, services and collaboration opportunities across industries.",
        founder: { "@type": "Person", name: "Vaibhav Agarwal", jobTitle: "Founder of Crosslore" },
      },
      {
        "@type": "WebSite",
        "@id": siteUrl + "/#website",
        name: "Crosslore",
        url: siteUrl,
        description: "AI-powered professional network and cross-industry discovery platform.",
        publisher: { "@id": siteUrl + "/#organization" },
        potentialAction: {
          "@type": "SearchAction",
          target: { "@type": "EntryPoint", urlTemplate: siteUrl + "/connect?q={search_term_string}" },
          "query-input": "required name=search_term_string",
        },
      },
      {
        "@type": "WebApplication",
        "@id": siteUrl + "/#app",
        name: "Crosslore",
        url: siteUrl,
        applicationCategory: "BusinessApplication",
        operatingSystem: "Web",
        description: "A professional discovery and collaboration platform for people across industries.",
        publisher: { "@id": siteUrl + "/#organization" },
      },
    ],
  };

  return <html lang="en" suppressHydrationWarning><head>
    <script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-3710136080354767" crossOrigin="anonymous"></script>
    <script dangerouslySetInnerHTML={{ __html: `(function(){try{var p=JSON.parse(localStorage.getItem("crosslore_preferences")||"{}");var t=p.appearance||"light";var d=t==="dark"||(t==="system"&&window.matchMedia("(prefers-color-scheme: dark)").matches);document.documentElement.dataset.theme=d?"dark":"light";}catch(e){document.documentElement.dataset.theme="light";}})();` }} />
    <link rel="preconnect" href="https://fonts.googleapis.com"/>
    <link rel="preconnect" href="https://fonts.gstatic.com" crossOrigin="anonymous"/>
    <link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@500;600;700;800&display=swap"/>
    <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify(structuredData).replace(/</g, "\\u003c") }}/>
  </head><body><I18nProvider><ThemeKeeper/><NavigationProgress/><ActivityTracker/>{children}<PwaBoot/></I18nProvider></body></html>;
}
