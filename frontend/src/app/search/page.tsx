"use client";
import { useEffect, useState } from "react";
import AppHeader from "@/components/AppHeader";
import Avatar from "@/components/Avatar";
import { api } from "@/lib/api";

type Results = {
  people: { user_id: number; profile_id: number; display_name: string; headline?: string; role?: string; industry?: string }[];
  posts: { id: number; body: string; author: string; created_at: string }[];
  groups: { id: number; name: string; description: string; category: string }[];
  opportunities: { id: number; title: string; organizer: string; opportunity_type: string; apply_url: string }[];
  projects: { id: number; title: string; description: string; status: string }[];
};

export default function SearchPage() {
  const [q, setQ] = useState("");
  const [res, setRes] = useState<Results | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function run(term: string) {
    if (term.trim().length < 2) { setError("Type at least 2 characters."); return; }
    setBusy(true); setError("");
    try { setRes(await api<Results>(`/search?q=${encodeURIComponent(term.trim())}`)); } catch (e) { setError(e instanceof Error ? e.message : "Search failed."); }
    setBusy(false);
  }
  useEffect(() => {
    const term = new URLSearchParams(window.location.search).get("q") || "";
    setQ(term);
    if (term) run(term);
  }, []);

  const empty = res && !Object.values(res).some((v) => v.length);
  const card = "rounded-2xl border border-line bg-surface p-4";
  return (
    <div className="min-h-screen text-ink">
      <AppHeader />
      <main className="mx-auto max-w-3xl px-4 py-6">
        <h1 className="text-2xl font-semibold tracking-tight">Search</h1>
        <form onSubmit={(e) => { e.preventDefault(); history.replaceState(null, "", `?q=${encodeURIComponent(q)}`); run(q); }} className="mt-4 flex gap-2">
          <input value={q} onChange={(e) => setQ(e.target.value)} aria-label="Search" placeholder="People, skills, posts, groups, jobs, projects" className="flex-1 rounded-xl border border-line bg-surface px-4 py-3 text-sm outline-none" />
          <button disabled={busy} className="rounded-xl bg-accent-grad px-6 text-sm font-semibold text-white disabled:opacity-50">{busy ? "Searching" : "Search"}</button>
        </form>
        {error && <p role="alert" className="mt-3 text-sm text-muted">{error}</p>}
        {empty && <p className="mt-6 rounded-2xl border border-dashed border-line bg-surface p-8 text-center text-sm text-muted">Nothing matched “{q}”. Try a skill, a role or a shorter phrase.</p>}
        {res && !empty && <div className="mt-6 space-y-6">
          {res.people.length > 0 && <section><h2 className="mb-2 text-sm font-semibold">People</h2><div className="space-y-2">{res.people.map((p) => <a key={p.user_id} href={`/profile/${p.profile_id}`} className={`${card} flex items-center gap-3 hover:bg-surface-2`}><Avatar id={p.profile_id} name={p.display_name} size={44} /><span className="min-w-0"><b className="block truncate text-sm">{p.display_name}</b><span className="block truncate text-xs text-muted">{p.headline || [p.role, p.industry].filter(Boolean).join(" · ")}</span></span></a>)}</div></section>}
          {res.posts.length > 0 && <section><h2 className="mb-2 text-sm font-semibold">Posts</h2><div className="space-y-2">{res.posts.map((p) => <a key={p.id} href="/" className={`${card} block`}><b className="text-xs">{p.author}</b><p className="mt-1 line-clamp-3 text-sm text-soft">{p.body}</p></a>)}</div></section>}
          {res.opportunities.length > 0 && <section><h2 className="mb-2 text-sm font-semibold">Jobs and opportunities</h2><div className="space-y-2">{res.opportunities.map((o) => <a key={o.id} href="/opportunities" className={`${card} block hover:bg-surface-2`}><b className="text-sm">{o.title}</b><p className="text-xs text-muted">{o.organizer} · {o.opportunity_type}</p></a>)}</div></section>}
          {res.groups.length > 0 && <section><h2 className="mb-2 text-sm font-semibold">Groups</h2><div className="space-y-2">{res.groups.map((g) => <a key={g.id} href={`/groups/${g.id}`} className={`${card} block hover:bg-surface-2`}><b className="text-sm">{g.name}</b><p className="text-xs text-muted">{g.description}</p></a>)}</div></section>}
          {res.projects.length > 0 && <section><h2 className="mb-2 text-sm font-semibold">Projects</h2><div className="space-y-2">{res.projects.map((p) => <a key={p.id} href="/collaboration" className={`${card} block hover:bg-surface-2`}><b className="text-sm">{p.title}</b><p className="text-xs text-muted">{p.description}</p></a>)}</div></section>}
        </div>}
      </main>
    </div>
  );
}
