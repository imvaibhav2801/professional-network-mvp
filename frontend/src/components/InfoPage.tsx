import AppHeader from "@/components/AppHeader";

export default function InfoPage({ title, updated, children }: { title: string; updated?: string; children: React.ReactNode }) {
  return (
    <div className="min-h-screen text-ink">
      <AppHeader />
      <main className="mx-auto max-w-2xl px-4 py-10">
        <h1 className="text-3xl font-semibold tracking-tight">{title}</h1>
        {updated && <p className="mt-1 text-xs text-muted">Last updated {updated}</p>}
        <div className="mt-6 space-y-5 text-sm leading-7 text-soft [&_h2]:mt-8 [&_h2]:text-lg [&_h2]:font-semibold [&_h2]:text-ink [&_ul]:list-disc [&_ul]:space-y-1 [&_ul]:pl-5 [&_a]:font-semibold [&_a]:text-accent-ink [&_a]:underline">{children}</div>
      </main>
    </div>
  );
}
