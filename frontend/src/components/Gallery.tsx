"use client";
import { useCallback, useEffect, useState } from "react";
import { API, api } from "@/lib/api";

type Img = { id: number; caption: string; url: string };

async function toDataUrl(file: File): Promise<string> {
  const bitmap = await createImageBitmap(file);
  const scale = Math.min(1, 1600 / Math.max(bitmap.width, bitmap.height));
  const canvas = document.createElement("canvas");
  canvas.width = Math.round(bitmap.width * scale); canvas.height = Math.round(bitmap.height * scale);
  canvas.getContext("2d")!.drawImage(bitmap, 0, 0, canvas.width, canvas.height);
  return canvas.toDataURL("image/jpeg", 0.85);
}

/** Read-only gallery with a simple lightbox, for profile pages. */
export function GalleryView({ profileId, title }: { profileId: number; title?: string }) {
  const [items, setItems] = useState<Img[]>([]);
  const [open, setOpen] = useState<number | null>(null);
  useEffect(() => { api<Img[]>(`/profiles/${profileId}/gallery`).then(setItems).catch(() => {}); }, [profileId]);
  useEffect(() => {
    if (open === null) return;
    const k = (e: KeyboardEvent) => { if (e.key === "Escape") setOpen(null); if (e.key === "ArrowRight") setOpen((i) => (i === null ? i : (i + 1) % items.length)); if (e.key === "ArrowLeft") setOpen((i) => (i === null ? i : (i - 1 + items.length) % items.length)); };
    document.addEventListener("keydown", k); return () => document.removeEventListener("keydown", k);
  }, [open, items.length]);
  if (!items.length) return null;
  const cur = open === null ? null : items[open];
  const wrap = (c: React.ReactNode) => title ? <section className="rounded-2xl border border-line bg-surface p-5 sm:p-6"><h2 className="mb-4 text-lg font-semibold">{title}</h2>{c}</section> : <>{c}</>;
  return wrap(<>
    <ul className="grid grid-cols-2 gap-2 sm:grid-cols-3">{items.map((x, i) => <li key={x.id}><button type="button" onClick={() => setOpen(i)} className="group block w-full overflow-hidden rounded-xl border border-line bg-surface-2" aria-label={`Open photo${x.caption ? ": " + x.caption : ""}`}><img src={API + x.url} alt={x.caption || "Work sample"} loading="lazy" className="aspect-[4/3] w-full object-cover transition-transform group-hover:scale-[1.02]" /></button>{x.caption && <p className="mt-1 truncate text-[11px] text-muted">{x.caption}</p>}</li>)}</ul>
    {cur && <div role="dialog" aria-modal="true" aria-label="Photo viewer" className="fixed inset-0 z-[100] flex items-center justify-center bg-black/85 p-4" onClick={() => setOpen(null)}>
      <button type="button" onClick={() => setOpen(null)} aria-label="Close" className="absolute right-4 top-4 rounded-full bg-white/15 px-3 py-1.5 text-sm font-semibold text-white">Close</button>
      {items.length > 1 && <button type="button" onClick={(e) => { e.stopPropagation(); setOpen((open! - 1 + items.length) % items.length); }} aria-label="Previous photo" className="absolute left-3 rounded-full bg-white/15 px-3 py-2 text-white">‹</button>}
      <figure className="max-h-full max-w-4xl" onClick={(e) => e.stopPropagation()}><img src={API + cur.url} alt={cur.caption || "Work sample"} className="max-h-[80vh] rounded-lg object-contain" />{cur.caption && <figcaption className="mt-2 text-center text-sm text-white">{cur.caption}</figcaption>}</figure>
      {items.length > 1 && <button type="button" onClick={(e) => { e.stopPropagation(); setOpen((open! + 1) % items.length); }} aria-label="Next photo" className="absolute right-3 rounded-full bg-white/15 px-3 py-2 text-white">›</button>}
    </div>}
  </>);
}

/** Upload, caption and delete photos of your work. */
export function GalleryManager() {
  const [pid, setPid] = useState<number | null>(null);
  const [items, setItems] = useState<Img[]>([]);
  const [msg, setMsg] = useState("");
  const [busy, setBusy] = useState(false);
  const [max, setMax] = useState(6);
  useEffect(() => { api<{ limits: { gallery_photos: number } }>("/payments/me").then((d) => setMax(d.limits.gallery_photos)).catch(() => {}); }, []);
  const load = useCallback(async () => { try { const me = await api<{ id: number }>("/profiles/me"); setPid(me.id); setItems(await api<Img[]>(`/profiles/${me.id}/gallery`)); } catch {} }, []);
  useEffect(() => { load(); }, [load]);
  async function add(e: React.ChangeEvent<HTMLInputElement>) {
    const files = Array.from(e.target.files || []); e.target.value = "";
    setBusy(true); setMsg("");
    for (const f of files) {
      if (!f.type.startsWith("image/")) { setMsg("Only images can be added."); continue; }
      try { const item = await api<Img>("/profiles/me/gallery", { method: "POST", body: { data_url: await toDataUrl(f), caption: f.name.replace(/\.[^.]+$/, "").slice(0, 80) } }); setItems((v) => [...v, item]); }
      catch (err) { setMsg(err instanceof Error ? err.message : "Could not add this photo."); break; }
    }
    setBusy(false);
  }
  async function caption(id: number, text: string) { try { await api(`/profiles/me/gallery/${id}`, { method: "PATCH", body: { caption: text } }); } catch { setMsg("Could not save the caption."); } }
  async function remove(id: number) { try { await api(`/profiles/me/gallery/${id}`, { method: "DELETE" }); setItems((v) => v.filter((x) => x.id !== id)); } catch { setMsg("Could not remove the photo."); } }
  return <section className="mt-6 rounded-2xl border border-line bg-surface p-5">
    <div className="flex flex-wrap items-center justify-between gap-2"><div><h2 className="text-sm font-semibold">Work gallery</h2><p className="mt-1 text-xs text-muted">Photos of your work: dishes, builds, shoots, performances, artwork. Up to {max} photos on your plan.</p></div>
      <label className={`cursor-pointer rounded-lg bg-accent-grad px-4 py-2 text-xs font-semibold text-white ${busy || items.length >= max ? "pointer-events-none opacity-50" : ""}`}>{busy ? "Uploading…" : "Add photos"}<input type="file" accept="image/jpeg,image/png,image/webp" multiple onChange={add} className="sr-only" disabled={busy || items.length >= max} /></label></div>
    {msg && <p role="alert" className="mt-3 text-xs font-medium text-rose-700">{msg}</p>}
    {items.length ? <ul className="mt-4 grid grid-cols-2 gap-3 sm:grid-cols-3">{items.map((x) => <li key={x.id} className="rounded-xl border border-line p-2"><img src={API + x.url} alt={x.caption || "Work sample"} className="aspect-[4/3] w-full rounded-lg object-cover" /><input defaultValue={x.caption} maxLength={200} aria-label="Photo caption" placeholder="Add a caption" onBlur={(e) => e.target.value !== x.caption && caption(x.id, e.target.value)} className="mt-2 w-full rounded-md border border-line bg-surface px-2 py-1.5 text-xs" /><button type="button" onClick={() => remove(x.id)} className="mt-1 text-[11px] font-semibold text-rose-700">Remove</button></li>)}</ul> : <p className="mt-4 rounded-xl border border-dashed border-line p-6 text-center text-sm text-muted">No photos yet. Add a few of your best pieces so people can see the quality of your work.</p>}
    {pid === null && <p className="sr-only">Loading</p>}
  </section>;
}
