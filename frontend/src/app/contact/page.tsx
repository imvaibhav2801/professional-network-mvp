import InfoPage from "@/components/InfoPage";
import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Contact Crosslore",
  description: "Find the available ways to contact the Crosslore team about support, privacy, safety and partnerships.",
  alternates: { canonical: "https://crosslore-git-main-heeben.vercel.app/contact" },
};

export default function Contact() {
  return (
    <InfoPage title="Contact Crosslore" updated="20 December 2026">
      <p>We welcome questions, product feedback, partnership enquiries and reports about content or account safety.</p>
      <h2>Account and product support</h2>
      <p>If you can sign in, use the in-product support, report or feedback controls available in the relevant section. Include the page or feature involved and a clear description of the issue. Do not send passwords, authentication codes or sensitive financial information.</p>
      <h2>Privacy and safety requests</h2>
      <p>For a privacy or safety concern, identify the relevant account or content as precisely as you safely can and explain what action you are requesting. You can also use the report controls available on the platform where present.</p>
      <h2>Founder and platform information</h2>
      <p>Learn about the platform and its founder on the <a href="/about">About Crosslore page</a>.</p>
      <p>We are working to establish a dedicated support contact channel. Until one is published here, please use the in-product routes described above.</p>
    </InfoPage>
  );
}
