import Logo from "@/components/Logo";

export const metadata = { title: "Page not found", robots: { index: false } };

export default function NotFound() {
  return (
    <main className="mx-auto flex min-h-screen max-w-xl flex-col items-start justify-center gap-5 px-6 py-16">
      <Logo />
      <h1 className="text-3xl font-semibold tracking-tight">We can’t find that page</h1>
      <p className="text-soft">The link may be old or mistyped. Try one of these instead.</p>
      <div className="flex flex-wrap gap-3">
        <a href="/" className="rounded-xl bg-accent-grad px-5 py-2.5 text-sm font-semibold">Go to home</a>
        <a href="/discover" className="rounded-xl border border-line bg-surface px-5 py-2.5 text-sm font-semibold">Discover people</a>
        <a href="/help" className="rounded-xl border border-line bg-surface px-5 py-2.5 text-sm font-semibold">Get help</a>
      </div>
    </main>
  );
}
