import InfoPage from "@/components/InfoPage";
import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Terms of Use | Crosslore",
  description: "Terms and community expectations for using Crosslore.",
  alternates: { canonical: "https://crosslore-git-main-heeben.vercel.app/terms" },
};

export default function Terms() {
  return (
    <InfoPage title="Terms of Use" updated="20 December 2026">
      <p>These terms describe the basic rules for using Crosslore, a platform for professional discovery, networking and collaboration. By using the service, you agree to follow these terms and applicable law.</p>
      <h2>Accounts</h2>
      <p>Provide accurate information, keep your sign-in credentials secure and use only accounts you are authorised to access. You are responsible for activity carried out through your account. Do not impersonate another person or misrepresent qualifications, affiliations or experience.</p>
      <h2>Acceptable use</h2>
      <p>Do not use Crosslore to publish unlawful, deceptive, infringing, harassing, hateful, sexually exploitative, threatening or otherwise harmful material; distribute spam or malware; scrape or harvest personal information without permission; manipulate engagement; or interfere with the platform's security or operation.</p>
      <h2>Your content</h2>
      <p>You remain responsible for content you submit and should publish only material you have the right to share. You grant Crosslore permission to host, store, display and transmit that content as needed to operate the features you choose. You should not upload confidential information or another person's personal information without a lawful basis.</p>
      <h2>Moderation and safety</h2>
      <p>Crosslore may review reports, restrict visibility, remove content or suspend accounts when reasonably necessary to protect members, comply with law or enforce these terms. Reporting a concern does not guarantee a particular outcome.</p>
      <h2>Third-party content and services</h2>
      <p>Profiles, posts, listings, links and third-party services may be provided by other users or providers. Crosslore does not guarantee their accuracy, availability, quality or suitability. Take appropriate care before relying on information or entering into transactions with another user.</p>
      <h2>Availability and changes</h2>
      <p>Features may change, be interrupted or be withdrawn as the service develops. Crosslore is provided on an evolving basis and, to the extent permitted by law, without a guarantee that it will always be uninterrupted or error-free.</p>
      <h2>Contact</h2>
      <p>Questions about these terms can be sent through the route on our <a href="/contact">Contact page</a>.</p>
    </InfoPage>
  );
}
