# Project memory

## Product intent & audience

- Community/connection platform with AI-powered search ("Describe → Discover → Connect"), nearby-people discovery, and organisation/individual profiles ("Work", "Organisations", "You").
- Homepage targets new visitors (marketing landing flow); app includes user-facing sections for discovering people, work, and organisations.

## Brand personality & voice

- Voice in UI copy is clear and action-oriented ("Describe → Discover → Connect").
- Original color scheme is the user's explicit preference: yellow gradient hero background, logo's original colors, and a blue/teal/orange hero illustration. Do NOT reintroduce a yellow/black-only theme — a prior redesign to electric yellow + black was fully rejected and reverted at the user's request.

## Visual design & UX direction

- Original stylesheet (layered with `!important` patch layers) and original homepage layout/structure were restored and must be preserved as-is.
- Hero: original yellow gradient background; hero illustration uses blue/teal/orange; logo mark restored to original colors.
- Do not apply color changes, new design systems, or consolidated token files without explicit approval — layout-only refinements (spacing, alignment) were offered as a safe alternative but not yet requested.

## Decisions, constraints & rationale

- Color scheme is untouchable: user said "no change the color as it was before, you messed up" — any visual redesign of colors is a regression.
- Keep the existing layered stylesheet structure; do not consolidate or replace it.
- Fixed pre-existing build corruption: duplicated `export default` lines and doubled function declarations in Community Guidelines and Help Centre pages — these fixes were kept through the revert; watch for similar typo corruption in other pages.
- Frontend dependencies may need installing before builds.
- Version History (clock icon in header) is available to the user for restoring snapshots.

## Open questions & assumptions

- Whether the user later wants layout/professionalism improvements that don't touch colors — offered, unanswered.
- No `.bolt/prompt` global instructions exist yet.