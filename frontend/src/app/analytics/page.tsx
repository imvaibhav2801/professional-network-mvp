"use client";
import { useEffect, useState } from "react";
import AppHeader from "@/components/AppHeader";
import { api, getToken } from "@/lib/api";

type Daily = { date: string; views: number };
type Activity = {website_seconds_7d:number;website_seconds_30d:number;website_seconds_total:number;call_seconds_7d:number;call_seconds_30d:number;call_seconds_total:number;call_sessions_30d:number;sections_30d:{name:string;seconds:number}[];tracked_since:string|null};
type Data = {
  completeness: { score: number; level: string; items: { label: string; weight: number; done: boolean; href: string }[] };
  views: { total: number; last_7_days: number; last_30_days: number; previous_30_days: number; daily: Daily[] };
  audience: { industries: { name: string; count: number }[]; roles: { name: string; count: number }[] };
  network: { connections: number; new_this_month: number; pending_requests: number; followers: number; following: number };
  content: { posts: number; reactions: number; comments: number; saves: number; top_posts: { id: number; excerpt: string; reactions: number; comments: number }[] };
  credibility: { skills: number; endorsements: number; top_endorsed: { skill: string; count: number }[]; recommendations: number; reputation_points: number };
  hidden_viewers?: number;
  recent_viewers: { viewer_id: number; name: string; headline: string; viewed_at: string }[];
  next_steps: string[];
};

const card = "rounded-2xl border border-line bg-surface p-5";
const fmt=(n:number)=>{const h=Math.floor(n/3600),m=Math.floor((n%3600)/60);return h?`${h}h ${m}m`:`${m}m`;};

function Stat({ label, value, hint }: { label: string; value: number | string; hint?: string }) {
  return <div className="rounded-xl border border-line bg-surface-2 p-4"><p className="text-xs font-medium text-muted">{label}</p><p className="mt-1 text-2xl font-bold">{value}</p>{hint && <p className="mt-0.5 text-[11px] text-muted">{hint}</p>}</div>;
}
function Bars({ rows }: { rows: { name: string; count: number }[] }) {
  const max = Math.max(1, ...rows.map((r) => r.count));
  if (!rows.length) return <p className="text-sm text-muted">Not enough views yet.</p>;
  return <ul className="space-y-2.5">{rows.map((r) => <li key={r.name}><div className="flex justify-between text-xs"><span className="font-medium text-soft">{r.name}</span><span className="text-muted">{r.count}</span></div><div className="mt-1 h-2 overflow-hidden rounded-full bg-surface-2 ring-1 ring-line"><div className="h-full rounded-full bg-ink" style={{ width: `${(r.count / max) * 100}%` }} /></div></li>)}</ul>;
}
function Ring({ score }: { score: number }) {
  const r = 52, c = 2 * Math.PI * r;
  return <svg width="132" height="132" viewBox="0 0 132 132" role="img" aria-label={`Profile ${score} percent complete`}><circle cx="66" cy="66" r={r} fill="none" stroke="currentColor" strokeWidth="10" className="text-surface-2" /><circle cx="66" cy="66" r={r} fill="none" stroke="currentColor" strokeWidth="10" strokeLinecap="round" strokeDasharray={c} strokeDashoffset={c * (1 - score / 100)} transform="rotate(-90 66 66)" className="text-ink" /><text x="66" y="72" textAnchor="middle" className="fill-current text-[28px] font-bold">{score}%</text></svg>;
}
function Chart({ daily }: { daily: Daily[] }) {
  const max = Math.max(1, ...daily.map((d) => d.views));
  const w = 600, h = 140, bw = w / daily.length;
  return <svg viewBox={`0 0 ${w} ${h + 22}`} className="w-full" role="img" aria-label="Profile views per day, last 30 days">
    {[0, 0.5, 1].map((t) => <line key={t} x1="0" x2={w} y1={h - t * h} y2={h - t * h} stroke="currentColor" className="text-line" strokeDasharray={t ? "3 4" : undefined} />)}
    {daily.map((d, i) => { const bh = (d.views / max) * (h - 8); return <rect key={d.date} x={i * bw + 2} y={h - bh} width={bw - 4} height={Math.max(bh, d.views ? 3 : 0)} rx="2" className="fill-current text-ink"><title>{`${d.date}: ${d.views} view${d.views === 1 ? "" : "s"}`}</title></rect>; })}
    <text x="0" y={h + 16} className="fill-current text-[10px] text-muted">{daily[0]?.date.slice(5)}</text>
    <text x={w} y={h + 16} textAnchor="end" className="fill-current text-[10px] text-muted">{daily[daily.length - 1]?.date.slice(5)}</text>
  </svg>;
}

