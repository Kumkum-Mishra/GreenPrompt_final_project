# P0 report: git safety and baseline

Date: 19 Dec 2026. Branch: `platform/rebuild` (created from `cursor/paper1-revision-writing-guide`).

## Done

| Item | Result |
|---|---|
| `.gitignore` | Added at the repo root. Ignores `.env*` (except `.env.example`), `.venv/`, `node_modules/`, `.next/`, `models/` (2 GB weights), logs, `__pycache__/`, `.DS_Store`, editor folders. |
| Secret scan | Staged files scanned for OpenAI, Anthropic, Google and Groq key patterns: none found. `.env.example` has empty key values. `frontend/.env.local` (API URL only) is ignored. |
| Baseline commit | `ae285f5c`: 244 files (frontend, backend, training, Guide, PRD, Dataset, root datasets, start script). |
| Failing backend test | `test_optimizer_retries_on_optimization_error` expected the optimizer to return a rewrite longer than its input, which the optimizer rejects by design. Test now isolates the retry path (constraint rules off, shorter rewrite). Backend: **263 / 263 pass**. |
| Frontend type errors | 36 errors in test files (jest-dom matchers untyped). Added `frontend/jest-dom.d.ts`. `tsc --noEmit`: **0 errors**. |
| `start-dev.sh` | Now finds Node on PATH, `/usr/local/bin`, `/opt/homebrew/bin` or the newest nvm version, and stops with a clear message if port 8000 or 3000 is busy. |
| Baseline screenshots | `PRD/reports/baseline/{home,analyze,mathematics,datasets}.png` (1440 px wide). |

## Seen in the baseline screenshots

- Headings render in a Times fallback: the Inter font is not applied.
- "How it works" and parts of "What it does" are blank until scroll animations fire (content invisible to screenshots, printing and users with slow scroll).
- Home shows 31.3% / 26.7% / 82.2 "impact" numbers that are not backed by any dataset.

## Not done here (on purpose)

- The paper folders (`paper1/`, `paper2/`, most of `experiments/`) are still untracked; they are outside the platform scope and are left as they were.
- `.git` holds 1.9 GB of packs from earlier tool checkpoints (`refs/codex/...`). Not touched: cleaning it would delete history.
- No remote is configured, so nothing is pushed.
