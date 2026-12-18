import type { Metadata, Viewport } from "next";
import "./globals.css";

const siteUrl = "https://crosslore.com";

export const metadata: Metadata = {
  metadataBase: new URL(siteUrl),
  title: {
    default: "Crosslore — Different worlds. Shared possibilities.",
    template: "%s | Crosslore",
  },
  description: "Meet people beyond your industry. Discover expertise, build meaningful collaborations, join communities and find opportunities across every field.",
  applicationName: "Crosslore",
  openGraph: {
    type: "website",
    url: siteUrl,
    siteName: "Crosslore",
    title: "Crosslore — Different worlds. Shared possibilities.",
    description: "A global ecosystem to discover people, exchange knowledge and build meaningful collaborations.",
  },
  twitter: {
    card: "summary_large_image",
    title: "Crosslore — Different worlds. Shared possibilities.",
    description: "Discover people, expertise and opportunities across every field.",
  },
};

export const viewport: Viewport = { themeColor: "#050505", colorScheme: "light" };

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return <html lang="en"><head>
    <link rel="preconnect" href="https://fonts.googleapis.com"/>
    <link rel="preconnect" href="https://fonts.gstatic.com" crossOrigin="anonymous"/>
    <link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@500;600;700;800&display=swap"/>
  </head><body>{children}</body></html>;
}
