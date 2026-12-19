# P4 report: polish

Branch `platform/rebuild`. Phase 4 of `PRD/PLATFORM_MASTER_PLAN.md`: accessibility, mobile, tests, metadata, dependencies, documentation.

## Accessibility

- **Contrast.** Computed WCAG ratios for every text token on every background (page, panel, grey panel, accent tint) in both themes. Four tokens were below 4.5:1 and were changed:

  | Token | Before | After | Worst ratio after |
  |---|---|---|---|
  | light `ink-3` (secondary text) | 112 118 130 | 96 102 113 | 4.95 (accent tint) |
  | light `warn` | 166 104 0 | 146 90 0 | 4.89 |
  | dark `ink-3` | 140 146 156 | 156 162 172 | 5.25 |
  | dark `bad` | 235 98 99 | 244 122 122 | 5.08 |

  Every text/background pair now meets AA in both themes.
- **Segmented controls** behave as radio groups: one Tab stop, arrow keys move the selection, `aria-checked` reflects it.
- **Figure lightbox** moves focus to Close on open, keeps it there, locks page scroll, and returns focus to the figure on close.
- **Mobile menu** closes on Escape (it already closed on navigation).
- Existing: skip link, `aria-current` on navigation, `aria-sort` on sortable tables, table view for every chart, MoE models drawn as triangles so identity does not rely on colour.

## Mobile

Headless Chrome cannot render narrower than 500 px, so phone widths were checked with DevTools device emulation (390 px, mobile viewport) and a script that lists every element extending past the viewport.

- Two real overflow bugs: the cascade calculator widened `/models` to 706 px and the break-even equations widened `/mathematics` to 469 px. Cause: grid items default to `min-width: auto`, so a wide table or equation stretched its column. Fixed globally with `.grid > * { min-width: 0 }`; wide content now scrolls inside its own box. All six pages measure exactly 390 px.
- Segmented controls scroll sideways instead of wrapping; badges no longer break mid-label; display equations use a smaller size under 640 px; the empty Optimizer textarea is shorter on phones.

## Tests

- **Frontend (Jest): 93 tests**, up from 0 after the old tests were removed with the old pages.
  - `energy.test.ts`: request energy, range, output-control saving and compression break-even, each compared against `__tests__/fixtures/backend_parity.json` (56 model × length cases generated from the Python code); rebound, q*, units, rough token count.
  - `select.test.ts`: the smallest-adequate pick, threshold and Pareto front for pooled and all four tasks match the backend; the paper's picks (qwen3:30b-a3b pooled, gemma4:26b on MBPP) and headline numbers (22–41×, 7.4×, τ 0.21, 14 models, 800 items).
  - `format.test.ts`: units, significant figures, `share()` never showing a misleading 0% or 100%, true minus signs, word diff.
  - `components.test.tsx`: hero estimator, segmented keyboard behaviour, table sorting with `aria-sort`, lightbox focus handling.
- **Backend: 334 tests.** New: `test_frontend_parity_fixture_is_current` fails if the fixture is stale. Regenerate with `python -m research.export_parity_fixture`.
- **Lint.** The project had no ESLint config, so `next build` was skipping lint. Added `eslint@8.57.1`, `eslint-config-next@14.2.35` and `.eslintrc.json` (`next/core-web-vitals`); one error fixed; clean.

## Site and metadata

- Custom 404 page that points to the Optimizer (old `/analyze` links already redirect).
- Generated social preview image (`/opengraph-image`, 1200×630, headline numbers from the registry), Twitter card, `metadataBase`.
- `robots.txt` (disallows `/design`) and `sitemap.xml`. Public origin comes from `NEXT_PUBLIC_SITE_URL`.
- Every remaining case of a share rounding to "0% less" or "100%" now uses `share()`.

## Dependencies

- Removed `axios` (unused since the new `fetch` client).
- `npm audit fix` (non-breaking) cleared `follow-redirects`, `nanoid`, `source-map-js` and the top-level `postcss`.
- **Remaining: Next.js 14.2.35** (and the PostCSS bundled inside it). Next 14 is end of life, and the fixes are only in Next 15/16, which require React 19. This site uses none of the affected features (no `next/image`, middleware, rewrites or Server Actions; every route is prerendered static). The risk is therefore low for local use, but the upgrade should happen before any public deployment. Left as a separate task because it is a framework migration, not polish.

## Documentation

- New root `README.md`: what the platform is, the pages, how to run, data flow, tests, limits.
- New `frontend/README.md`: layout and conventions (no typed-in numbers, tokens, ChartFrame, grid shrink rule).
- `backend/README.md`: `/v2` documented first; the v1 pipeline marked as legacy, with what Paper 1 found about it; default `LLM_PROVIDER` corrected to `rule_based`.
- `frontend/.env.local.example`.

## Checks

- `tsc --noEmit` clean; `next lint` clean; `next build` passes (14 static routes; largest first-load JS 330 kB on `/models`).
- Jest 93/93; pytest 334/334.
- Screens: `screens/p4_mobile.jpg` (six pages at 390 px), `p4_optimizer_dark.jpg`, `p4_404.jpg`.
