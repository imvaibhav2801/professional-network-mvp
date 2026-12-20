import InfoPage from "@/components/InfoPage";
import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Privacy Policy | Crosslore",
  description: "Learn what information Crosslore collects, how it is used, who can see it, and the choices available to members.",
  alternates: { canonical: "https://crosslore-git-main-heeben.vercel.app/privacy" },
};

export default function Privacy() {
  return (
    <InfoPage title="Privacy Policy" updated="20 December 2026">
      <p>Crosslore is a professional discovery and collaboration platform. This policy explains how information is handled when you visit the website or use an account. It is a general product privacy notice and should be reviewed by qualified counsel before being treated as legal advice.</p>
      <h2>Information you provide</h2>
      <p>Depending on the features you use, this may include your name, email address, account credentials, profile photo, professional headline, skills, interests, education, experience, portfolio details, posts, comments, messages, group activity and support or report submissions.</p>
      <h2>Information collected through use</h2>
      <p>The service may process technical and usage information such as browser and device details, IP address, log data, pages visited, interaction events and approximate location information that you choose to provide for discovery features. Cookies or local storage may be used for sign-in, preferences, security and service functionality.</p>
      <h2>How information is used</h2>
      <ul>
        <li>To create and secure accounts and provide platform features.</li>
        <li>To display profiles, posts, groups and other content according to the visibility settings and feature design.</li>
        <li>To support search, recommendations, communication, moderation and customer support.</li>
        <li>To diagnose errors, protect the service, prevent abuse and improve reliability.</li>
        <li>Where enabled and permitted, to measure advertising and display ads through third-party providers such as Google AdSense.</li>
      </ul>
      <h2>Public and member-visible content</h2>
      <p>Information you add to a profile or publish in a public area may be visible to other people and may be indexed by search engines. Do not publish information you want to keep private. Messages and other private areas should be used only for their intended recipients; they are not intended as advertising placements.</p>
      <h2>Third-party services and advertising</h2>
      <p>Crosslore relies on service providers for hosting, infrastructure, analytics, email, security and other functions. If advertising is enabled, Google and its partners may use cookies or similar technologies to serve, measure and personalise ads, subject to their own policies and your available controls. You can learn about Google's advertising practices and controls in Google's Privacy & Terms information.</p>
      <h2>Sharing</h2>
      <p>We do not make account information available to the public merely because you register. Information may be shared with other users when you publish it or use social features, with service providers acting to operate the platform, or where required to protect users, enforce platform rules or comply with applicable law.</p>
      <h2>Retention and your choices</h2>
      <p>Information is retained for as long as reasonably needed to provide the service, maintain security, resolve disputes and meet legal obligations. You can review or update profile information and available privacy preferences in account settings. If account deletion is available in your settings, you may use it to request deletion; some records may need to be retained where required by law or for legitimate security purposes.</p>
      <h2>Children</h2>
      <p>Crosslore is designed for professional networking and is not directed to children under 18. Do not create an account if you are under 18.</p>
      <h2>Changes and contact</h2>
      <p>This policy may be updated as the product changes. The current version will be published on this page with its revision date. For privacy questions or requests, use the contact route described on our <a href="/contact">Contact page</a>.</p>
    </InfoPage>
  );
}
