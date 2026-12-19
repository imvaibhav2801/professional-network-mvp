import InfoPage from "@/components/InfoPage";
export const metadata = { title: "Privacy | Crosslore" };
export default function Privacy() {
  return (
    <InfoPage title="Privacy notice" updated="December 2026">
      <p>This is a plain-language summary of how Crosslore handles your information. It is not a substitute for a reviewed legal policy.</p>
      <h2>What we collect</h2>
      <ul><li>Account details: name, email address and a hashed password.</li><li>Profile details you choose to add: headline, role, industry, skills, photo and what you offer or want to learn.</li><li>Activity you create: posts, comments, messages, connection requests, endorsements and recommendations.</li></ul>
      <h2>Who can see it</h2>
      <p>Your profile is visible to signed-in members. In Settings you can limit it to signed-in members only, so visitors and search engines can't see it. Private mode hides your name from other people's "who viewed your profile" list. Messages are visible only to you and the person you wrote to.</p>
      <h2>Email</h2>
      <p>We send confirmation and password-reset emails, and, if you leave it on, notices about connection requests and messages. You can turn activity emails off in Settings.</p>
      <h2>Your controls</h2>
      <ul><li>Download your data as a file from Settings.</li><li>Delete your account from Settings. This removes your profile, posts, messages and connections, and the groups, projects and jobs you created.</li><li>Block or report anyone from their profile.</li></ul>
      <p>Questions about your data? Contact the founder through the <a href="/about">About page</a>.</p>
    </InfoPage>
  );
}
