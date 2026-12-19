# GreenPrompt

**Measured energy for language-model inference: what a request costs, which changes actually save energy, and which model gives the most correct answers per joule.**

GreenPrompt is a web platform and two research studies built on one measurement method: the GPU board-energy counter of an NVIDIA A100, validated against integrated power samples, with models served by Ollama. Every number shown in the platform comes from those measurements.

| Part | What it is |
|---|---|
| **Paper 1** | *When Does Prompt Compression Save Inference Energy?* A break-even model and measurement study of prompt compression and output control on two models (Llama 3.2 3B, Mistral 7B). |
| **Paper 2** | *Do Efficiency Scores Pick Efficient Language Models?* Energy per correct answer for 14 open models on 800 benchmark items, and when cascades save energy. |
| **Platform** | A Next.js website and a FastAPI service that turn both studies into tools: an energy estimator, a model recommender, a cascade calculator, the equations and all datasets. |

New to the project? Start with **[docs/COMPLETE_GUIDE.md](docs/COMPLETE_GUIDE.md)**, a plain-language explanation of both papers and the platform.

## Repository structure

```
GreenPrompt/
├── frontend/                 Next.js 14 website (TypeScript, Tailwind, Recharts, KaTeX)
├── backend/                  FastAPI service
│   ├── research/             v2 research core: energy model, recommender, cascade rule, data registry
│   ├── analyzer/ carbon/ optimizer/ recommendation/   original (v1) modules, kept for the legacy API
│   ├── api/index.py          entry point for Vercel serverless deployment
│   └── tests/                334 tests
├── papers/
│   ├── paper1_prompt_compression_energy/     revised manuscript and response to reviewers
│   └── paper2_energy_per_correct_answer/     manuscript, supplement and cover letter
├── experiments/
│   ├── paper1_round3/        all Paper 1 experiments, raw measurements, analysis and reproducibility bundle
│   ├── paper2_restructure/   all Paper 2 experiments, raw measurements, analysis, writing scripts and bundle
│   └── earlier_rounds/       the few inputs from earlier rounds that the final scripts still read
├── training/                 training code for the original FLAN-T5 prompt rewriter (legacy)
├── docs/
│   ├── COMPLETE_GUIDE.md     plain-language guide to the papers and the platform
│   └── platform/             platform plan and rebuild reports
├── model_data.csv            original model catalogue (used by the legacy recommender and the Paper 2 audit)
├── prompts_dataset.csv       1,000 base prompts (used by Paper 1 and the legacy optimizer)
├── prompt_optimization_dataset.csv   original 10,000 rewrite pairs (legacy rewriter training)
├── build_optimization_dataset.py     script that built the file above
├── start-dev.sh              starts backend and frontend locally
└── .env.example              configuration template (copy to .env; never commit .env)
```

The experiment folder names `paper1_round3` and `paper2_restructure` are kept as they were during the studies, because the frozen preregistration hashes, the reproducibility bundles and the scripts refer to them. The three CSV files stay in the root for the same reason.

## Run it locally

Requirements: Python 3.10+ and Node.js 18+.

```bash
python3 -m venv .venv
.venv/bin/pip install -r backend/requirements.txt
cd frontend && npm install && cd ..
cp .env.example .env          # optional; set LLM_PROVIDER=rule_based unless you have the FLAN-T5 weights
./start-dev.sh
```

- Website: http://localhost:3000
- API: http://localhost:8000 (interactive docs at http://localhost:8000/docs, health check at `/v2/health`)

Only the `/optimizer` page calls the API; every other page works from data built into the frontend.

### Tests

```bash
cd backend && ../.venv/bin/python -m pytest -q     # 334 tests
cd frontend && npx jest                           # 93 tests
cd frontend && npm run build                      # production build
```

## Website pages

| Page | What it does |
|---|---|
| `/` | Overview, quick energy estimate, headline findings |
| `/optimizer` | Paste a prompt: task detection, energy estimate with a range, the changes that save energy ranked by measured effect, the prompt's cost on all 14 models |
| `/models` | Accuracy against energy per correct answer, smallest-adequate recommendation, selection policies, cascade calculator |
| `/mathematics` | The equations, with calculators, validation and regime maps |
| `/datasets` | Every dataset behind the numbers, with downloads and SHA-256 checksums |
| `/research` | The two studies: hypotheses, results, figures |

## Main API endpoints (v2)

| Endpoint | Purpose |
|---|---|
| `GET /v2/health` | Service status |
| `POST /v2/analyze` | Full analysis of a prompt (task, energy estimate, ranked levers) |
| `POST /v2/estimate` | Energy of a request from its input and output token counts |
| `GET /v2/recommend` | Lowest energy per correct answer among models meeting an accuracy rule |
| `POST /v2/cascade` | Checks whether a two-model cascade saves energy |
| `GET /v2/q-star` | Break-even escalation rate of a cascade |
| `POST /v2/break-even` | Break-even prompt length for compression |
| `GET /v2/models`, `/v2/datasets`, `/v2/research` | Measured data behind the website |

## Deployment (Vercel)

The website and the API are deployed as two Vercel projects from this one repository.

| Project | Root directory | Settings |
|---|---|---|
| Website | `frontend` | Framework Next.js (detected). Environment: `NEXT_PUBLIC_API_BASE_URL` = API URL, `NEXT_PUBLIC_SITE_URL` = website URL |
| API | `backend` | Python serverless function `api/index.py` (routing in `backend/vercel.json`). Environment: `LLM_PROVIDER=rule_based`, `LOG_TO_FILE=false`, `CORS_ORIGINS` = website URL |

The FLAN-T5 rewriter (2 GB of weights, `requirements-optimizer.txt`) is not deployed. Paper 1 found that it never saves energy, and the API runs the rule-based optimizer instead.

## Reproducing the research

Each study has a reproducibility bundle with its data, scripts and the SHA-256 hashes of every frozen file:

- Paper 1: `experiments/paper1_round3/RELEASE_R2/Paper1_R2_reproducibility_bundle.zip`
- Paper 2: `experiments/paper2_restructure/RELEASE/Paper2_reproducibility_bundle.zip` (checksum in the `.sha256` file next to it)

The README inside each bundle lists the commands. The GPU measurements themselves need an NVIDIA GPU with NVML. All analysis steps run on a laptop from the bundled raw data.

## Not included

- The 2 GB weights of the original FLAN-T5 rewriter (`models/`). Rebuild them with `training/` if needed.
- A raw 245 MB Ollama server log from the Paper 2 GPU run, and the rewriter weights from the Paper 1 GPU run. Neither is needed for any analysis.
- Secrets. Copy `.env.example` to `.env` and keep `.env` out of version control.

## Authors

Devesh Kumar Gola, Kumkum Mishra, Himanshu Dhaka and Kapil Kumar (corresponding author), Department of CSE, Sharda University, Greater Noida.

Both papers are unpublished manuscripts. Please contact the authors before citing or reusing them.