export default function AnalyticsPage() {
  const [d, setD] = useState<Data | null>(null);
  const [error, setError] = useState("");
  const [activity,setActivity]=useState<Activity|null>(null);
  useEffect(() => {
    if (!getToken()) { setError("Sign in to see your profile analytics."); return; }
    api<Data>("/insights/profile").then(setD).catch((e) => setError(e instanceof Error ? e.message : "Could not load analytics."));
    api<Activity>("/insights/activity").then(setActivity).catch(()=>{});
  }, []);
  const trend = d ? d.views.last_30_days - d.views.previous_30_days : 0;
  return <><AppHeader /><main className="min-h-screen px-4 pb-24 pt-8 text-ink"><div className="mx-auto max-w-5xl">
    <h1 className="text-3xl font-bold">Profile analytics</h1>
    <p className="mt-1 text-sm text-muted">How your profile is found, who looks at it, and what to improve next.</p>
    {error && <p className="mt-5 rounded-xl border border-line bg-surface p-4 text-sm">{error} <a href="/login" className="font-semibold underline">Sign in</a></p>}
    {!d && !error && <p className="mt-6 text-sm text-muted">Loading your numbers…</p>}
    {d && <>
      <div className="mt-6 grid gap-4 md:grid-cols-[auto_1fr]">
        <section className={card + " flex items-center gap-5"}><Ring score={d.completeness.score} /><div><p className="text-xs font-medium text-muted">Profile strength</p><p className="text-xl font-bold">{d.completeness.level}</p>{d.next_steps.length > 0 && <p className="mt-1 max-w-[220px] text-xs text-soft">Next: {d.next_steps[0].toLowerCase()}.</p>}</div></section>
        <section className={card}><div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
          <Stat label="Views, 30 days" value={d.views.last_30_days} hint={trend === 0 ? "Same as the month before" : `${trend > 0 ? "+" : ""}${trend} vs the month before`} />
          <Stat label="Views, 7 days" value={d.views.last_7_days} />
          <Stat label="Connections" value={d.network.connections} hint={`${d.network.new_this_month} new this month`} />
          <Stat label="Followers" value={d.network.followers} hint={`${d.network.following} following`} />
        </div></section>
      </div>
      <section className={card+" mt-4"}><div className="flex flex-wrap items-start justify-between gap-3"><div><h2 className="text-sm font-semibold">Professional activity</h2><p className="mt-1 text-xs text-muted">Active time on Crosslore and time spent in calls. Background tabs are excluded.</p></div><span className="rounded-full border border-line bg-surface-2 px-3 py-1 text-[11px] text-muted">Personal analytics · private</span></div>
        {activity?<><div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-4"><Stat label="Website time · 7 days" value={fmt(activity.website_seconds_7d)}/><Stat label="Website time · 30 days" value={fmt(activity.website_seconds_30d)}/><Stat label="Call time · 30 days" value={fmt(activity.call_seconds_30d)}/><Stat label="Call sessions · 30 days" value={activity.call_sessions_30d}/></div><div className="mt-4 grid gap-3 sm:grid-cols-2"><div className="rounded-xl border border-line bg-surface-2 p-4"><p className="text-xs text-muted">Total tracked website time</p><p className="mt-1 text-xl font-bold">{fmt(activity.website_seconds_total)}</p></div><div className="rounded-xl border border-line bg-surface-2 p-4"><p className="text-xs text-muted">Total tracked call time</p><p className="mt-1 text-xl font-bold">{fmt(activity.call_seconds_total)}</p></div></div><h3 className="mt-5 text-xs font-semibold text-soft">Where your time goes · last 30 days</h3><div className="mt-3 grid gap-2 sm:grid-cols-2">{activity.sections_30d.map(x=><div key={x.name} className="flex items-center justify-between rounded-lg border border-line px-3 py-2 text-xs"><span>{x.name}</span><b>{fmt(x.seconds)}</b></div>)}</div><p className="mt-3 text-[11px] text-muted">Tracking starts after deployment. It records active foreground time only, not message contents, keystrokes or other people’s activity.</p></>:<p className="mt-3 text-sm text-muted">Activity stats will appear after the tracker is deployed and you use Crosslore.</p>}</section>
      <section className={card + " mt-4"}><h2 className="text-sm font-semibold">Profile views, last 30 days</h2><div className="mt-3"><Chart daily={d.views.daily} /></div><p className="mt-1 text-xs text-muted">{d.views.total} views in total. Repeat views from one person within a day count once.</p></section>
      <div className="mt-4 grid gap-4 md:grid-cols-2">
        <section className={card}><h2 className="text-sm font-semibold">Who is viewing you: industries</h2><div className="mt-4"><Bars rows={d.audience.industries} /></div><h3 className="mt-5 text-sm font-semibold">Roles</h3><div className="mt-3"><Bars rows={d.audience.roles} /></div></section>
        <section className={card}><h2 className="text-sm font-semibold">Complete your profile</h2><ul className="mt-3 space-y-1.5">{d.completeness.items.map((i) => <li key={i.label}>{i.done ? <div className="flex items-center gap-2.5 rounded-lg px-2 py-1.5 text-sm text-muted"><span aria-hidden className="flex h-5 w-5 items-center justify-center rounded-full border border-line bg-surface-2 text-[11px]">✓</span><span className="line-through">{i.label}</span></div> : <a href={i.href} className="flex items-center gap-2.5 rounded-lg border border-transparent px-2 py-1.5 text-sm font-medium hover:border-line hover:bg-surface-2"><span aria-hidden className="h-5 w-5 rounded-full border border-ink" /><span className="flex-1">{i.label}</span><span className="text-[11px] text-muted">+{i.weight}%</span></a>}</li>)}</ul></section>
      </div>
      <div className="mt-4 grid gap-4 md:grid-cols-2">
        <section className={card}><h2 className="text-sm font-semibold">Content performance</h2><div className="mt-3 grid grid-cols-2 gap-3 sm:grid-cols-4"><Stat label="Posts" value={d.content.posts} /><Stat label="Appreciations" value={d.content.reactions} /><Stat label="Comments" value={d.content.comments} /><Stat label="Saves" value={d.content.saves} /></div>
          <h3 className="mt-5 text-xs font-semibold text-soft">Top posts</h3>{d.content.top_posts.length ? <ul className="mt-2 space-y-2">{d.content.top_posts.map((p) => <li key={p.id} className="rounded-lg border border-line bg-surface-2 p-3 text-sm"><p className="line-clamp-2">{p.excerpt}</p><p className="mt-1 text-[11px] text-muted">{p.reactions} appreciations · {p.comments} comments</p></li>)}</ul> : <p className="mt-2 text-sm text-muted">Share a post from the home page to see how it performs.</p>}</section>
        <section className={card}><h2 className="text-sm font-semibold">Credibility</h2><div className="mt-3 grid grid-cols-2 gap-3 sm:grid-cols-4"><Stat label="Skills" value={d.credibility.skills} /><Stat label="Endorsements" value={d.credibility.endorsements} /><Stat label="Recommendations" value={d.credibility.recommendations} /><Stat label="Reputation" value={d.credibility.reputation_points} hint="points" /></div>
          <h3 className="mt-5 text-xs font-semibold text-soft">Most endorsed skills</h3>{d.credibility.top_endorsed.length ? <div className="mt-3"><Bars rows={d.credibility.top_endorsed.map((s) => ({ name: s.skill, count: s.count }))} /></div> : <p className="mt-2 text-sm text-muted">Ask colleagues to endorse your top skills.</p>}</section>
      </div>
      <section className={card + " mt-4"}><h2 className="text-sm font-semibold">Recent viewers</h2>{d.recent_viewers.length ? <ul className="mt-3 divide-y divide-line">{d.recent_viewers.map((v, i) => <li key={i} className="flex items-center justify-between gap-3 py-2.5"><a href={`/profile/${v.viewer_id}`} className="min-w-0"><p className="truncate text-sm font-semibold">{v.name}</p><p className="truncate text-xs text-muted">{v.headline || "Crosslore member"}</p></a><span className="shrink-0 text-[11px] text-muted">{new Date(v.viewed_at).toLocaleDateString()}</span></li>)}</ul> : <p className="mt-2 text-sm text-muted">No views yet. Complete your profile and share a post to get discovered.</p>}{!!d.hidden_viewers && <p className="mt-3 rounded-lg bg-surface-2 p-3 text-xs text-soft">{d.hidden_viewers} more recent viewer{d.hidden_viewers === 1 ? "" : "s"} hidden on the Free plan. <a href="/pricing" className="font-semibold underline">See plans</a></p>}</section>
    </>}
  </div></main></>;
}
