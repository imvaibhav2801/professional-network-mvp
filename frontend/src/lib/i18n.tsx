"use client";
import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { hi } from "@/lib/i18n-hi";

export type Lang = "en" | "hi";
export const LANGS: { code: Lang; label: string }[] = [{ code: "en", label: "English" }, { code: "hi", label: "हिन्दी" }];
const dictionaries: Record<Lang, Record<string, string>> = { en: {}, hi };
const KEY = "cl_lang";

type Ctx = { lang: Lang; setLang: (l: Lang) => void; t: (en: string) => string };
const I18n = createContext<Ctx>({ lang: "en", setLang: () => {}, t: (s) => s });

/** Translation is keyed by the English text itself, so a missing translation simply shows English. */
export function I18nProvider({ children }: { children: React.ReactNode }) {
  const [lang, setLangState] = useState<Lang>("en");
  useEffect(() => {
    try {
      const saved = localStorage.getItem(KEY) as Lang | null;
      if (saved && saved in dictionaries) setLangState(saved);
      else if (navigator.language?.toLowerCase().startsWith("hi")) setLangState("hi");
    } catch {}
  }, []);
  useEffect(() => { document.documentElement.lang = lang; }, [lang]);
  const setLang = useCallback((l: Lang) => { setLangState(l); try { localStorage.setItem(KEY, l); } catch {} }, []);
  const value = useMemo<Ctx>(() => ({ lang, setLang, t: (s) => dictionaries[lang][s] ?? s }), [lang, setLang]);
  return <I18n.Provider value={value}>{children}</I18n.Provider>;
}

export const useT = () => useContext(I18n);

export function LanguageSwitcher({ className = "" }: { className?: string }) {
  const { lang, setLang } = useT();
  return (
    <label className={`inline-flex items-center gap-1.5 text-xs text-soft ${className}`}>
      <span className="sr-only">Language</span>
      <select value={lang} onChange={(e) => setLang(e.target.value as Lang)} aria-label="Language" className="rounded-md border border-line bg-surface px-2 py-1 text-xs font-medium">
        {LANGS.map((l) => <option key={l.code} value={l.code}>{l.label}</option>)}
      </select>
    </label>
  );
}

/** Translates a literal English string inside server-written markup. */
export function T({ children }: { children: string }) { const { t } = useT(); return <>{t(children)}</>; }
