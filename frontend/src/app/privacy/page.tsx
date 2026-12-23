import InfoPage from "@/components/InfoPage";
import type { Metadata } from "next";

const siteUrl = (process.env.NEXT_PUBLIC_SITE_URL || "https://crosslore.vercel.app").replace(/\/$/, "");

export const metadata: Metadata = {
  title: "Privacy Policy | Crosslore",
  description: "Learn what information Crosslore collects, how it is used, who can see it, and the choices available to members.",
  alternates: { canonical: `${siteUrl}/privacy` },
};

export default function Privacy() {
  return (
    <InfoPage title="Privacy Policy" updated="21 December 2026">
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
      <h2>Cookies, local storage and similar technologies</h2>
      <p>Crosslore may use browser storage and similar technologies to keep you signed in, remember appearance and accessibility preferences, protect sessions, and support core features. Advertising scripts (Google AdSense) load only after you choose “Allow ads” in the cookie banner, and you can change that choice at any time from “Cookie settings” in the footer. If advertising or analytics technologies are enabled, third-party providers may also use cookies or similar identifiers under their own policies. You can manage cookies through your browser settings; disabling essential storage may affect sign-in or other functionality.</p>
      <h2>Third-party services and advertising</h2>
      <p>Crosslore relies on service providers for hosting, infrastructure, analytics, email, security and other functions. If advertising is enabled, Google and its partners may use cookies or similar technologies to serve, measure and personalise ads, subject to their own policies and your available controls. You can learn about Google's advertising practices and controls in Google's Privacy & Terms information.</p>
      <h2>Google AdSense and advertising choices</h2>
      <p>Crosslore may display advertisements supplied by Google AdSense. Google and its advertising partners may use cookies or similar technologies to serve and measure ads, including personalised advertising where permitted and where your choices allow it. You can review Google advertising and privacy controls through Google account and browser settings. The availability and wording of these controls may vary by location and account.</p>
      <h2>Sharing</h2>
      <p>We do not make account information available to the public merely because you register. Information may be shared with other users when you publish it or use social features, with service providers acting to operate the platform, or where required to protect users, enforce platform rules or comply with applicable law.</p>
      <h2>International processing and service providers</h2>
      <p>Some infrastructure and service providers may process information in countries other than the country where you live. We expect providers to use information only for the services they provide to Crosslore and to apply appropriate safeguards, subject to the arrangements and laws that apply.</p>
      <h2>Retention and your choices</h2>
      <p>Information is retained for as long as reasonably needed to provide the service, maintain security, resolve disputes and meet legal obligations. You can review or update profile information and available privacy preferences in account settings. If account deletion is available in your settings, you may use it to request deletion; some records may need to be retained where required by law or for legitimate security purposes.</p>
      <h2>Your privacy choices and requests</h2>
      <p>Depending on applicable law, you may have rights to request access to, correction of or deletion of personal information, or to raise an objection or grievance. Contact us using the details on the <a href="/contact">Contact page</a>. We will review requests under applicable requirements and may need to verify your identity before acting. Some information may be retained where legally required or necessary for security, dispute resolution or service integrity.</p>
      <h2>Children</h2>
      <p>Crosslore is designed for professional networking and is not directed to children under 18. Do not create an account if you are under 18.</p>
      <h2>Changes and contact</h2>
      <p>This policy may be updated as Crosslore changes. The current version and revision date will appear on this page. This notice describes the intended handling of information at a general level; actual practices depend on the features enabled and applicable law. For privacy questions or requests, use the contact route on our <a href="/contact">Contact page</a>.</p>
    </InfoPage>
  );
}
