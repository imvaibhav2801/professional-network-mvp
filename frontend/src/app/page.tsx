const highlights = [
  { title: "Discover", text: "Find people across industries, disciplines, and experience levels." },
  { title: "Connect", text: "Start thoughtful professional conversations with context." },
  { title: "Collaborate", text: "Turn shared interests and complementary skills into action." },
];

export default function Home() {
  return (
    <main className="min-h-screen">
      <header className="mx-auto flex max-w-6xl items-center justify-between px-6 py-7">
        <div className="text-lg font-semibold tracking-tight">PROJECT X</div>
        <div className="text-sm text-slate-500">A network for meaningful professional connections</div>
      </header>

      <section className="mx-auto grid max-w-6xl gap-12 px-6 pb-20 pt-20 md:grid-cols-[1.15fr_0.85fr] md:items-center">
        <div>
          <p className="mb-5 text-xs font-semibold uppercase tracking-[0.22em] text-blue-700">
            People · Knowledge · Opportunities
          </p>
          <h1 className="max-w-2xl text-5xl font-semibold leading-[1.08] tracking-tight text-slate-950 md:text-6xl">
            The right connection can change what comes next.
          </h1>
          <p className="mt-6 max-w-xl text-lg leading-8 text-slate-600">
            Discover professionals and learners beyond your industry. Exchange knowledge,
            find complementary expertise, and build meaningful collaborations.
          </p>
          <div className="mt-9 flex flex-wrap gap-3">
            <a href="#how-it-works" className="rounded-lg bg-slate-900 px-5 py-3 text-sm font-medium text-white">
              Explore the platform
            </a>
            <span className="rounded-lg border border-slate-300 px-5 py-3 text-sm text-slate-600">
              AI-assisted discovery
            </span>
          </div>
        </div>

        <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
          <div className="text-sm font-medium text-slate-500">A more useful kind of network</div>
          <div className="mt-6 space-y-4">
            {[
              ["01", "Shared interests", "Discover people working on questions you care about."],
              ["02", "Complementary skills", "Find expertise that adds to your own."],
              ["03", "Meaningful outcomes", "Move from introduction to learning and collaboration."],
            ].map(([number, title, text]) => (
              <div key={number} className="flex gap-4 rounded-xl bg-slate-50 p-4">
                <div className="text-sm font-semibold text-blue-700">{number}</div>
                <div>
                  <div className="font-medium text-slate-900">{title}</div>
                  <p className="mt-1 text-sm leading-6 text-slate-600">{text}</p>
                </div>
              </div>
            ))}
          </div>
          <p className="mt-5 text-xs text-slate-400">Concept landing page — onboarding and discovery are the next build milestones.</p>
        </div>
      </section>

      <section id="how-it-works" className="mx-auto grid max-w-6xl gap-4 px-6 pb-24 md:grid-cols-3">
        {highlights.map((item) => (
          <article key={item.title} className="rounded-xl border border-slate-200 bg-white p-6">
            <h2 className="text-lg font-semibold">{item.title}</h2>
            <p className="mt-2 text-sm leading-6 text-slate-600">{item.text}</p>
          </article>
        ))}
      </section>
    </main>
  );
}
