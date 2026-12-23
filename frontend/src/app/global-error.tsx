"use client";
import { useEffect } from "react";
import { reportClientError } from "@/lib/report";

export default function GlobalError({ error, reset }: { error: Error & { digest?: string }; reset: () => void }) {
  useEffect(() => { reportClientError(error); }, [error]);
  return (
    <html lang="en"><body style={{ fontFamily: "system-ui, sans-serif", margin: 0, display: "grid", minHeight: "100vh", placeItems: "center", background: "#fff", color: "#111" }}>
      <main role="alert" style={{ maxWidth: 480, padding: 24 }}>
        <h1 style={{ fontSize: 28, margin: "0 0 12px" }}>Crosslore hit a problem</h1>
        <p style={{ color: "#555", margin: "0 0 20px" }}>We’ve been told about it. Try again, or reload the page.</p>
        <button type="button" onClick={reset} style={{ background: "#111", color: "#fff", border: 0, borderRadius: 12, padding: "10px 20px", fontWeight: 600, cursor: "pointer" }}>Try again</button>
      </main>
    </body></html>
  );
}
