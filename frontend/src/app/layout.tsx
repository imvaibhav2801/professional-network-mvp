import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Professional Network",
  description: "Discover people, exchange knowledge, and collaborate across industries.",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
