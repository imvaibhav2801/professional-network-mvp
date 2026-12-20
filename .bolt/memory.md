# Project memory

## Product intent & audience

- Community/connection platform with AI-powered search ("Describe → Discover → Connect"), nearby-people discovery, and organisation/individual profiles ("Work", "Organisations", "You").
- Homepage targets new visitors (marketing landing flow); app includes user-facing sections for discovering people, work, and organisations.

## Brand personality & voice

- Professional but energetic; brand identity is electric yellow + black, intentionally restrained so yellow reads as emphasis rather than decoration.
- Voice in UI copy is clear and action-oriented ("Describe → Discover → Connect").

## Visual design & UX direction

- Single clean design system in one stylesheet (replaced five stacked `!important` "patch" layers).
- Light theme: crisp white/off-white surfaces, near-black ink, electric yellow as purposeful accent (highlights, badges, focus rings, selection color). Dark mode: true black with electric yellow accents.
- Primary buttons are black (yellow for emphasis); avoid wall-to-wall yellow gradients — the old yellow gradient hero background was replaced with calm off-white for contrast.
- Logo mark and hero illustration ("people connecting" graphic) use black/white/yellow; do not reintroduce blue/purple.
- Shared design tokens for headings, links, accents — prefer tokens over color literals site-wide.
- Homepage structure: hero with AI search bar → "Describe → Discover → Connect" section with black highlights band → Nearby → ecosystem overview → multi-column footer (Discover, Work, Organisations, You).
- User wants bolder yellow possible easily; theme file allows per-element yellow section backgrounds.

## Decisions, constraints & rationale

- Yellow/black theme must be preserved; site structure is open to change for professionalism.
- Keep the stylesheet as one coherent system; avoid adding override layers or `!important` patches.
- Fixed pre-existing build corruption: duplicated `export default` lines and doubled function declarations in Community Guidelines and Help Centre pages — watch for similar typo corruption in other pages.
- Frontend dependencies may need installing before builds.

## Open questions & assumptions

- Whether the user wants more yellow (e.g., yellow section backgrounds on more marketing pages) — currently a one-line change per element.
- No `.bolt/prompt` global instructions exist yet.