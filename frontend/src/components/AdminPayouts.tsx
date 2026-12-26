"use client";
import { useCallback, useEffect, useState } from "react";
import { api } from "@/lib/api";

type Mentor = { mentor_id: number; mentor: string; email: string; upi_id: string; sessions: number; gross: number; fee: number; earned: number; paid_out: number; owed: number; refunds_pending: number };
type Data = { fee_percent: number; total_owed: number; mentors: Mentor[]; history: { id: number; mentor: string; amount: number; reference: string; note: string; created_at: string }[] };
const rupees = (n: number) => `₹${n.toLocaleString("en-IN", { maximumFractionDigits: 2 })}`;
const input = "rounded-lg border border-line bg-surface px-3 py-2 text-sm";

/** Admin: what each mentor is owed, and a place to record the payout once you have sent the money. */
export default function AdminPayouts() {
  const [d, setD] = useState<Data | null>(null), [open, setOpen] = useState<number | null>(null), [amount, setAmount] = useState(""), [ref, setRef] = useState(""), [msg, setMsg] = useState("");
  const load = useCallback(() => api<Data>("/payments/admin/payouts").then(setD).catch((x) => setMsg(x instanceof Error ? x.message : "Could not load payouts.")), []);
  useEffect(() => { load(); }, [load]);
  async function record(m: Mentor) {
    setMsg("");
    try {
      await api("/payments/admin/payouts", { method: "POST", body: { mentor_id: m.mentor_id, amount_inr: Number(amount), reference: ref } });
      setOpen(null); setAmount(""); setRef(""); setMsg(`Recorded ${rupees(Number(amount))} paid to ${m.mentor}.`); load();
    } catch (x) { setMsg(x instanceof Error ? x.message : "Could not record the payout."); }
  }
  if (!d) return msg ? <p className="mt-5 text-sm text-muted">{msg}</p> : null;
  return (
    <section className="mt-5 rounded-2xl border border-line bg-surface p-5" data-testid="admin-payouts">
      <h2 className="font-semibold">Mentor payouts</h2>
      <p className="mt-1 text-2xl font-semibold tabular-nums">{rupees(d.total_owed)} <span className="text-sm font-normal text-muted">owed to mentors</span></p>
      <p className="mt-1 text-xs text-muted">Send the money by UPI or bank transfer, then record it here with the transfer reference. Crosslore keeps {d.fee_percent}% of each session.</p>
      {msg && <p role="status" className="mt-2 text-sm font-medium">{msg}</p>}
      <div className="mt-3 overflow-x-auto"><table className="w-full min-w-[640px] text-left text-sm">
        <thead className="text-xs text-muted"><tr><th className="py-2 pr-3">Mentor</th><th className="pr-3">Sessions</th><th className="pr-3">Earned</th><th className="pr-3">Paid out</th><th className="pr-3">Owed</th><th className="pr-3">Pay to</th><th /></tr></thead>
        <tbody>{d.mentors.map((m) => <tr key={m.mentor_id} className="border-t border-line align-top">
          <td className="py-2 pr-3 font-semibold">{m.mentor}<div className="text-xs font-normal text-muted">{m.email}</div>{m.refunds_pending > 0 && <div className="text-xs font-normal text-red-600">{m.refunds_pending} refund(s) pending</div>}</td>
          <td className="pr-3 tabular-nums">{m.sessions}</td><td className="pr-3 tabular-nums">{rupees(m.earned)}</td><td className="pr-3 tabular-nums">{rupees(m.paid_out)}</td>
          <td className="pr-3 font-semibold tabular-nums">{rupees(m.owed)}</td><td className="pr-3">{m.upi_id || <span className="text-muted">No UPI ID yet</span>}</td>
          <td>{m.owed > 0 && (open === m.mentor_id
            ? <form className="flex flex-wrap gap-2" onSubmit={(e) => { e.preventDefault(); record(m); }}>
                <input aria-label="Amount in rupees" inputMode="decimal" required value={amount} onChange={(e) => setAmount(e.target.value)} placeholder="Amount ₹" className={`${input} w-28`} />
                <input aria-label="Transfer reference" required minLength={2} value={ref} onChange={(e) => setRef(e.target.value)} placeholder="UTR / reference" className={`${input} w-40`} />
                <button className="rounded-lg bg-accent-grad px-3 py-2 text-xs font-semibold">Record</button>
                <button type="button" onClick={() => setOpen(null)} className="rounded-lg border border-line px-3 py-2 text-xs">Cancel</button>
              </form>
            : <button type="button" onClick={() => { setOpen(m.mentor_id); setAmount(String(m.owed)); setRef(""); }} className="rounded-lg border border-line px-3 py-2 text-xs font-semibold">Mark as paid</button>)}</td>
        </tr>)}</tbody></table>
        {!d.mentors.length && <p className="py-6 text-center text-sm text-muted">No paid mentor sessions yet.</p>}</div>
      {d.history.length > 0 && <><h3 className="mt-5 text-sm font-semibold">Payout history</h3>
        <ul className="mt-2 divide-y divide-line text-sm">{d.history.map((h) => <li key={h.id} className="flex flex-wrap justify-between gap-2 py-2"><span>{new Date(h.created_at).toLocaleDateString("en-IN", { day: "numeric", month: "short", year: "numeric" })} · {h.mentor} · {h.reference}</span><b className="tabular-nums">{rupees(h.amount)}</b></li>)}</ul></>}
    </section>
  );
}
