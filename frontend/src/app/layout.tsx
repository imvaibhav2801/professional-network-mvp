import type { Metadata, Viewport } from "next";
import "./globals.css";
import NavigationProgress from "@/components/NavigationProgress";
import ActivityTracker from "@/components/ActivityTracker";

const siteUrl = "https://crosslore-git-main-heeben.vercel.app";

export const metadata: Metadata = {
  metadataBase: new URL(siteUrl),
  title: {
    default: "Crosslore | AI-Powered Professional Network & Discovery Platform",
    template: "%s | Crosslore",
  },
  description: "Crosslore is an AI-powered professional ecosystem to discover people, find experts and service providers, build collaborations, join communities, explore opportunities and connect across industries.",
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
    title: "Crosslore | AI-Powered Professional Network & Discovery Platform",
    description: "Discover professionals, creators, freelancers, mentors and service providers. Build meaningful collaborations across every industry.",
  },
  twitter: {
    card: "summary",
    title: "Crosslore | AI-Powered Professional Network",
    description: "Discover people, expertise and opportunities across every field.",
  },
};

export const viewport: Viewport = { themeColor: "#050505", colorScheme: "light" };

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
      },
    ],
  };

  return <html lang="en"><head>
    <link rel="preconnect" href="https://fonts.googleapis.com"/>
    <link rel="preconnect" href="https://fonts.gstatic.com" crossOrigin="anonymous"/>
    <link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@500;600;700;800&display=swap"/>
    <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify(structuredData).replace(/</g, "\\u003c") }}/>
  </head><body><NavigationProgress/><ActivityTracker/>{children}</body></html>;
}
