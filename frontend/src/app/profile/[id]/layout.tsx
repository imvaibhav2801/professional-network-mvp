import type { Metadata } from "next";

const API = (process.env.NEXT_PUBLIC_API_URL || "https://professional-network-mvp.onrender.com").replace(/\/$/, "");
const SITE = "https://crosslore.vercel.app";
type P = { display_name: string; headline: string; about: string; industry: string; role: string; location: string; skills: string[] };

async function load(id: string): Promise<P | null> {
  if (!/^\d+$/.test(id)) return null;
  try {
    const r = await fetch(`${API}/api/v1/profiles/${id}`, { next: { revalidate: 3600 } });
    return r.ok ? ((await r.json()) as P) : null;
  } catch { return null; }
}

export async function generateMetadata({ params }: { params: Promise<{ id: string }> }): Promise<Metadata> {
  const { id } = await params;
  const p = await load(id);
  if (!p) return { title: "Profile", robots: { index: false, follow: false } };
  const line = [p.headline || p.role, p.industry].filter(Boolean).join(" · ");
  const description = (p.about?.trim() || [line, p.location, p.skills?.slice(0, 6).join(", ")].filter(Boolean).join(". ")).slice(0, 158) || `${p.display_name} on Crosslore`;
  const title = `${p.display_name}${line ? `: ${line}` : ""}`;
  const thin = !p.headline && !p.about; // profiles with nothing to say are not worth indexing
  return { title, description, alternates: { canonical: `${SITE}/profile/${id}` }, robots: thin ? { index: false, follow: true } : undefined,
    openGraph: { title, description, url: `${SITE}/profile/${id}`, type: "profile", siteName: "Crosslore" }, twitter: { card: "summary", title, description } };
}

export default async function ProfileLayout({ children, params }: { children: React.ReactNode; params: Promise<{ id: string }> }) {
  const { id } = await params;
  const p = await load(id);
  const ld = p && (p.headline || p.about) ? {
    "@context": "https://schema.org", "@type": "Person", name: p.display_name, url: `${SITE}/profile/${id}`,
    ...(p.headline || p.role ? { jobTitle: p.headline || p.role } : {}), ...(p.about ? { description: p.about.slice(0, 300) } : {}),
    ...(p.location ? { address: { "@type": "PostalAddress", addressLocality: p.location } } : {}), ...(p.skills?.length ? { knowsAbout: p.skills.slice(0, 15) } : {}),
  } : null;
  return <>{ld && <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify(ld).replace(/</g, "\\u003c") }} />}{children}</>;
}
