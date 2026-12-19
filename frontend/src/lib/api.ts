export const API = (process.env.NEXT_PUBLIC_API_URL || "https://professional-network-mvp.onrender.com").replace(/\/$/, "");

export function getToken(): string {
  try {
    return typeof window !== "undefined" ? localStorage.getItem("crosslore_token") || "" : "";
  } catch {
    return "";
  }
}

export function authHeaders(): Record<string, string> {
  const t = getToken();
  return t ? { Authorization: `Bearer ${t}` } : {};
}

/** JSON request helper. Throws an Error whose message is safe to show to the person. */
export async function api<T = any>(path: string, options: { method?: string; body?: unknown; auth?: boolean } = {}): Promise<T> {
  const { method = "GET", body, auth = true } = options;
  let response: Response;
  try {
    response = await fetch(`${API}/api/v1${path}`, {
      method,
      headers: { ...(body !== undefined ? { "Content-Type": "application/json" } : {}), ...(auth ? authHeaders() : {}) },
      body: body !== undefined ? JSON.stringify(body) : undefined,
    });
  } catch {
    throw new Error("Can't reach Crosslore right now. Check your connection and try again.");
  }
  let data: any = null;
  try {
    data = await response.json();
  } catch {
    /* empty body */
  }
  if (!response.ok) {
    // A saved session that has expired: forget it and return to sign-in, then come back to this page.
    if (response.status === 401 && auth && getToken() && typeof window !== "undefined") {
      signOutLocally();
      window.location.href = signInUrl();
    }
    const detail = data?.detail;
    throw new Error(typeof detail === "string" ? detail : response.status === 401 ? "Sign in to continue." : "Something went wrong. Please try again.");
  }
  return data as T;
}

export function signOutLocally() {
  try {
    localStorage.removeItem("crosslore_token");
  } catch {
    /* storage unavailable */
  }
}

/** The sign-in page, remembering where the person was so they return there afterwards. */
export function signInUrl(): string {
  if (typeof window === "undefined") return "/login?mode=login";
  const here = window.location.pathname + window.location.search;
  return here === "/" || here.startsWith("/login") ? "/login?mode=login" : `/login?mode=login&next=${encodeURIComponent(here)}`;
}

/** Only same-site paths are followed after sign-in, never an outside address. */
export function safeNext(value: string | null): string {
  return value && value.startsWith("/") && !value.startsWith("//") && !value.startsWith("/login") ? value : "/";
}

/** For pages that only make sense signed in: sends visitors to sign-in and brings them back. */
export function requireSignIn(): boolean {
  if (getToken()) return true;
  if (typeof window !== "undefined") window.location.replace(signInUrl());
  return false;
}

export function initials(name: string): string {
  return (name || "").split(" ").map((x) => x[0]).slice(0, 2).join("").toUpperCase() || "CL";
}

export function matchLabel(percent: number): { label: string; hint: string } {
  if (percent >= 75) return { label: "Strong match", hint: "Several parts of this profile line up with your search." };
  if (percent >= 55) return { label: "Good match", hint: "Some parts of this profile line up with your search." };
  return { label: "Possible match", hint: "A looser fit. Read the profile to decide." };
}
