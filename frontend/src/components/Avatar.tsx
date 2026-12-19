"use client";
import { useEffect, useState } from "react";
import { API, authHeaders, getToken, initials } from "@/lib/api";

/** Profile photo with an initials fallback. Members-only photos need the signed-in token, so a failed plain load retries with auth. */
export default function Avatar({ id, name, size = 40, className = "" }: { id?: number | null; name: string; size?: number; className?: string }) {
  const [src, setSrc] = useState<string | null>(id ? `${API}/api/v1/profiles/${id}/avatar` : null);
  const [triedAuth, setTriedAuth] = useState(false);

  useEffect(() => {
    setSrc(id ? `${API}/api/v1/profiles/${id}/avatar` : null);
    setTriedAuth(false);
  }, [id]);

  async function retryWithAuth() {
    if (triedAuth || !id || !getToken()) return setSrc(null);
    setTriedAuth(true);
    try {
      const r = await fetch(`${API}/api/v1/profiles/${id}/avatar`, { headers: authHeaders() });
      if (!r.ok) return setSrc(null);
      setSrc(URL.createObjectURL(await r.blob()));
    } catch {
      setSrc(null);
    }
  }

  const style = { width: size, height: size, fontSize: Math.max(10, size * 0.34) };
  if (src) {
    // eslint-disable-next-line @next/next/no-img-element
    return <img src={src} alt={name} onError={retryWithAuth} style={style} className={`shrink-0 rounded-full bg-surface-2 object-cover ${className}`} />;
  }
  return (
    <div style={style} aria-label={name} className={`flex shrink-0 items-center justify-center rounded-full bg-surface-2 font-semibold text-accent-ink ${className}`}>
      {initials(name)}
    </div>
  );
}
