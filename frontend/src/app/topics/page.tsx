"use client";
import { useCallback, useEffect, useState } from "react";
import AppHeader from "@/components/AppHeader";
import { api, getToken } from "@/lib/api";

type Follow = { id: number; topic: string };
type Feed = { topics: string[]; posts: any[]; events: any[]; opportunities: any[] };
const suggestions = ["Artificial Intelligence", "Startups", "Product Design", "Web Development", "Data Science", "Marketing", "Music", "Photography", "Climate", "Finance", "Education", "Freelancing"];

export default function TopicsPage() {
  const [items, setItems] = useState<Follow[]>([]);
  const [feed, setFeed] = useState<Feed>({ topics: [], posts: [], events: [], opportunities: [] });
  const [value, setValue] = useState("");
  const [cadence, setCadence] = useState("weekly");
  const [email, setEmail] = useState(false);
  const [digest, setDigest] = useState<any>(null);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const load = useCallback(async () => {
    if (!getToken()) { setError("Sign in to follow topics and build your personal feed."); return; }
    try {
      const [f, d, p] = await Promise.all([api<Follow[]>("/topics/followed"), api<any>("/engage/digest"), api<any>("/topics/feed")]);
      setItems(f); setFeed(p); setCadence(d.cadence || "weekly"); setEmail(!!d.email_enabled);
    } catch (e) { setError(e instanceof Error ? e.message : "Could not load your topics."); }
  }, []);
  useEffect(() => { load(); }, [load]);
  async function follow(topic: string) {
    const clean = topic.trim(); if (!clean) return;
    setBusy(true); setError(""); setMessage("");
    try { await api("/topics/follow", { method: "POST", body: { topic: clean } }); setValue(""); await load(); setMessage("Topic added to your feed."); }
    catch (e) { setError(e instanceof Error ? e.message : "Could not follow topic."); }
    finally { setBusy(false); }
  }
  async function unfollow(id: number) {
    setBusy(true); try { await api("/topics/follow/" + id, { method: "DELETE" }); await load(); } catch (e) { setError(e instanceof Error ? e.message : "Could not unfollow topic."); } finally { setBusy(false); }
  }
  async function saveDigest() {
    setBusy(true); setError(""); try { await api("/engage/digest", { method: "PUT", body: { cadence, email_enabled: email } }); setMessage("Digest preferences saved."); }
    catch (e) { setError(e instanceof Error ? e.message : "Could not save digest preferences."); } finally { setBusy(false); }
  }
  async function previewDigest() {
    try { setDigest(await api("/engage/digest/content")); } catch (e) { setError(e instanceof Error ? e.message : "Could not create digest preview."); }
  }
  const input = "rounded-xl border border-line bg-surface px-3 py-3 text-sm";
  return <main className="cl-page min-h-screen text-ink"><AppHeader active="/topics" /><div className="mx-auto max-w-5xl px-4 py-8">
    <div className="rounded-[28px] bg-[#ffff00] p-7 text-black sm:p-10"><p className="text-xs font-bold uppercase tracking-[.2em]">Your interests, your network</p><h1 className="mt-3 max-w-3xl text-3xl font-bold sm:text-5xl">Follow what you want to grow in.</h1><p className="mt-4 max-w-2xl text-sm leading-6">Build a feed around the subjects you care about. Crosslore brings together member conversations, events and opportunities that mention your followed topics.</p></div>
    {error && <p role="alert" className="mt-4 rounded-xl bg-surface-2 p-3 text-sm">{error}</p>}{message && <p role="status" className="mt-4 rounded-xl bg-surface-2 p-3 text-sm">{message}</p>}
    <section className="mt-7 rounded-2xl bg-surface p-5"><div className="flex flex-wrap items-center justify-between gap-3"><div><h2 className="text-xl font-bold">Topics you follow</h2><p className="mt-1 text-sm text-muted">{items.length} of 30 topics</p></div><form className="flex gap-2" onSubmit={e=>{e.preventDefault();follow(value);}}><input className={input+" min-w-0"} value={value} onChange={e=>setValue(e.target.value)} placeholder="Add a topic…" maxLength={80}/><button disabled={busy||!value.trim()} className="rounded-xl bg-black px-4 py-3 text-sm font-semibold text-white disabled:opacity-40">Follow</button></form></div>
      <div className="mt-4 flex flex-wrap gap-2">{items.map(x=><span key={x.id} className="inline-flex items-center gap-2 rounded-full bg-surface-2 px-3 py-2 text-sm">{x.topic}<button aria-label={"Unfollow "+x.topic} onClick={()=>unfollow(x.id)} className="font-bold">×</button></span>)}{!items.length&&<p className="text-sm text-muted">Follow a topic to start personalising your feed.</p>}</div>
      <p className="mt-5 text-xs font-semibold text-muted">Suggested topics</p><div className="mt-2 flex flex-wrap gap-2">{suggestions.filter(s=>!items.some(x=>x.topic.toLowerCase()===s.toLowerCase())).map(s=><button key={s} disabled={busy||items.length>=30} onClick={()=>follow(s)} className="rounded-full border border-line px-3 py-2 text-xs font-medium hover:bg-surface-2">+ {s}</button>)}</div>
    </section>
    <section className="mt-7 rounded-2xl bg-surface p-5"><div className="flex flex-wrap items-center justify-between gap-3"><div><h2 className="text-xl font-bold">Your weekly digest</h2><p className="mt-1 text-sm text-muted">A recap of profile activity, pending requests and new matches.</p></div><button onClick={previewDigest} className="rounded-full border border-line px-4 py-2 text-sm font-semibold">Preview digest</button></div>
      <div className="mt-4 flex flex-wrap items-center gap-3"><label className="text-xs font-semibold">Frequency<select value={cadence} onChange={e=>setCadence(e.target.value)} className={input+" ml-2"}><option value="weekly">Weekly</option><option value="daily">Daily</option><option value="off">Off</option></select></label><label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={email} onChange={e=>setEmail(e.target.checked)} disabled={cadence==="off"}/> Email me the digest</label><button disabled={busy} onClick={saveDigest} className="rounded-xl bg-black px-4 py-3 text-sm font-semibold text-white">Save preferences</button></div>
      <p className="mt-3 text-xs text-muted">Email delivery requires the Crosslore mail provider and scheduled digest job to be configured by the site administrator.</p>
      {digest&&<div className="mt-4 rounded-xl bg-surface-2 p-4"><h3 className="font-semibold">{digest.subject||"Your Crosslore week"}</h3><p className="mt-2 whitespace-pre-wrap text-sm leading-6">{digest.text}</p></div>}
    </section>
    <section className="mt-7"><h2 className="text-2xl font-bold">From your topics</h2><p className="mt-1 text-sm text-muted">New conversations, sessions and opportunities related to your interests.</p>
      <div className="mt-4 grid gap-4 md:grid-cols-2">{feed.posts.map(p=><article key={"p"+p.id} className="rounded-2xl bg-surface p-5"><p className="text-xs font-semibold text-muted">POST · {p.topic||"Member conversation"}</p><p className="mt-2 text-sm leading-6">{p.body}</p><p className="mt-3 text-xs text-muted">By {p.author}</p></article>)}{feed.events.map(ev=><article key={"e"+ev.id} className="rounded-2xl bg-surface p-5"><p className="text-xs font-semibold text-muted">EVENT · {ev.topic}</p><h3 className="mt-2 font-bold">{ev.title}</h3><p className="mt-2 text-sm text-muted">{ev.location} · {ev.starts_at}</p><a href="/community" className="mt-3 inline-block text-sm font-semibold underline">Explore events</a></article>)}{feed.opportunities.map(op=><article key={"o"+op.id} className="rounded-2xl bg-surface p-5"><p className="text-xs font-semibold text-muted">OPPORTUNITY · {op.category}</p><h3 className="mt-2 font-bold">{op.title}</h3><p className="mt-2 line-clamp-3 text-sm text-muted">{op.description}</p><a href="/opportunities" className="mt-3 inline-block text-sm font-semibold underline">View opportunities</a></article>)}</div>
      {!feed.posts.length&&!feed.events.length&&!feed.opportunities.length&&<div className="mt-4 rounded-2xl border border-dashed border-line p-8 text-center"><p className="font-semibold">Your topic feed is ready to grow.</p><p className="mt-2 text-sm text-muted">Follow a few topics and relevant member activity will appear here as the community publishes it.</p></div>}
    </section>
  </div></main>;
}
