/** Crosslore wordmark. The mark is two circles that overlap: different worlds, shared ground. */
export default function Logo() {
  return (
    <a href="/" className="cl-logo" aria-label="Crosslore home">
      <svg width="28" height="22" viewBox="0 0 28 22" fill="none" aria-hidden="true">
        <circle cx="10" cy="11" r="8.2" stroke="#7c6cff" strokeWidth="2" />
        <circle cx="18" cy="11" r="8.2" stroke="#3be0f0" strokeWidth="2" />
        <path d="M14 4.6a8.2 8.2 0 0 1 0 12.8 8.2 8.2 0 0 1 0-12.8z" fill="#ffc470" />
      </svg>
      <span>crosslore</span>
    </a>
  );
}
