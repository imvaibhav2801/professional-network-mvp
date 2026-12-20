import InfoPage from "@/components/InfoPage";
import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Contact Crosslore | Support, Privacy & Partnerships",
  description: "Contact Crosslore for product support, privacy requests, safety reports, feedback and partnership enquiries.",
  alternates: { canonical: "https://crosslore.vercel.app/contact" },
};

export default function Contact() {
  return (
    <InfoPage title="Contact Crosslore" updated="21 December 2026">
      <p>We welcome questions about Crosslore, product feedback, partnership proposals and reports about content or account safety. This page is available without signing in.</p>
      <h2>General enquiries and support</h2>
      <p>Email <a href="mailto:agarwalvaibhav2801@gmail.com">agarwalvaibhav2801@gmail.com</a> and include a short description of your question. For a technical issue, mention the page or feature, what you expected to happen and what happened instead. Please do not email passwords, one-time codes, payment card details or other sensitive credentials.</p>
      <h2>Privacy and account requests</h2>
      <p>For a privacy question or request, write from the email address associated with your account where possible and describe the information or action involved. We may need reasonable information to verify that a request relates to your account. Do not attach identity documents unless they are specifically requested through an appropriate, secure process.</p>
      <h2>Safety and content reports</h2>
      <p>If you are reporting impersonation, harassment, spam, a suspicious opportunity or other harmful content, include the relevant profile or content link and a concise explanation. You can also use the in-product report controls when available.</p>
      <h2>Partnerships and organisations</h2>
      <p>For colleges, communities, agencies, businesses, creators and other organisations interested in working with Crosslore, email us with your organisation, the type of collaboration you have in mind and a suitable way to follow up.</p>
      <h2>About the platform</h2>
      <p>Read about our mission and founder on the <a href="/about">About Crosslore page</a>. For platform rules, see our <a href="/guidelines">Community Guidelines</a> and <a href="/terms">Terms of Use</a>.</p>
    </InfoPage>
  );
}
