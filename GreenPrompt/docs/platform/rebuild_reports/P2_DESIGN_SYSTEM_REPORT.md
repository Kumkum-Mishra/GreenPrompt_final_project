# P2 report: design system

Date: 19 Dec 2026. Branch: `platform/rebuild`.

## Direction

"Lab instrument": warm paper background, near-black ink, one deep-green accent for actions, serif headings, data first. The chart colours are the same blue (dense models) and orange (mixture-of-experts) as the paper figures, so the site and the papers read as one system.

## What was built

| Part | Files |
|---|---|
| Tokens | `app/globals.css`: light and dark themes as CSS variables (dark is a chosen palette, not an inversion); `tailwind.config.ts` maps them to `bg, surface, ink, ink-2, ink-3, line, accent, dense, moe, series-3, series-4, good, warn, bad`. |
| Type | Self-hosted fonts (no network needed at build or run time): Source Serif 4 for headings, Inter for UI, JetBrains Mono for prompts and numbers; tabular figures in tables. |
| Theme | Light/dark toggle in the navbar; the theme is set before first paint (no flash) and follows the OS until the user chooses. |
| Components (`components/ui`) | Button and ButtonLink, Badge (status and series tones), Panel, StatTile, PageHeader and Section, Callout, SourceNote, DataTable (sortable, accessible `aria-sort`), Segmented, Slider, Select, NumberField, Equation (KaTeX rendered on the server), CopyButton, Tooltip, ThemeToggle. |
| Charts (`components/charts`) | ChartFrame (title, legend with marker shapes, chart/table toggle, source line), shared tooltip card, ParetoChart (accuracy vs energy per correct answer, MoE as triangles, dashed efficient front, direct labels, recommended ring). |
| Layout | New Navbar (Optimizer, Models, Mathematics, Datasets, Research), Footer with paper titles and status, logo mark and favicon. Page-transition animations removed (they hid content until scroll). |
| Data layer | `lib/registry.ts` (typed registry, headline numbers computed from data), `lib/energy.ts` (TypeScript mirror of the backend formulas), `lib/format.ts` (units on every number), `lib/select.ts` (Pareto and smallest-adequate), `types/research.ts`, `types/api.ts`, `services/api.ts` (fetch client for `/v2`). |
| Showcase | `/design` (not in the navigation, `noindex`): every token and component. Screenshot: `screens/p2_design_light.png`. |

## Palette check (dataviz validator)

| Mode | Result |
|---|---|
| Light, on white cards | Lightness, chroma, colour-blind separation (worst ΔE 11.8) and normal-vision floor pass; orange, aqua and yellow are below 3:1 contrast, so every chart has direct labels or marker shapes and a table view. |
| Dark, on `#16191e` | All checks pass. |

## Removed

The old home, analyze, datasets and mathematics components, the fake-timer loading hook, hard-coded marketing data (`data/home.ts` and others), and the tests for removed components. Placeholder pages stand in until P3. `data/dataset-stats.json` is kept: the registry builder reads it for the legacy dataset cards.
