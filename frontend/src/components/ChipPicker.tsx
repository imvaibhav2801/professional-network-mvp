"use client";
import { useId, useMemo, useState } from "react";

/** Multi-select with search, suggestions and free text. Keeps the profile list-of-strings format. */
export default function ChipPicker({ label, value, onChange, options, groups, max = 30, placeholder = "Search or type to add", hint }: {
  label: string; value: string[]; onChange: (v: string[]) => void; options?: string[]; groups?: Record<string, string[]>; max?: number; placeholder?: string; hint?: string;
}) {
  const [q, setQ] = useState("");
  const [open, setOpen] = useState(false);
  const id = useId();
  const all = useMemo(() => options || Object.values(groups || {}).flat(), [options, groups]);
  const lower = new Set(value.map((v) => v.toLowerCase()));
  const matches = useMemo(() => {
    const t = q.trim().toLowerCase();
    return all.filter((o) => !lower.has(o.toLowerCase()) && (!t || o.toLowerCase().includes(t))).slice(0, 8);
  }, [all, q, value]); // eslint-disable-line react-hooks/exhaustive-deps
  const full = value.length >= max;

  function add(raw: string) {
    const v = raw.trim().replace(/\s+/g, " ").slice(0, 60);
    if (!v || full || lower.has(v.toLowerCase())) { setQ(""); return; }
    const canonical = all.find((o) => o.toLowerCase() === v.toLowerCase()) || v;
    onChange([...value, canonical]); setQ("");
  }
  const remove = (v: string) => onChange(value.filter((x) => x !== v));
  const showCustom = q.trim() && !all.some((o) => o.toLowerCase() === q.trim().toLowerCase()) && !lower.has(q.trim().toLowerCase());

  return (
    <div>
      <div className="flex items-baseline justify-between"><label htmlFor={id} className="text-sm font-medium">{label}</label><span className="text-xs text-muted">{value.length}/{max}</span></div>
      {hint && <p className="mt-0.5 text-xs text-muted">{hint}</p>}
      <div className="relative mt-2">
        <div className="flex flex-wrap gap-2 rounded-xl border border-line bg-surface p-2 focus-within:ring-2 focus-within:ring-line">
          {value.map((v) => <span key={v} className="inline-flex items-center gap-1 rounded-full bg-surface-2 py-1 pl-3 pr-1.5 text-xs font-medium text-ink">{v}<button type="button" onClick={() => remove(v)} aria-label={`Remove ${v}`} className="flex h-4 w-4 items-center justify-center rounded-full text-muted hover:bg-line hover:text-ink">×</button></span>)}
          <input id={id} value={q} disabled={full} onChange={(e) => { setQ(e.target.value); setOpen(true); }} onFocus={() => setOpen(true)} onBlur={() => setTimeout(() => setOpen(false), 120)}
            onKeyDown={(e) => { if (e.key === "Enter" || e.key === ",") { e.preventDefault(); add(matches[0] && q.trim() && matches[0].toLowerCase().startsWith(q.trim().toLowerCase()) ? matches[0] : q); } else if (e.key === "Escape") setOpen(false); else if (e.key === "Backspace" && !q && value.length) remove(value[value.length - 1]); }}
            placeholder={full ? "Limit reached" : value.length ? "" : placeholder} className="min-w-[8rem] flex-1 bg-transparent px-2 py-1 text-sm outline-none" />
        </div>
        {open && !full && (matches.length > 0 || showCustom) && (
          <ul role="listbox" className="absolute z-20 mt-1 max-h-60 w-full overflow-auto rounded-xl border border-line bg-surface p-1 shadow-lg">
            {matches.map((m) => <li key={m}><button type="button" role="option" aria-selected={false} onMouseDown={(e) => e.preventDefault()} onClick={() => add(m)} className="block w-full rounded-lg px-3 py-2 text-left text-sm hover:bg-surface-2">{m}</button></li>)}
            {showCustom && <li><button type="button" onMouseDown={(e) => e.preventDefault()} onClick={() => add(q)} className="block w-full rounded-lg px-3 py-2 text-left text-sm font-semibold text-accent-ink hover:bg-surface-2">Add “{q.trim()}”</button></li>}
          </ul>)}
      </div>
      {groups && !full && (
        <details className="mt-2 text-xs"><summary className="cursor-pointer font-semibold text-accent-ink">Browse suggestions</summary>
          <div className="mt-2 space-y-3">{Object.entries(groups).map(([g, items]) => <div key={g}><div className="mb-1 font-semibold text-muted">{g}</div><div className="flex flex-wrap gap-1.5">{items.filter((i) => !lower.has(i.toLowerCase())).map((i) => <button type="button" key={i} onClick={() => add(i)} className="rounded-full border border-line px-2.5 py-1 hover:bg-surface-2">+ {i}</button>)}</div></div>)}</div></details>)}
      {!groups && options && !full && !value.length && <div className="mt-2 flex flex-wrap gap-1.5">{options.slice(0, 8).map((i) => <button type="button" key={i} onClick={() => add(i)} className="rounded-full border border-line px-2.5 py-1 text-xs hover:bg-surface-2">+ {i}</button>)}</div>}
    </div>
  );
}
