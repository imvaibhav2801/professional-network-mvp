"use client";
import { useCallback, useEffect, useState } from "react";
import AppHeader from "@/components/AppHeader";
import Avatar from "@/components/Avatar";
import ConnectButton, { useConnectionStates } from "@/components/ConnectButton";
import { api, getToken } from "@/lib/api";

type Person = { user_id: number; profile_id: number | null; display_name: string; headline?: string; role?: string; industry?: string };
type Row = { id: number; status: string; message: string; created_at: string; direction: "incoming" | "outgoing"; person: Person };
type Suggestion = Person & { reason: string; mutual: number; verified?: boolean };

export default function NetworkPage() {
  const [rows, setRows] = useState<Row[]>([]);
  const [sugg, setSugg] = useState<Suggestion[]>([]);
  const [invite, setInvite] = useState<{ link: string; referred: number } | null>(null);
  const [error, setError] = useState("");
  const [note, setNote] = useState("");
  const [loaded, setLoaded] = useState(false);
  const [tab, setTab] = useState<"connections" | "invitations" | "sent">("connections");

  const load = useCallback(async () => {
    if (!getToken()) { setError("Sign in to see your network."); setLoaded(true); return; }
    try {
      const [r, s, i] = await Promise.all([api<Row[]>("/connections/"), api<Suggestion[]>("/network/suggestions"), api("/invites/me")]);
      setRows(r); setSugg(s); setInvite(i);
    } catch (e) { setError(e instanceof Error ? e.message : "Could not load your network."); }
    setLoaded(true);
  }, []);
  useEffect(() => { load(); }, [load]);

  const { states, set } = useConnectionStates(sugg.map((s) => s.user_id));
  const connections = rows.filter((r) => r.status === "accepted");
  const incoming = rows.filter((r) => r.status === "pending" && r.direction === "incoming");
  const sent = rows.filter((r) => r.status === "pending" && r.direction === "outgoing");

  async function act(r: Row, kind: "accepted" | "declined" | "withdrawn" | "remove") {
    setError("");
    try {
      if (kind === "remove") {
        if (!confirm(`Remove ${r.person.display_name} from your connections?`)) return;
        await api(`/connections/${r.id}`, { method: "DELETE" });
      } else await api(`/connections/${r.id}`, { method: "PATCH", body: { status: kind } });
      setNote(kind === "accepted" ? `You are now connected with ${r.person.display_name}.` : kind === "declined" ? "Invitation declined." : kind === "withdrawn" ? "Invitation withdrawn." : "Connection removed.");
      load();
    } catch (e) { setError(e instanceof Error ? e.message : "Could not update."); }
  }

  const sub = (p: Person) => p.headline || [p.role, p.industry].filter(Boolean).join(" · ") || "Crosslore member";
  const name = (p: Person) => (p.profile_id ? <a href={`/profile/${p.profile_id}`} className="font-semibold hover:underline">{p.display_name}</a> : <b>{p.display_name}</b>);
  const tabs = [["connections", `Connections (${connections.length})`], ["invitations", `Invitations (${incoming.length})`], ["sent", `Sent (${sent.length})`]] as const;

  return (
    <div className="min-h-screen text-ink">
      <AppHeader active="/network" />
      <main className="mx-auto grid max-w-6xl gap-5 px-4 py-6 lg:grid-cols-[1fr_320px]">
        <section>
          <h1 className="text-2xl font-semibold tracking-tight">My network</h1>
          {error && <p role="alert" className="mt-3 rounded-lg border border-line bg-surface-2 p-3 text-sm">{error}</p>}
          {note && <p role="status" className="mt-3 rounded-lg border border-line bg-surface-2 p-3 text-sm">{note}</p>}
          <div className="mt-4 flex gap-1 overflow-x-auto border-b border-line" role="tablist">
            {tabs.map(([k, l]) => <button key={k} role="tab" aria-selected={tab === k} onClick={() => setTab(k)} className={`whitespace-nowrap border-b-2 px-4 py-2.5 text-sm font-semibold ${tab === k ? "border-ink text-ink" : "border-transparent text-muted"}`}>{l}</button>)}
          </div>
          <div className="mt-4 space-y-3">
            {tab === "invitations" && incoming.map((r) => (
              <article key={r.id} className="rounded-2xl border border-line bg-surface p-4">
                <div className="flex items-start gap-3"><Avatar id={r.person.profile_id} name={r.person.display_name} size={48} />
                  <div className="min-w-0 flex-1"><div className="text-sm">{name(r.person)}</div><p className="text-xs text-muted">{sub(r.person)}</p>
                    {r.message && <p className="mt-2 rounded-lg bg-surface-2 p-3 text-sm text-soft">“{r.message}”</p>}
                    <time className="mt-2 block text-xs text-muted">{new Date(r.created_at).toLocaleDateString()}</time></div></div>
                <div className="mt-3 flex gap-2"><button onClick={() => act(r, "accepted")} className="rounded-lg bg-accent-grad px-4 py-2 text-xs font-semibold text-white">Accept</button><button onClick={() => act(r, "declined")} className="rounded-lg border border-line px-4 py-2 text-xs font-semibold">Ignore</button></div>
              </article>))}
            {tab === "sent" && sent.map((r) => (
              <article key={r.id} className="flex items-center gap-3 rounded-2xl border border-line bg-surface p-4"><Avatar id={r.person.profile_id} name={r.person.display_name} size={44} />
                <div className="min-w-0 flex-1 text-sm">{name(r.person)}<p className="truncate text-xs text-muted">{sub(r.person)}</p></div>
                <button onClick={() => act(r, "withdrawn")} className="rounded-lg border border-line px-3 py-2 text-xs font-semibold">Withdraw</button></article>))}
            {tab === "connections" && connections.map((r) => (
              <article key={r.id} className="flex items-center gap-3 rounded-2xl border border-line bg-surface p-4"><Avatar id={r.person.profile_id} name={r.person.display_name} size={48} />
                <div className="min-w-0 flex-1 text-sm">{name(r.person)}<p className="truncate text-xs text-muted">{sub(r.person)}</p></div>
                <a href={`/messages?to=${r.person.user_id}`} className="rounded-lg bg-surface-2 px-3 py-2 text-xs font-semibold text-accent-ink">Message</a>
                <button onClick={() => act(r, "remove")} className="rounded-lg border border-line px-3 py-2 text-xs text-muted">Remove</button></article>))}
            {loaded && !error && ((tab === "connections" && !connections.length) || (tab === "invitations" && !incoming.length) || (tab === "sent" && !sent.length)) && (
              <p className="rounded-2xl border border-dashed border-line bg-surface p-8 text-center text-sm text-muted">{tab === "connections" ? "No connections yet. Start with the people suggested for you." : tab === "invitations" ? "No pending invitations." : "No sent invitations."}</p>)}
          </div>
        </section>
        <aside className="space-y-4">
          <div className="rounded-2xl border border-line bg-surface p-4"><h2 className="text-sm font-semibold">People you may know</h2>
            <div className="mt-3 space-y-4">{sugg.slice(0, 6).map((s) => (
              <div key={s.user_id} className="flex items-start gap-3"><Avatar id={s.profile_id} name={s.display_name} size={40} />
                <div className="min-w-0 flex-1 text-sm">{name(s)}<p className="truncate text-xs text-muted">{sub(s)}</p><p className="mt-0.5 text-xs text-soft">{s.reason}</p>
                  <ConnectButton userId={s.user_id} name={s.display_name} state={states[String(s.user_id)]} context={s.reason} profileId={s.profile_id ?? undefined} onChange={(st) => set(s.user_id, st)} size="sm" className="mt-2 border border-line" /></div></div>))}
              {loaded && !sugg.length && <p className="text-xs text-muted">Suggestions appear as more people join.</p>}</div></div>
          {invite && <div className="rounded-2xl border border-line bg-surface p-4"><h2 className="text-sm font-semibold">Invite a colleague</h2><p className="mt-1 text-xs text-muted">{invite.referred} {invite.referred === 1 ? "person has" : "people have"} joined with your link.</p>
            <input readOnly value={invite.link} onFocus={(e) => e.currentTarget.select()} aria-label="Your invite link" className="mt-3 w-full rounded-lg bg-surface-2 px-3 py-2 text-xs" />
            <button onClick={() => { navigator.clipboard?.writeText(invite.link); setNote("Invite link copied."); }} className="mt-2 w-full rounded-lg bg-accent-grad py-2 text-xs font-semibold text-white">Copy link</button></div>}
        </aside>
      </main>
    </div>
  );
}
