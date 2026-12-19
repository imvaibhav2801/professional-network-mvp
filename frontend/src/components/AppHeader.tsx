"use client";
import { useCallback, useEffect, useState } from "react";
import Logo from "@/components/Logo";
import { Icon } from "@/components/Icon";
import { api, getToken } from "@/lib/api";

type Unread = { messages: number; notifications: number; requests: number };

const links: { href: string; label: string; icon: string; badge?: keyof Unread }[] = [
  { href: "/", label: "Home", icon: "home" },
  { href: "/network", label: "Network", icon: "users", badge: "requests" },
  { href: "/opportunities", label: "Jobs", icon: "briefcase" },
  { href: "/messages", label: "Messages", icon: "mail", badge: "messages" },
  { href: "/notifications", label: "Alerts", icon: "bell", badge: "notifications" },
  { href: "/settings", label: "Settings", icon: "settings" },
];

/** Shared top bar: search, main navigation and unread counts. */
export default function AppHeader({ active }: { active?: string }) {
  const [unread, setUnread] = useState<Unread | null>(null);
  const [q, setQ] = useState("");
  const [signedIn, setSignedIn] = useState(false);

  const refreshUnread = useCallback(() => {
    if (!getToken()) {
      setSignedIn(false);
      setUnread(null);
      return;
    }
    setSignedIn(true);
    api<Unread>("/inbox/unread").then(setUnread).catch(() => {});
  }, []);

  useEffect(() => {
    refreshUnread();
    const timer = window.setInterval(() => {
      if (document.visibilityState === "visible") refreshUnread();
    }, 30000);
    const onFocus = () => refreshUnread();
    window.addEventListener("focus", onFocus);
    window.addEventListener("crosslore:refresh-inbox", onFocus);
    return () => {
      window.clearInterval(timer);
      window.removeEventListener("focus", onFocus);
      window.removeEventListener("crosslore:refresh-inbox", onFocus);
    };
  }, [refreshUnread]);

  function submit(e: React.FormEvent) {
    e.preventDefault();
    if (q.trim()) window.location.href = `/search?q=${encodeURIComponent(q.trim())}`;
  }

  return (
    <header className="sticky top-0 z-30 border-b border-line bg-surface/90 backdrop-blur">
      <div className="mx-auto flex max-w-6xl items-center gap-3 px-4 py-3">
        <Logo />
        <form onSubmit={submit} role="search" className="relative hidden flex-1 sm:block sm:max-w-xs">
          <Icon name="search" size={15} className="absolute left-3 top-1/2 -translate-y-1/2 text-muted" />
          <input value={q} onChange={(e) => setQ(e.target.value)} aria-label="Search Crosslore" placeholder="Search people, posts, jobs" className="w-full rounded-xl bg-surface-2 py-2.5 pl-9 pr-3 text-sm outline-none placeholder:text-muted focus:ring-2 focus:ring-line" />
        </form>
        <nav className="ml-auto flex items-center gap-1" aria-label="Main">
          {links.map((l) => {
            const n = l.badge && unread ? unread[l.badge] : 0;
            return (
              <a key={l.href} href={l.href} aria-current={active === l.href ? "page" : undefined} className={`relative flex flex-col items-center rounded-lg px-2.5 py-1.5 text-[11px] font-medium ${active === l.href ? "bg-surface-2 text-ink" : "text-soft hover:bg-surface-2"}`}>
                <Icon name={l.icon} size={18} />
                <span className="hidden md:block">{l.label}</span>
                {n > 0 && <span className="absolute right-0.5 top-0 min-w-4 rounded-full bg-accent px-1 text-center text-[10px] font-bold leading-4 text-ink">{n > 9 ? "9+" : n}</span>}
              </a>
            );
          })}
          {!signedIn && <a href="/login" className="ml-1 rounded-lg bg-accent-grad px-4 py-2 text-xs font-semibold text-white">Sign in</a>}
        </nav>
      </div>
    </header>
  );
}
