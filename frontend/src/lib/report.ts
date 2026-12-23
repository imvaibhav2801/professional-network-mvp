import { API } from "@/lib/api";

/** Sends a browser crash to the API so it reaches the same monitoring as server errors. Never throws. */
export function reportClientError(error: Error & { digest?: string }) {
  try {
    const body = JSON.stringify({
      message: String(error?.message || "Unknown error").slice(0, 500),
      stack: String(error?.stack || "").slice(0, 4000),
      url: typeof location !== "undefined" ? location.pathname + location.search.slice(0, 100) : "",
      digest: error?.digest || "",
    });
    fetch(`${API}/api/v1/client-errors`, { method: "POST", headers: { "Content-Type": "application/json" }, body, keepalive: true }).catch(() => {});
  } catch {}
}
