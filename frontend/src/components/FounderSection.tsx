import { Icon } from "@/components/Icon";

const beliefs = [
  { icon: "share", title: "Good ideas cross industries", text: "A designer who understands healthcare. A researcher who needs a product mind. The best collaborator is often in a field you have never worked in." },
  { icon: "sparkles", title: "AI should start the conversation, not replace it", text: "Crosslore uses AI to find complementary expertise and help you write a thoughtful first message. You choose who to talk to and what to say." },
  { icon: "users", title: "Learners belong here too", text: "Students and experienced professionals have things to teach each other. Everyone starts somewhere, and a good introduction can change where you go next." },
];

/** Founder story shown at the end of the site. Server component: no state needed. */
export default function FounderSection() {
  return (
    <section id="founder" aria-labelledby="founder-heading" className="scroll-mt-24 border-t border-line">
      <div className="mx-auto max-w-[1386px] px-4 pb-16 pt-14 sm:px-7 sm:pt-20">
        <p className="text-sm font-semibold text-muted">The person behind Crosslore</p>
        <h2 id="founder-heading" className="mt-4 text-[44px] font-extrabold leading-[1.02] tracking-[-0.045em] text-ink sm:text-[72px]">
          Built on an idea.<br />
          <span className="text-[#4a5a78]">Driven by a vision.</span>
        </h2>
        <p className="mt-6 max-w-[640px] text-lg leading-8 text-soft">
          A young founder&rsquo;s journey to connect people across industries, so the right ideas meet the people who can build them.
        </p>

        <div className="mt-10 flex items-start gap-5">
          <div aria-hidden="true" className="flex h-[72px] w-[72px] shrink-0 items-center justify-center rounded-[22px] bg-ink text-xl font-bold text-white">VA</div>
          <div>
            <p className="font-display text-2xl font-bold tracking-[-0.03em] text-ink">Vaibhav Agarwal</p>
            <p className="mt-1 text-sm text-soft">Founder, Crosslore</p>
            <p className="mt-3 max-w-[560px] text-sm leading-6 text-muted">First-year B.Tech student in Artificial Intelligence and Data Science at IIIT Bangalore.</p>
          </div>
        </div>

        <div className="mt-12 rounded-[28px] border border-line bg-surface p-6 shadow-[0_10px_30px_rgba(42,62,111,.05)] sm:p-10">
          <p className="text-sm font-semibold text-muted">A little about me</p>
          <h3 className="mt-3 max-w-[560px] text-[30px] font-extrabold leading-[1.1] tracking-[-0.04em] text-ink sm:text-[40px]">Curiosity, technology and the drive to build.</h3>
          <div className="mt-6 max-w-[68ch] space-y-4 text-[1rem] leading-8 text-soft">
            <p>I&rsquo;m Vaibhav, a first-year engineering student with a strong interest in technology, entrepreneurship and building solutions to real-world problems. I believe meaningful businesses begin by understanding everyday challenges and finding better ways to solve them.</p>
            <p>Crosslore comes from a simple observation: the person who could unlock your next step is often working in a field you never meet. I&rsquo;m building a place where people from different industries, and students still finding their path, can find each other, exchange knowledge and make something together.</p>
          </div>

          <div className="mt-10 grid gap-4 border-t border-line pt-8 md:grid-cols-3">
            {beliefs.map((b) => (
              <div key={b.title} className="rounded-2xl bg-surface-2 p-5">
                <Icon name={b.icon} size={22} className="text-accent-ink" />
                <h4 className="mt-3 text-[1rem] font-bold leading-snug text-ink">{b.title}</h4>
                <p className="mt-2 text-sm leading-6 text-soft">{b.text}</p>
              </div>
            ))}
          </div>

          <div className="mt-8 flex flex-wrap items-center gap-3">
            <a href="/connect" className="cl-button-primary inline-block px-6 py-3 text-sm">Find someone beyond your field</a>
            <a href="/collaboration" className="cl-button-secondary inline-block px-6 py-3 text-sm">Start a collaboration</a>
          </div>
        </div>
      </div>
    </section>
  );
}
