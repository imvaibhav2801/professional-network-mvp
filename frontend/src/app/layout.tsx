import type { Metadata, Viewport } from "next";
import "./globals.css";
export const metadata: Metadata = {
 title: "Crosslore — Different worlds. Shared possibilities.",
 description: "Meet people beyond your industry. Exchange knowledge, discover complementary expertise and build meaningful collaborations.",
};
export const viewport: Viewport = { themeColor: "#050505", colorScheme: "light" };
export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
 return <html lang="en"><head>
  <link rel="preconnect" href="https://fonts.googleapis.com"/>
  <link rel="preconnect" href="https://fonts.gstatic.com" crossOrigin="anonymous"/>
  <link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@500;600;700;800&display=swap"/>
 </head><body>{children}</body></html>;
}
