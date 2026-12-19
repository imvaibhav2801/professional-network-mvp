"use client";
import { useEffect, useState } from "react";
import AppHeader from "@/components/AppHeader";
import PostCard, { type FeedPost } from "@/components/PostCard";
import { api, getToken } from "@/lib/api";

type Opp = { id: number; title: string; organizer: string; opportunity_type: string; deadline?: string; apply_url: string; saved: boolean; applied: boolean };

export default function SavedPage() {
  const [posts, setPosts] = useState<FeedPost[]>([]);
  const [opps, setOpps] = useState<Opp[]>([]);
  const [me, setMe] = useState<number | null>(null);
  const [note, setNote] = useState("");
  const [ready, setReady] = useState(false);

  useEffect(() => {
    if (!getToken()) { setNote("Sign in to see what you saved."); setReady(true); return; }
    Promise.all([api<FeedPost[]>("/posts/saved"), api<Opp[]>("/opportunities/mine"), api<any>("/auth/me")])
      .then(([p, o, u]) => { setPosts(p); setOpps(o); setMe(u.id); })
      .catch((e) => setNote(e.message)).finally(() => setReady(true));
  }, []);

  async function toggle(o: Opp, kind: "save" | "applied") {
    try {
      const r = await api<{ saved: boolean; applied: boolean }>(`/opportunities/${o.id}/${kind}`, { method: "POST" });
      setOpps((v) => v.map((x) => (x.id === o.id ? { ...x, ...r } : x)).filter((x) => x.saved || x.applied));
    } catch (e) { setNote(e instanceof Error ? e.message : "Could not update."); }
  }

  return (
    <div className="min-h-screen text-ink">
      <AppHeader />
      <main className="mx-auto max-w-3xl px-4 py-6">
        <h1 className="text-2xl font-semibold tracking-tight">Saved</h1>
        {note && <p role="status" className="mt-3 rounded-lg border border-line bg-surface-2 p-3 text-sm">{note}</p>}
        <h2 className="mb-3 mt-6 text-sm font-semibold">Jobs and opportunities</h2>
        <div className="space-y-2">
          {opps.map((o) => (
            <article key={o.id} className="flex flex-wrap items-center gap-3 rounded-2xl border border-line bg-surface p-4">
              <div className="min-w-0 flex-1"><b className="text-sm">{o.title}</b><p className="text-xs text-muted">{o.organizer} · {o.opportunity_type}{o.deadline ? ` · Deadline ${o.deadline}` : ""}</p></div>
              <a href={o.apply_url} target="_blank" rel="noopener noreferrer" className="rounded-lg bg-accent-grad px-4 py-2 text-xs font-semibold text-white">Open</a>
              <button onClick={() => toggle(o, "applied")} aria-pressed={o.applied} className="rounded-lg border border-line px-3 py-2 text-xs font-semibold">{o.applied ? "Applied" : "Mark applied"}</button>
              <button onClick={() => toggle(o, "save")} className="rounded-lg border border-line px-3 py-2 text-xs text-muted">{o.saved ? "Unsave" : "Save"}</button>
            </article>))}
          {ready && !opps.length && <p className="rounded-2xl border border-dashed border-line bg-surface p-6 text-center text-sm text-muted">Nothing saved yet. Save opportunities from the <a href="/opportunities" className="font-semibold text-accent-ink underline">Jobs page</a>.</p>}
        </div>
        <h2 className="mb-3 mt-8 text-sm font-semibold">Posts</h2>
        {posts.map((p) => <PostCard key={p.id} post={p} meId={me} onTag={() => {}} onNotice={setNote} onDeleted={(id) => setPosts((v) => v.filter((x) => x.id !== id))} />)}
        {ready && !posts.length && <p className="rounded-2xl border border-dashed border-line bg-surface p-6 text-center text-sm text-muted">No saved posts. Use Save on any post in the feed.</p>}
      </main>
    </div>
  );
}
