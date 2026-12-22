"use client";
import { useEffect, useState } from "react";
import { api, getToken } from "@/lib/api";

/** "Alert me about these": saves the current filters as a search that notifies the member when something new matches. */
export default function SaveSearchButton({ type, query, category = "", location = "", label }: { type: "gigs" | "jobs" | "opportunities"; query: string; category?: string; location?: string; label?: string }) {
  const [state, setState] = useState<"idle" | "busy" | "saved">("idle"), [msg, setMsg] = useState("");
  useEffect(() => { setState("idle"); setMsg(""); }, [type, query, category, location]);
  const empty = !query.trim() && !category.trim() && !location.trim();
  async function save() {
    if (!getToken()) { window.location.href = `/login?next=${encodeURIComponent(window.location.pathname)}`; return; }
    setState("busy"); setMsg("");
    try {
      const name = label || [query.trim(), category.trim(), location.trim()].filter(Boolean).join(" · ");
      await api("/engage/saved-searches", { method: "POST", body: { label: name.slice(0, 120), search_type: type, query: query.trim(), category: category.trim(), location: location.trim(), alert_enabled: true } });
      setState("saved"); setMsg("Saved. You'll be notified when something new matches.");
    } catch (e) { setState("idle"); setMsg(e instanceof Error ? e.message : "Could not save this search."); }
  }
  return (
    <span className="inline-flex flex-wrap items-center gap-2">
      <button type="button" onClick={save} disabled={empty || state !== "idle"} title={empty ? "Type a search or pick a filter first" : undefined}
        className="rounded-lg border border-line bg-surface px-3.5 py-2.5 text-xs font-semibold hover:bg-surface-2 disabled:cursor-not-allowed disabled:opacity-50">
        {state === "saved" ? "Alert saved ✓" : state === "busy" ? "Saving…" : "Alert me about these"}
      </button>
      {msg && <span role="status" className="text-xs text-soft">{msg} {state === "saved" && <a href="/engage" className="font-semibold underline">Manage alerts</a>}</span>}
    </span>
  );
}
