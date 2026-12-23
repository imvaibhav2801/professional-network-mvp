"use client";
import { useEffect } from "react";
import { reportClientError } from "@/lib/report";

export default function ErrorPage({ error, reset }: { error: Error & { digest?: string }; reset: () => void }) {
  useEffect(() => { reportClientError(error); }, [error]);
  return (
    <main role="alert" className="mx-auto flex min-h-[70vh] max-w-xl flex-col items-start justify-center gap-5 px-6 py-16">
      <h1 className="text-3xl font-semibold tracking-tight">Something went wrong on this page</h1>
      <p className="text-soft">We’ve been told about it. Try again, and if it keeps happening, go back to the home page.</p>
      <div className="flex flex-wrap gap-3">
        <button type="button" onClick={reset} className="rounded-xl bg-accent-grad px-5 py-2.5 text-sm font-semibold">Try again</button>
        <a href="/" className="rounded-xl border border-line bg-surface px-5 py-2.5 text-sm font-semibold">Go to home</a>
      </div>
    </main>
  );
}
