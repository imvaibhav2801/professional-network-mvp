import type { Metadata } from "next";
import "./globals.css";
export const metadata: Metadata = {title:"Crosslore — Different worlds. Shared possibilities.",description:"Meet people beyond your industry. Exchange knowledge, discover complementary expertise and build meaningful collaborations."};
export default function RootLayout({children}:Readonly<{children:React.ReactNode}>){return <html lang="en"><body>{children}</body></html>}
