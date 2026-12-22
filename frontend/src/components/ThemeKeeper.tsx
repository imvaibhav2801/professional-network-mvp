"use client";
import { useEffect } from "react";

/** Re-applies the saved light/dark choice if the page was rebuilt by React and lost the attribute. */
export default function ThemeKeeper() {
  useEffect(() => {
    const apply = () => {
      if (document.documentElement.dataset.theme) return;
      let t = "light";
      try {
        const pref = JSON.parse(localStorage.getItem("crosslore_preferences") || "{}").appearance || "light";
        if (pref === "dark" || (pref === "system" && window.matchMedia("(prefers-color-scheme: dark)").matches)) t = "dark";
      } catch {}
      document.documentElement.dataset.theme = t;
    };
    apply();
    const obs = new MutationObserver(apply);
    obs.observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });
    return () => obs.disconnect();
  }, []);
  return null;
}
