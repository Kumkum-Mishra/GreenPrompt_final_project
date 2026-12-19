# GreenPrompt AI platform: master plan for the rebuild

Date: 19 Dec 2026. Status: plan only, nothing changed yet.
Scope: `frontend/` (Next.js), `backend/` (FastAPI), the datasets in the repo root, and the results of Paper 1 and Paper 2.

---

## 1. What the platform is today

| Part | What is there |
|---|---|
| Frontend | Next.js 14 + TypeScript + Tailwind + Framer Motion + Recharts. 4 pages: Home, Analyze (optimise + recommend), Mathematics, Datasets. 49 components, about 5,300 lines. |
| Backend | FastAPI, about 7,700 lines in 5 modules: analyzer (task and prompt-type rules), carbon (Green Carbon Score), optimizer (fine-tuned FLAN-T5 + a 907-line rule engine), recommendation (GMES/DGMES), and one `/process` pipeline that chains them. |
| Data | `model_data.csv` (770-row Yupp catalogue), `prompts_dataset.csv` (1,000 prompts), `prompt_optimization_dataset.csv` (10,000 pairs), `models/greenprompt_model` (2 GB FLAN-T5). |
| Docs | `PRD/` (9 PRDs), `Guide/` (14 audit, architecture and bug documents). |

**Pipeline today:** prompt → classify task and prompt style → Green Carbon Score (tokens × prompt weight × task weight × 0.00001) → FLAN-T5 rewrite → score again → GMES/DGMES ranking of the Yupp catalogue.

## 2. Health check (run on 19 Dec 2026)

| Check | Result |
|---|---|
| Backend tests | 262 of 263 pass; 1 fails (`test_optimizer_retries_on_optimization_error`) |
| Frontend tests | 16 of 16 pass |
| Frontend type check | 36 errors, all in test files (jest-dom types not loaded); app code is clean |
| Production build | Builds; all 5 routes static |
| First request | 15 s (loads the 2 GB FLAN-T5 model on first call); later requests 0.4–3.7 s |
| Node on this Mac | Works only from `/usr/local/bin` or nvm; `npx` is not on the default PATH, so `start-dev.sh` can fail from some terminals |

### Live pipeline output (real runs, not invented)

| Prompt | What the platform did | Problem |
|---|---|---|
| "Solve for x: 3x + 7 = 22. Show your steps." | Optimised to "Solve for x: **3-x** + 7 = 22" | **Changed the equation**: the answer is now wrong |
| "What is 17 times 23?" | Optimised to "**How** is 17 times 23?"; task = Question Answering | Meaning changed; arithmetic not detected as maths |
| "Describe what is happening in this photo…" | "**Define** what is happening…"; task = General | Meaning changed; vision task missed |
| "Generate an image of a sunset…" | "Generate **a image**…" | Grammar error, 0 tokens saved |
| "Write a Python function…palindrome" | "Create a Python function…" | 0 tokens saved, still shown as an optimisation |
| Any text, coding or maths prompt | Recommended model: **Llama 3.1 8B Turbo**, every time | The recommendation does not depend on the prompt in practice |
| "Summarize this article…" | 34 → 33 tokens ("on Tuesday" → "Tuesday") | Saving is trivial; GCS shown as 0.000374 (a number with no unit) |

## 3. What is not good

### 3.1 Critical: the science inside the platform is now contradicted by your own papers

1. **Green Carbon Score is not energy.** It counts input tokens only. Paper 1 and Paper 2 measured that an output token costs 22–41 times an input token, and that the answer length drives energy. A user who follows GCS optimises the wrong thing.
2. **The FLAN-T5 rewriter "never pays".** Paper 1 (E4) found its saving is never positive at any prompt length (break-even L* = ∞), and the old prototype lost 8–151% energy and up to 74 pp accuracy. The live runs above show why: it swaps words and corrupts numbers.
3. **GMES/DGMES on the Yupp catalogue is the method Paper 2 showed fails.** Catalogue score vs measured energy: τ = 0.21; DGMES saved energy only by losing 17 pp accuracy; the catalogue source is gone, 348 of its 770 rows are duplicates, and one price outlier flattens the cost criterion. This is why it always picks the fastest model.
4. **Claims on Home are not backed.** "33.3% token reduction", "28.4% carbon reduction", "Avg. GMES 87.4" and "10,000+ prompts benchmarked" are hard-coded numbers; the 10,000 are synthetic training pairs (Guide bug M1, M3).

