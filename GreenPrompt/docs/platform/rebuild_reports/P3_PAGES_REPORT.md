# P3 report: pages

Branch `platform/rebuild`. Phase 3 of `PRD/PLATFORM_MASTER_PLAN.md`: rebuild every page on the P1 research core and the P2 design system.

## What was built

| Route | Purpose | Main pieces |
|---|---|---|
| `/` | Landing | Hero with a live client-side estimator (no server), four headline tiles computed from the registry, three findings with links to the evidence, four-step "how it works", featured Pareto figure, papers strip |
| `/optimizer` | The tool | Prompt box with debounced analysis (450 ms), task detection, energy estimate with range, Wh, gCO₂e and energy per correct answer, levers ranked by measured effect (output control, trim, LLMLingua-2 with break-even, neural rewrite marked "never pays"), the prompt's energy on all 14 models, safe-trim diff, URL state (`p`, `m`, `t`, `o`), copy link, JSON export |
| `/models` | Model choice | Task and accuracy-bar controls, Pareto chart with the recommended model and comparisons, sortable 14-model table, findings 1–3 (rank slope, c_d vs parameters, verbosity), selection policies with the −5 pp guard band, cascade calculator for q* |
| `/mathematics` | Method | Sticky contents, eight sections from energy of one request to limits; KaTeX equations; energy calculator; validation chart; predictor charts; regime map from E4; compression break-even calculator with measured points; worked example; legacy GCS/GMES/DGMES kept in a collapsed section |
| `/datasets` | Data | Four tiles, catalogue of 12 datasets filterable by paper, with collection notes, use, limits, licence, download and SHA-256 |
| `/research` | Papers | Paper 1 and Paper 2 summaries, E4 interventions table, preregistered hypotheses with verdicts, figure galleries with a lightbox, how to cite, reproducibility |
| `/analyze` | Old link | Redirects to `/optimizer` |
| `/design` | Internal | Design-system showcase (noindex) |

Every number on a page is read from `frontend/data/research/registry.json` (built by `backend/research/build_registry.py`) or computed from it; none is typed into the page. Every chart has a source line linking to its dataset and a table view.

## Accuracy fixes made while building

- Calibrated-range warning no longer fires on every short prompt (lower input bound removed; the energy model is linear there).
- Neural rewriter shows "never pays" instead of a positive saving produced by its negative intercept.
- Output share is computed from the positive parts and formatted so it never rounds to a misleading 100% (`share()` in `lib/format.ts`).
- H6 text states the real guard (lower CI bound above −5 pp; observed −5.25, so not supported).
- The Green Carbon Score panel quotes the measured 6–52× energy spread at equal score instead of an unverified figure.
- Research page says the studies are "packaged with" their data, not "released", because neither paper is published yet.

## Checks

- `tsc --noEmit`: clean.
- `next build`: passes; 11 static routes; largest first-load JS 330 kB (`/models`, Recharts).
- Backend `pytest`: 333 passed (research suite 70).
- Each page was rendered in headless Chrome and reviewed in light mode, and the home page in dark mode. Label collisions, axis ticks, table header widths and equation overflow were fixed from those reviews.
- `.gitignore`: the P0 rule `models/` also hid `frontend/app/models` and `frontend/components/models`. It now ignores only `/models/` (weights) and `experiments/**/models/`.

Screens: `screens/p3_home.jpg`, `p3_home_dark.jpg`, `p3_opt.jpg` (optimizer), `p3_models.jpg`, `p3_math.jpg`, `p3_datasets.jpg`, `p3_research.jpg`.

## Left for P4

- Contrast pass on `ink-3` and warning text in light mode; keyboard and screen-reader pass.
- New Jest tests for `lib/energy`, `lib/format`, `lib/select`, `lib/diff` and key components (the old tests were deleted with the old pages).
- Mobile layout review.
- READMEs (root, frontend, backend).
