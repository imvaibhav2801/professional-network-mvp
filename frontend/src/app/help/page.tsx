import InfoPage from "@/components/InfoPage";
import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Help Centre | Crosslore",
  description: "Find answers about connecting with people, account access, profile privacy, password resets and using Crosslore features.",
  alternates: { canonical: "https://crosslore.vercel.app/help" },
};

export default function Help() {export default function Help() {
  return (
    <InfoPage title="Help">
      <h2>How do I connect with someone?</h2>
      <p>Open their profile and choose Connect. Add a short note about why you want to connect. They can accept or ignore it. If they decline, you can try again after 14 days.</p>
      <h2>Why can't I send requests or post?</h2>
      <p>Confirm your email first. In <a href="/settings">Settings</a> you can request a new confirmation email. There is also a daily limit on connection requests to keep Crosslore free of spam.</p>
      <h2>I forgot my password</h2>
      <p>Use <a href="/forgot-password">Reset your password</a>. The link we email you works for one hour.</p>
      <h2>How do I change who sees my profile?</h2>
      <p>Go to <a href="/settings">Settings</a> and open Privacy. You can limit your profile to signed-in members and turn on private mode.</p>
      <h2>How do I delete my account?</h2>
      <p>Settings, then Your data, then Delete my account. You will need your password.</p>
    </InfoPage>
  );
}
