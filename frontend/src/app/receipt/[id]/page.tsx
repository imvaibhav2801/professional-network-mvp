"use client";
import { use, useEffect, useState } from "react";
import { api, getToken, signInUrl } from "@/lib/api";
import Logo from "@/components/Logo";

type Receipt = { number: string; date: string; currency: string; buyer: { name: string; email: string }; seller: { name: string; address: string; gstin: string }; items: { description: string; amount: number }[]; total: number; razorpay_payment_id: string; note: string; tax_note: string };
const money = (n: number) => `₹${n.toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;

export default function ReceiptPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const [r, setR] = useState<Receipt | null>(null), [err, setErr] = useState("");
  useEffect(() => {
    if (!getToken()) { setErr("Sign in to see this receipt."); return; }
    api<Receipt>(`/payments/receipts/${encodeURIComponent(id)}`).then(setR).catch((x) => setErr(x instanceof Error ? x.message : "Could not load the receipt."));
  }, [id]);
  if (err) return <main className="mx-auto max-w-xl px-6 py-16"><p role="alert" className="text-sm">{err}</p>{err.startsWith("Sign in") && <a href={signInUrl()} className="mt-4 inline-block rounded-lg bg-accent-grad px-5 py-2.5 text-sm font-semibold">Sign in</a>}</main>;
  if (!r) return <main className="mx-auto max-w-xl px-6 py-16 text-sm text-muted">Loading receipt…</main>;
  return (
    <main className="mx-auto max-w-2xl px-6 py-10 print:max-w-none print:py-0" data-testid="receipt">
      <div className="mb-6 flex items-center justify-between print:hidden"><a href="/settings" className="text-sm font-semibold underline">Back to settings</a><button type="button" onClick={() => window.print()} className="rounded-lg bg-accent-grad px-5 py-2.5 text-sm font-semibold">Print or save as PDF</button></div>
      <article className="rounded-2xl border border-line bg-surface p-8 print:border-0 print:bg-white print:p-0 print:text-black">
        <header className="flex flex-wrap items-start justify-between gap-4"><div><Logo /><p className="mt-3 text-sm font-semibold">{r.seller.name}</p>{r.seller.address && <p className="whitespace-pre-line text-xs text-muted">{r.seller.address}</p>}{r.seller.gstin && <p className="text-xs text-muted">GSTIN {r.seller.gstin}</p>}</div>
          <div className="text-right"><h1 className="text-2xl font-semibold tracking-tight">Payment receipt</h1><p className="mt-1 text-sm font-semibold tabular-nums">{r.number}</p><p className="text-xs text-muted">{new Date(r.date).toLocaleDateString("en-IN", { day: "numeric", month: "long", year: "numeric" })}</p></div></header>
        <section className="mt-6"><h2 className="text-xs font-semibold text-muted">Received from</h2><p className="text-sm font-semibold">{r.buyer.name}</p><p className="text-xs text-muted">{r.buyer.email}</p></section>
        <table className="mt-6 w-full text-left text-sm"><thead className="text-xs text-muted"><tr><th className="py-2">Description</th><th className="py-2 text-right">Amount</th></tr></thead>
          <tbody>{r.items.map((i, k) => <tr key={k} className="border-t border-line"><td className="py-3 pr-4">{i.description}</td><td className="py-3 text-right tabular-nums">{money(i.amount)}</td></tr>)}</tbody>
          <tfoot><tr className="border-t border-line"><td className="py-3 font-semibold">Total paid</td><td className="py-3 text-right text-[1rem] font-semibold tabular-nums">{money(r.total)}</td></tr></tfoot></table>
        <p className="mt-4 text-xs text-muted">Payment reference {r.razorpay_payment_id}</p>
        {r.note && <p className="mt-1 text-xs text-muted">{r.note}</p>}{r.tax_note && <p className="mt-1 text-xs text-muted">{r.tax_note}</p>}
      </article>
    </main>
  );
}
