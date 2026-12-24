export const SITE = (process.env.NEXT_PUBLIC_SITE_URL || "https://crosslore.vercel.app").replace(/\/$/, "");
export const API_BASE = (process.env.NEXT_PUBLIC_API_URL || "https://professional-network-mvp.onrender.com").replace(/\/$/, "");

/** JSON-LD must not be able to close its own script tag. */
export const ldJson = (data: unknown) => JSON.stringify(data).replace(/</g, "\\u003c");
