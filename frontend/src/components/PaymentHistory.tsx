"use client";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { useT } from "@/lib/i18n";

type Row = { id: number; purpose: string; amount: number; status: string; paid_at: string | null; has_receipt: boolean };

/** Past payments with a link to a printable receipt. Shows nothing until the member has paid for something. */
export default function PaymentHistory() {
  const { t } = useT();
  const [rows, setRows] = useState<Row[]>([]);
  useEffect(() => { api<{ history: Row[] }>("/payments/me").then((d) => setRows(d.history || [])).catch(() => {}); }, []);
  if (!rows.length) return null;
  return (
    <section className="rounded-2xl border border-line bg-surface p-5" data-testid="payment-history">
      <h2 className="text-[1rem] font-semibold">{t("Payments and receipts")}</h2>
      <ul className="mt-3 divide-y divide-line text-sm">{rows.map((p) => (
        <li key={p.id} className="flex flex-wrap items-center justify-between gap-2 py-2.5">
          <span>{p.paid_at ? new Date(p.paid_at).toLocaleDateString("en-IN", { day: "numeric", month: "short", year: "numeric" }) : ""} · {p.purpose === "plan" ? t("Plan") : t("Mentor session")} · <b className="tabular-nums">₹{p.amount.toLocaleString("en-IN")}</b></span>
          {p.has_receipt ? <a href={`/receipt/${p.id}`} className="font-semibold underline">{t("View receipt")}</a> : <span className="text-xs text-muted">{p.status === "needs_refund" ? t("Refund on its way") : ""}</span>}
        </li>))}</ul>
    </section>
  );
}
