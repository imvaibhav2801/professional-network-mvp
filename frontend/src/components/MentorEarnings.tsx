"use client";
import { useCallback, useEffect, useState } from "react";
import { api } from "@/lib/api";
import { useT } from "@/lib/i18n";

type Earnings = { sessions: number; gross: number; fee: number; earned: number; paid_out: number; owed: number; refunds_pending: number; fee_percent: number; upi_id: string; payouts: { id: number; amount: number; reference: string; created_at: string }[] };
const rupees = (n: number) => `₹${n.toLocaleString("en-IN", { maximumFractionDigits: 2 })}`;

/** Mentor side: what paid sessions have earned, what has been paid out, and where to pay. */
export default function MentorEarnings() {
  const { t } = useT();
  const [e, setE] = useState<Earnings | null>(null), [upi, setUpi] = useState(""), [msg, setMsg] = useState("");
  const load = useCallback(() => api<Earnings>("/payments/earnings").then((d) => { setE(d); setUpi(d.upi_id); }).catch(() => {}), []);
  useEffect(() => { load(); }, [load]);
  if (!e || (!e.sessions && !e.payouts.length && !e.refunds_pending)) return null;
  async function save() {
    setMsg("");
    try { await api("/payments/payout-info", { method: "PUT", body: { upi_id: upi } }); setMsg(t("Saved.")); }
    catch (x) { setMsg(x instanceof Error ? x.message : t("Could not save.")); }
  }
  const cell = "rounded-xl border border-line bg-surface-2 p-3";
  return (
    <div className="mt-5 rounded-2xl border border-line bg-surface p-5" data-testid="mentor-earnings">
      <h2 className="font-semibold">{t("Your earnings")}</h2>
      <p className="mt-1 text-xs text-muted">{t("Paid sessions are collected by Crosslore and paid out to you by hand. Enter your UPI ID so we know where to send it.")}{e.fee_percent > 0 && ` ${t("Crosslore keeps")} ${e.fee_percent}%.`}</p>
      <dl className="mt-3 grid grid-cols-2 gap-2 sm:grid-cols-4">
        <div className={cell}><dt className="text-xs text-muted">{t("Paid sessions")}</dt><dd className="text-lg font-semibold tabular-nums">{e.sessions}</dd></div>
        <div className={cell}><dt className="text-xs text-muted">{t("You earned")}</dt><dd className="text-lg font-semibold tabular-nums">{rupees(e.earned)}</dd></div>
        <div className={cell}><dt className="text-xs text-muted">{t("Paid out")}</dt><dd className="text-lg font-semibold tabular-nums">{rupees(e.paid_out)}</dd></div>
        <div className={cell}><dt className="text-xs text-muted">{t("Waiting to be paid")}</dt><dd className="text-lg font-semibold tabular-nums">{rupees(e.owed)}</dd></div>
      </dl>
      <div className="mt-3 flex flex-wrap items-center gap-2">
        <label className="text-xs font-semibold" htmlFor="upi">{t("UPI ID")}</label>
        <input id="upi" value={upi} onChange={(ev) => setUpi(ev.target.value)} placeholder="name@bank" className="rounded-lg border border-line bg-surface px-3 py-2 text-sm" />
        <button type="button" onClick={save} className="rounded-lg bg-accent-grad px-4 py-2 text-xs font-semibold">{t("Save")}</button>
        {msg && <span role="status" className="text-xs text-muted">{msg}</span>}
      </div>
      {e.payouts.length > 0 && <ul className="mt-4 divide-y divide-line text-sm">{e.payouts.map((p) => <li key={p.id} className="flex justify-between gap-3 py-2"><span>{new Date(p.created_at).toLocaleDateString("en-IN", { day: "numeric", month: "short", year: "numeric" })} · {t("Reference")} {p.reference}</span><b className="tabular-nums">{rupees(p.amount)}</b></li>)}</ul>}
    </div>
  );
}
