import InfoPage from "@/components/InfoPage";
import type { Metadata } from "next";

const siteUrl = (process.env.NEXT_PUBLIC_SITE_URL || "https://crosslore.vercel.app").replace(/\/$/, "");

export const metadata: Metadata = {
  title: "Terms of Use | Crosslore",
  description: "Terms and community expectations for using Crosslore.",
  alternates: { canonical: `${siteUrl}/terms` },
};

export default function Terms() {
  return (
    <InfoPage title="Terms of Use" updated="21 December 2026">
      <p>These terms describe the basic rules for using Crosslore, a platform for professional discovery, networking and collaboration. By using the service, you agree to follow these terms and applicable law.</p>
      <h2>Accounts</h2>
      <p>Provide accurate information, keep your sign-in credentials secure and use only accounts you are authorised to access. You are responsible for activity carried out through your account. Do not impersonate another person or misrepresent qualifications, affiliations or experience.</p>
      <h2>Platform role and professional decisions</h2>
      <p>Crosslore provides tools for discovery, communication and collaboration. Profiles, credentials, recommendations, opportunities and other user-submitted information may not be independently verified unless a specific verification status is clearly shown. You are responsible for checking claims, evaluating risks and making your own decisions before hiring, working with, paying or sharing information with another member.</p>
      <h2>Acceptable use</h2>
      <p>Do not use Crosslore to publish unlawful, deceptive, infringing, harassing, hateful, sexually exploitative, threatening or otherwise harmful material; distribute spam or malware; scrape or harvest personal information without permission; manipulate engagement; or interfere with the platform's security or operation.</p>
      <h2>Respectful communication and privacy</h2>
      <p>Contact people only for relevant and legitimate purposes. Respect refusals, privacy settings and requests not to be contacted. Do not use information found on Crosslore to harass people, build unsolicited marketing lists or make decisions that unlawfully discriminate.</p>
      <h2>Your content</h2>
      <p>You remain responsible for content you submit and should publish only material you have the right to share. You grant Crosslore permission to host, store, display and transmit that content as needed to operate the features you choose. You should not upload confidential information or another person's personal information without a lawful basis.</p>
      <h2>Intellectual property</h2>
      <p>Crosslore names, branding, software and original platform materials are owned by Crosslore or its licensors and may not be copied or used commercially without permission, except as allowed by law. You retain rights in content you own, subject to the limited licence needed to operate the service and the choices you make when publishing it.</p>
      <h2>Moderation and safety</h2>
      <p>Crosslore may review reports, restrict visibility, remove content or suspend accounts when reasonably necessary to protect members, comply with law or enforce these terms. Reporting a concern does not guarantee a particular outcome.</p>
      <h2>Third-party content and services</h2>
      <p>Profiles, posts, listings, links and third-party services may be provided by other users or providers. Crosslore does not guarantee their accuracy, availability, quality or suitability. Take appropriate care before relying on information or entering into transactions with another user.</p>
      <h2>No professional or commercial guarantee</h2>
      <p>Crosslore does not promise employment, clients, income, successful introductions, project outcomes, verification approval, competition selection or the accuracy of third-party listings. The platform is not a substitute for independent legal, financial, medical or other professional advice.</p>
      <h2>Availability and changes</h2>
      <p>Features may change, be interrupted or be withdrawn as the service develops. Crosslore is provided on an evolving basis and, to the extent permitted by law, without a guarantee that it will always be uninterrupted or error-free.</p>
      <h2>Contact</h2>
      <p>Questions about these terms can be sent through the details on our <a href="/contact">Contact page</a>. These terms may be updated as the service evolves; continued use after an updated version is published constitutes acceptance to the extent permitted by applicable law. If a provision is unenforceable, the remaining provisions continue to apply to the extent permitted by law.</p>
    </InfoPage>
  );
}
