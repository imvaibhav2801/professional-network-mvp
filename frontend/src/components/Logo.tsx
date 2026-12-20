/** Crosslore wordmark shared across the site header and public pages. */
export default function Logo() {
  return (
    <a href="/" className="cl-logo" aria-label="Crosslore home">
      <svg width="30" height="26" viewBox="0 0 36 30" fill="none" aria-hidden="true">
        <circle cx="13" cy="15" r="10.5" stroke="#0a0a0a" strokeWidth="3" />
        <circle cx="23" cy="15" r="10.5" stroke="#e1ff00" strokeWidth="3" />
        <path d="M18 6.8a10.5 10.5 0 0 1 0 16.4 10.5 10.5 0 0 1 0-16.4Z" fill="#0a0a0a" />
      </svg>
      <span>crosslore</span>
    </a>
  );
}