### 3.2 Critical: the project is at risk of being lost

- **`frontend/` and `backend/` are not in git.** Only 62 files are tracked (papers and experiments). One disk problem loses the whole platform.
- **There is no `.gitignore`.** A `git add .` would commit `.env` (API keys), `.venv/`, `node_modules/` and the 2 GB model.

### 3.3 Functional problems

- Task classifier misses simple cases (arithmetic, "photo", "picture of"); everything unknown becomes "General".
- The optimizer shows a "result" even when nothing was saved or when meaning changed; there is no meaning check for numbers, code, quotes or names.
- Maths falls back to the coding catalogue; Image falls back to text.
- `/health` says the optimizer is fine without loading it (Guide bug M5); `MAX_PROMPT_LENGTH` and `LLM_PROVIDER` are defined twice (L1, L2).
- The loading animation is fake (a timer that advances every 0.8 s, not real progress).
- Model recommendation lists cloud APIs (Grok, Kimi…) whose speed and price come from a dead snapshot; there is no date or source shown.

### 3.4 Appearance and professionalism

- The look is a generic "AI SaaS template": dark hero with a green glow and grid, emerald buttons, glass cards, many fade-in animations. It does not look like a research instrument and does not match the papers' figures.
- Every page uses the same card pattern; there is no visual hierarchy between a headline number and a detail.
- Numbers like `8e-05` and `0.000374` are shown without units; scores out of 100 have no meaning to a user.
- The Mathematics page is static text formulas (no rendered equations, nothing interactive).
- The Datasets page shows only the two legacy datasets; none of the research data (Paper 1 E1–E4, Paper 2's 14 models, 800 items, catalogue snapshot) appears.
- No dark mode, no "copy result" or "export", no sharable link, no about/citation section.

## 4. The new idea in one sentence

Turn the platform from "a prompt rewriter with a made-up carbon score" into **the working tool of your two papers**: it estimates the real energy of a request from measured coefficients, tells the user which lever actually saves energy (mostly output control, sometimes compression, never blind rewriting), and recommends a model by measured energy per correct answer, with every number traceable to a dataset on the Datasets page.

Nothing in the new platform is invented: every coefficient, accuracy and output length comes from `experiments/paper1_round3/` and `experiments/paper2_restructure/outputs/p2/`.

## 5. Page by page: today and after

### 5.1 Home

**Today:** marketing hero ("Write prompts that think fast, cost less…"), 8 sections, hard-coded metrics.

**After:** short, factual, research-grade.

```
┌──────────────────────────────────────────────────────────────────────┐
│ GreenPrompt   Optimizer  Models  Mathematics  Datasets  Research  [◐] │
├──────────────────────────────────────────────────────────────────────┤
│  Measure the energy of a prompt                                       │
│  before you send it.                         ┌──────────────────────┐ │
│                                              │ Try it               │ │
│  Estimates from 14 models measured on an     │ [ paste a prompt…  ] │ │
│  A100 with a validated energy counter.       │ Model [qwen3:30b ▾]  │ │
│  [Open the optimizer]  [Read the method]     │ ≈ 146 J · 0.04 Wh    │ │
│                                              └──────────────────────┘ │
├──────────────────────────────────────────────────────────────────────┤
│  22–41×        7.4×             0.21            56%                  │
│  output vs     energy spread    catalogue vs    headroom a perfect   │
│  input token   across models    real energy τ   router would have    │
│  (each figure links to its source table)                             │
├──────────────────────────────────────────────────────────────────────┤
│  Three things we learned  │ How it works (4 steps)  │ Papers & cite   │
└──────────────────────────────────────────────────────────────────────┘
```

- Headline figures come from the papers and link to the dataset row they come from.
- A live mini-estimator in the hero (calls the new `/v2/estimate`).
- One calm accent colour, no glow, no grid, fewer animations.

### 5.2 Optimizer (today "Analyze")

**Today:** one text box → GCS, FLAN-T5 rewrite, Yupp recommendation.

**After:** a two-column workbench.

```
┌──────────────── Prompt ───────────────┐┌────────── Energy estimate ───────────┐
│ [ prompt editor, token count live ]   ││ Model: qwen3:30b-a3b ▾  Task: Maths ▾│
│ Task detected: Maths (change)          ││  Input   112 tok   ▏ 3.8 J           │
│ Expected answer: ~226 tokens (measured)││  Output  226 tok   ███████ 190 J     │
│                                        ││  Total ≈ 194 J  (CI 182–207)         │
│ [Estimate]  [Optimise]                 ││  Per correct answer ≈ 203 J          │
└────────────────────────────────────────┘└──────────────────────────────────────┘
┌──────────── What will save energy for this prompt ────────────────────────────┐
│ 1. Limit the answer length   saves ≈ 25–40%   accuracy risk: low–medium  [Apply]│
│ 2. Compress the prompt       pays only above ≈ 3,250 tokens (yours: 112) → skip│
│ 3. Switch model              llama3.2:3b ≈ −45% energy, −16 pp accuracy        │
│ Each line cites Paper 1 / Paper 2 and shows the break-even rule used.          │
└────────────────────────────────────────────────────────────────────────────────┘
┌──────────── Safe rewrite (optional) ─────────────────────────────┐
│ Diff view: removed filler only. Numbers, code, quotes unchanged ✓│
│ If nothing safe can be removed: "No safe saving found" (honest)  │
└──────────────────────────────────────────────────────────────────┘
```

- The energy model `E = e0 + c_p·T_in + c_d·T_out + c_x·T_in·T_out` with each model's measured coefficients and CIs (Paper 2 Table 4).
- Expected answer length per model × task from the measured benchmark (Paper 2, 56 cells).
- The levers are ranked by the papers' rules: output control first, compression only past its break-even L*, model switch with its accuracy cost.
- The rewrite becomes "safe compression": rule-based filler removal plus a **meaning guard** that rejects any change to numbers, code, quoted text, named entities or the question word. FLAN-T5 stays available as an "experimental" option, off by default and labelled with the Paper 1 result.
- Output: copy, export as JSON/CSV, and a shareable link (state stored in the URL).

### 5.3 Models (model recommendation, a new page; also a tab inside the Optimizer)

```
┌ Task: [Maths ▾]  Accuracy at least: [85% ━━━●━━]  Hardware: A100 (measured) ┐
├──────────────────────────────────────────────────────────────────────────────┤
│  Accuracy                                            Recommended             │
│   0.90 ┤            ▲ gemma4:26b                     gemma4:26b              │
│   0.85 ┤      ▲ qwen3:30b-a3b      ● qwen3:32b       0.955 accuracy (GSM8K)  │
│   0.80 ┤                                             250 J per correct       │
│   0.75 ┤ ● llama3.2:3b                               Why: cheapest model     │
│        └──────────────────────────── J per correct   above your accuracy bar │
│        (Pareto front drawn; triangles = MoE)                                  │
├──────────────────────────────────────────────────────────────────────────────┤
│ Table: 14 models · accuracy · J/request · J/correct · tokens · c_d · price   │
│ Toggle: "show what a catalogue score would have picked" (τ = 0.21)          │
│ Cascade check: pick two cheap models → q* computed → "a cascade pays / not" │
└──────────────────────────────────────────────────────────────────────────────┘
```

- Recommendation rule = Paper 2's task-aware smallest-adequate policy: cheapest model per correct answer whose accuracy meets the user's bar, plus the Pareto chart.
- Task mapping to measured data: maths → GSM8K, knowledge/multiple choice → MMLU, reading/extraction → SQuAD, code → MBPP. Other tasks (writing, translation, vision) show "not measured" with the pooled ranking and a clear warning, never invented numbers.
- The cascade break-even calculator (q* rule) from Paper 2.

### 5.4 Mathematics

**Today:** six text formulas (GCS, token reduction, carbon reduction, candidate score, GMES, DGMES) and one illustrative example.

**After:** rendered equations (KaTeX), each with a live calculator, a worked example from real data, and its source.

| Section | Formula | Interactive part |
|---|---|---|
| Energy of one request | E = e0 + c_p·T_in + c_d·T_out + c_x·T_in·T_out | sliders for T_in, T_out; model picker |
| Energy per correct answer | E_correct = ΣE / Σcorrect | accuracy slider |
| Break-even of compression | L* and the rebound term R = c_d·ΔT_out / (c_p·ΔT_in) | compression ratio slider; shows "pays above L*" |
| Output control | saving = c_d·ΔT_out | answer-length cap slider |
| Cascade break-even | q* = 1 − (E_s1 + E_s2)/E_L | pick models; shows q* vs measured q |
| Why catalogue scores fail | SAW/GMES and the τ = 0.21 result | toggle catalogue vs measured inputs |
| Legacy (collapsed) | GCS, GMES, DGMES | marked "superseded", with the reason |

### 5.5 Datasets

**Today:** two legacy datasets (1,000 prompts, 770-row catalogue) as pie and bar charts.

**After:** a data catalogue with a card per dataset, a data sheet, a preview table and downloads.

| Group | Datasets |
|---|---|
| Paper 2 (current) | 14-model energy coefficients; 800 benchmark items (GSM8K, MMLU, SQuAD, MBPP); 12,320 graded blocks; per-model × task results; OpenRouter snapshot (18 Dec 2026, 472 models) |
| Paper 1 (current) | E1 compressor calibration; E2/E3 measurements; E4 factorial (prompt and output interventions); meter validation (Step 0) |
| Legacy (marked) | 770-row Yupp catalogue (source gone, duplicates noted); 1,000-prompt dataset; 10,000 synthetic optimisation pairs (with the circularity warning) |

Each card: what it is, how it was collected, size, date, hash, licence, which page uses it, and known limits. Charts use the same colours and style as the paper figures.

### 5.6 Research (new, small)

Paper titles, abstracts, status (under review), how to cite, the reproducibility bundles, and the team.

## 6. Design system

| Element | Today | After |
|---|---|---|
| Direction | AI-startup template | "Lab instrument": calm, precise, data first |
| Colours | Emerald + slate, dark hero with glow | Warm off-white paper background, near-black ink, one deep-green accent for actions; chart colours = the papers' validated blue (#257de0 dense) and orange (#f47230 MoE) with marker shapes, so the site and the papers match |
| Type | Inter everywhere | A serif for page titles (e.g. Source Serif), Inter for UI, a monospace (e.g. JetBrains Mono) for prompts, tokens and numbers; tabular figures in tables |
| Numbers | `0.000374`, `8e-05`, scores /100 | Always with units (J, Wh, tokens, %); CIs shown as "182–207"; rounded to what the measurement supports |
| Components | Cards everywhere | Stat tiles for headlines, tables for detail, one chart per question, diff view for rewrites |
| Motion | Fade-ins on every section | Only where it explains something (e.g. bars updating); respects reduced motion |
| Dark mode | None | Proper dark theme (chosen colours, not inverted), toggle in the navbar |
| Accessibility | Good base (skip link, focus rings) | Keep; add chart text alternatives, keyboard sliders, AA contrast checked |

## 7. Backend changes

| Area | Change |
|---|---|
| New `energy` module | Loads measured coefficients (Paper 2 for 14 models; Paper 1 for llama3.2 and mistral 7B) with CIs; computes E per request, E_correct, break-even L*, rebound R, output-control saving, cascade q*. Pure functions, fully unit-tested against the paper numbers. |
| New `models` registry | One JSON/CSV built from `outputs/p2/` (accuracy, tokens, energy per model × task) with source and date fields; loaded once at start. |
| New recommender | Task-aware smallest-adequate rule + Pareto front + cascade check. GMES/DGMES kept only under `/legacy`. |
| Optimizer | Default = safe rule-based compression + output-control suggestion. New meaning guard (numbers, code blocks, quotes, entities, question word must survive). FLAN-T5 lazy, optional, off by default. |
| Analyzer | Better task rules (arithmetic, equations, image/photo words); returns a confidence; user can override the task in the UI. |
| API | `/v2/estimate`, `/v2/optimize`, `/v2/recommend`, `/v2/datasets`, `/v2/datasets/{id}/download`; `/process` kept for compatibility, marked deprecated. |
| Health | Real checks (registry loaded, optimizer usable). |
| Config | One settings object (pydantic-settings); remove duplicate env reads. |

## 8. Engineering and delivery

- **First step: git safety.** Add `.gitignore` (`.env`, `.venv/`, `node_modules/`, `.next/`, `models/`, `__pycache__/`, logs), then commit `frontend/` and `backend/` on a branch. Your approval is needed before any commit.
- Fix the failing backend test and the jest-dom type setup.
- One command to start (`start-dev.sh` finds Node from nvm, starts both servers, checks the ports).
- Tests: energy formulas checked against the papers' tables; meaning-guard tests with the broken examples from §2; Playwright smoke tests for each page.
- Performance: no 2 GB model load by default (first request goes from 15 s to under 1 s); data files served as static JSON.
- Optional deployment: frontend on Vercel, backend on a small container (Render/Fly/Railway). The FLAN-T5 option would stay local only.

## 9. Phases

Following the rule used for the papers: one phase at a time, and a short report in `PRD/reports/` after each.

| Phase | Work | Done when | Effort |
|---|---|---|---|
| **P0 Safety** | `.gitignore`, commit current code on a branch (with your OK), baseline screenshots, fix the failing test and test types | Code is in git; tests green | 0.5 day |
| **P1 Science core** | `energy` module, model registry from paper outputs, new recommender, safe optimizer + meaning guard, better task rules, `/v2` API | Unit tests reproduce paper numbers (e.g. llama3.2:3b c_d = 0.78 J, gemma4:26b GSM8K 250 J per correct, 7.4× spread in J per correct); all §2 broken examples fixed | 2–3 days |
| **P2 Design system** | Colours, fonts, dark mode, number formatting, stat tile, table, chart wrappers, new navbar/footer | Style page shows every component in light and dark | 1–2 days |
| **P3 Pages** | Optimizer workbench, Models page, Mathematics with calculators, Datasets catalogue, new Home, Research page | Each page matches its wireframe; every number links to a source | 3–4 days |
| **P4 Polish** | Accessibility pass, Playwright tests, performance, docs, optional deployment | Lighthouse ≥ 90 on all pages; README rewritten | 1–2 days |

Total: about 8–12 working days.

## 10. Decisions I need from you

1. **Science direction:** move the platform to the measured energy model from the papers (recommended), or keep GCS/GMES as the main method?
2. **FLAN-T5 rewriter:** keep as an "experimental" option (recommended), or remove it (saves 2 GB and the torch dependency)?
3. **Models page:** separate page plus a tab in the Optimizer (recommended), or only inside the Optimizer as now?
4. **Name:** keep "GreenPrompt AI", or rename?
5. **Git:** may I add a `.gitignore` and commit `frontend/` and `backend/` on a new branch before starting?
6. **Deployment:** local only (for viva/demo), or also online?

## 11. Risks

- The energy coefficients are for one GPU (A100, Ollama, 4-bit). The UI must say this and show "your hardware may differ" on every estimate.
- Tasks outside GSM8K/MMLU/SQuAD/MBPP have no measured accuracy; the UI must say "not measured" instead of guessing.
- Paper 1 and Paper 2 are under review; the platform should cite them as "under review" and not show unpublished numbers that may still change, or should use the frozen preregistered outputs only (as planned here).
