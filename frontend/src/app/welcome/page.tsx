"use client";
import { useEffect, useState } from "react";
import AppHeader from "@/components/AppHeader";
import Avatar from "@/components/Avatar";
import ConnectButton, { useConnectionStates } from "@/components/ConnectButton";
import { api, getToken } from "@/lib/api";
import { useT } from "@/lib/i18n";

type Person = { user_id: number; profile_id: number; display_name: string; headline: string; reason: string };
type Item = { label: string; weight: number; done: boolean; href: string };

export default function WelcomePage() {
  const { t } = useT();
  const [score, setScore] = useState<number | null>(null), [next, setNext] = useState<Item | null>(null), [people, setPeople] = useState<Person[]>([]), [ready, setReady] = useState(false);
  const { states, set, refresh } = useConnectionStates(people.map((p) => p.user_id));
  useEffect(() => {
    if (!getToken()) { window.location.href = "/login"; return; }
    api<{ completeness: { score: number; items: Item[] } }>("/insights/profile").then((r) => { setScore(r.completeness.score); setNext(r.completeness.items.filter((i) => !i.done).sort((a, b) => b.weight - a.weight)[0] || null); }).catch(() => {});
    api<Person[]>("/network/suggestions?limit=4").then(setPeople).catch(() => {}).finally(() => setReady(true));
  }, []);
  const requested = people.filter((p) => ["pending_out", "connected"].includes(states[String(p.user_id)]?.state)).length;
  const steps: [string, string, string, boolean][] = [
    [t("Finish your profile"), score === null ? "" : score >= 80 ? t("Your profile is in great shape.") : next ? `${t("Next:")} ${next.label}.` : t("Add a few more details."), next?.href || "/profile/edit", (score ?? 0) >= 80],
    [t("Say hello to someone"), t("Send a connection request with a short note."), "#people", requested > 0],
    [t("Introduce yourself"), t("Write your first post: what you do and what you're looking for."), "/", false],
    [t("Join a room or group"), t("Collaborate on a project, or find a study group."), "/engage", false],
    [t("Ask or offer help"), t("Post a question, or offer your skills to the network."), "/ask", false],
    [t("Invite someone you know"), t("A network is better with people you trust in it."), "/invite", false],
  ];
  return <main className="cl-page min-h-screen bg-transparent text-ink"><AppHeader />
    <div className="mx-auto max-w-3xl px-4 py-10">
      <h1 className="text-3xl font-semibold tracking-tight">{t("Welcome to Crosslore")}</h1>
      <p className="mt-2 text-soft">{t("Six quick steps to get value on day one. You can do them in any order and skip any.")}</p>
      <ol className="mt-7 space-y-3">{steps.map(([title, d, href, done], i) => (
        <li key={title} className="flex items-center gap-4 rounded-2xl border border-line bg-surface p-4 shadow-sm">
          <span aria-hidden className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-full text-sm font-bold ${done ? "bg-ink text-[#f4ff3c]" : "bg-[#f4ff3c] text-ink"}`}>{done ? "✓" : i + 1}</span>
          <div className="min-w-0 flex-1"><h2 className="text-[1rem] font-semibold">{title}</h2><p className="text-sm text-soft">{d}</p></div>
          <a href={href} className="shrink-0 rounded-lg border border-line px-4 py-2 text-xs font-semibold hover:bg-surface-2">{done ? t("Review") : t("Start")}</a>
        </li>))}</ol>
      <section id="people" className="mt-10" aria-labelledby="ppl">
        <h2 id="ppl" className="text-xl font-semibold tracking-tight">{t("People you may want to know")}</h2>
        {ready && !people.length && <p className="mt-3 rounded-2xl border border-dashed border-line p-6 text-sm text-muted">{t("No suggestions yet. Add skills and interests to your profile and they will appear here.")}</p>}
        <ul className="mt-4 grid gap-3 sm:grid-cols-2">{people.map((p) => (
          <li key={p.user_id} className="rounded-2xl border border-line bg-surface p-4 shadow-sm"><div className="flex items-center gap-3"><Avatar id={p.profile_id} name={p.display_name} size={44} /><div className="min-w-0"><a href={`/profile/${p.profile_id}`} className="block truncate font-semibold hover:underline">{p.display_name}</a><p className="truncate text-xs text-muted">{p.headline || t("Crosslore member")}</p></div></div>
            <p className="mt-2 text-xs text-soft">{p.reason}</p><div className="mt-3"><ConnectButton userId={p.user_id} name={p.display_name} profileId={p.profile_id} context={p.reason} state={states[String(p.user_id)]} onChange={(s) => { set(p.user_id, s); refresh(); }} size="sm" /></div></li>))}</ul>
      </section>
      <p className="mt-10 text-center"><a href="/" className="text-sm font-semibold underline">{t("Go to my feed")}</a></p>
    </div></main>;
}
