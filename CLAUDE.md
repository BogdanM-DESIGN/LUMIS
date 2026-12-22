# LUMIS project guidance

Claude remains the project's primary programmer and graphic designer. These additions support that role; they do not replace existing user instructions.

Read `.agents/product-marketing.md` for shared factual context and `docs/skills/README.md` for the installed skill inventory and limitations. Skills are project-local under `.claude/skills/`; Claude Code should discover them from this checkout after reopening/reloading the session. GitHub access alone does not install them into Claude.ai settings.

## Routing
- Existing website design: `lumis-brand` plus `impeccable`; new compositions may use `frontend-design` instead.
- Browser/configurator defects or release review: `lumis-quality-review` and `webapp-testing`.
- Market research: `product-marketing`, `customer-research`, `competitor-profiling`; adapt software-focused methods to physical lamps.
- Advertising: `ad-creative`, `social`, `copywriting`, `cro`; campaigns use `ads` when requested.
- Imagery/video: `image`, `canvas-design`, `video`; use `remotion-best-practices` after the optional local bootstrap for code-based animation.
- CAD/printing: `lumis-print-quality` (pendants: `LUMIS/lampa/lustra.py`, `GHID-LUSTRA.md`); costs and charts: `lumis-cost-analysis`.
- Improve skill instructions: `skill-creator`; demonstrate improvements before claiming an AI performance gain.

Use only the skills relevant to the current task. A skill's expert-role wording does not grant real tool access or prove a physical property. Check available tools and current official model/API documentation; upstream marketing references may become outdated. Return actual files when requested, and state when a tool or physical test is unavailable.

## Persistent project requirements
The approved identity is "the house at dusk" (branch `redesign/light`, 22 Dec 2026, `LUMIS/DESIGN.md`): full-window room photographs, each rendered lamp-off and lamp-on from the same camera, ink-blue page, saturated plaster walls, Fraunces for display, Instrument Sans for text, Bodoni only for the LUMIS wordmark, a pull cord that lights the hero lamp. Every image must pass as an interiors photograph and must not alter the lamp (shape, colour, finish, cable, bulb); renders come from `LUMIS/tools/blender/` with CC0 scans logged in `LUMIS/CREDITS.md`. The previous light shop design is on `main` until the owner merges, and on `claude/lumis-v4`. Never present renders as manufactured-product photos, invent prices/reviews/certifications, add a fake checkout, or persist/upload customer photos. Preserve reduced-motion preferences and smooth mouse-wheel scrolling. The automatic tour was removed at the owner's request on 2026-10-26; do not reintroduce it unless asked. Review CAD-dependent changes together and distinguish calculated, sliced and physically measured results. Paid services, ad spending, external publication and analytics require task-specific authorisation; installing skills does not enable them.

## Efficient context
Use `lumis-token-efficiency` when optimising usage. Search current source/diffs first, load only relevant skills and keep tool output bounded. Preserve required verification and report savings only if usage was actually measured.

## Source and checks
Current active site is `LUMIS/` on `redesign/light` (house at dusk, 22 Dec 2026); `claude/lumis-v4` and `main` hold the light shop design (`claude/lumis-v3` the first dark design, `claude/lumis-v2` older); archives and proposal folders are historical. Run relevant existing tests after code changes. For this skills-only installation use `python tools/verify_skills.py`; no site or CAD change is intended.
