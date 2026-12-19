import InfoPage from "@/components/InfoPage";
export const metadata = { title: "Community guidelines | Crosslore" };
export default function Guidelines() {
  return (
    <InfoPage title="Community guidelines" updated="December 2026">
      <p>Crosslore is for people from different fields to learn from each other and build things together. Help keep it useful.</p>
      <h2>Do</h2>
      <ul><li>Say who you are and why you are reaching out.</li><li>Share ideas, questions and work you can stand behind.</li><li>Respond to requests politely, including when the answer is no.</li></ul>
      <h2>Don't</h2>
      <ul><li>Send spam, mass requests or sales pitches.</li><li>Harass, threaten or discriminate against anyone.</li><li>Pretend to be someone else or post false credentials.</li><li>Post scams, or ask for money or sensitive details.</li></ul>
      <h2>If something is wrong</h2>
      <p>Use Report on a person's profile. You can also block them, and they won't see you either. Accounts that break these rules can be removed.</p>
    </InfoPage>
  );
}
