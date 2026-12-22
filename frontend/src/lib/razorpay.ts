import { api } from "@/lib/api";

type Order = { order_id: string; amount: number; currency: string; key_id: string; prefill: { name: string; email: string } };
type Done = { razorpay_order_id: string; razorpay_payment_id: string; razorpay_signature: string };
type Checkout = { open: () => void; on: (e: string, cb: (r: { error?: { description?: string } }) => void) => void };
declare global { interface Window { Razorpay?: new (opts: Record<string, unknown>) => Checkout } }

function loadScript(): Promise<void> {
  return new Promise((resolve, reject) => {
    if (window.Razorpay) return resolve();
    const s = document.createElement("script");
    s.src = "https://checkout.razorpay.com/v1/checkout.js";
    s.onload = () => resolve();
    s.onerror = () => reject(new Error("Could not load the payment window. Check your connection and try again."));
    document.head.appendChild(s);
  });
}

export const paymentsEnabled = () => api<{ enabled: boolean }>("/payments/config", { auth: false }).then((d) => d.enabled).catch(() => false);

/** Opens Razorpay Checkout for an order created by our server, then has the server verify it. Rejects if the person closes the window. */
export async function pay(order: Order, description: string): Promise<{ status: string; purpose: string; note: string }> {
  await loadScript();
  const done = await new Promise<Done>((resolve, reject) => {
    const rz = new window.Razorpay!({
      key: order.key_id, order_id: order.order_id, amount: order.amount, currency: order.currency,
      name: "Crosslore", description, prefill: order.prefill, theme: { color: "#000000" },
      handler: (r: Done) => resolve(r),
      modal: { ondismiss: () => reject(new Error("Payment cancelled. You have not been charged.")) },
    });
    rz.on("payment.failed", (r) => reject(new Error(r.error?.description || "The payment failed. You have not been charged.")));
    rz.open();
  });
  return api("/payments/verify", { method: "POST", body: done });
}
