# GreenPrompt backend

FastAPI. Two APIs live side by side:

- **`/v2`: measured-energy API** (`research/`). Used by the platform. Every value comes from Paper 1 and Paper 2 measurements; see [research/README.md](research/README.md).
- **v1 pipeline** (`/process`, `/analyze`, `/carbon`, `/optimize`, `/recommend`). This is the original prototype, kept for compatibility. Its Green Carbon Score and FLAN-T5 rewriter were tested in Paper 1 and found not to predict or save energy. The new pages do not use it.

## /v2 endpoints

| Endpoint | Method | Description |
| --- | --- | --- |
| `/v2/health` | GET | Registry and tokenizer status |
| `/v2/meta` | GET | Hardware, meter, calibrated range, paper sources |
| `/v2/models`, `/v2/models/{id}` | GET | 14 models: coefficients with 95% CIs, per-task accuracy and energy |
| `/v2/recommend?task=&min_accuracy=` | GET | Smallest-adequate model by energy per correct answer, Pareto front |
| `/v2/analyze` | POST | Prompt → task, estimate (J, Wh, gCO₂e), ranked levers, safe trim, model advice |
| `/v2/estimate` | POST | Energy for given token counts and model |
| `/v2/break-even` | POST | Compression break-even length L* and net saving |
| `/v2/cascade`, `/v2/q-star` | POST/GET | Cascade break-even escalation rate q* |
| `/v2/research`, `/v2/datasets` | GET | Paper results and dataset catalogue |

The core install (`requirements.txt`) is enough for `/v2`. The legacy FLAN-T5 optimizer needs `requirements-optimizer.txt` (PyTorch, Transformers) and the weights in `models/`.

## Setup

```bash
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt            # add -r requirements-optimizer.txt for the legacy rewriter
cp ../.env.example ../.env                 # never commit .env
```

## Run the Server

```bash
cd backend
uvicorn app:app --reload --host 0.0.0.0 --port 8000
```

Or:

```bash
python main.py
```

## Run Tests

```bash
cd backend
pytest -v
```

## API Documentation

When the server is running:

- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## Endpoints

| Endpoint | Method | Description |
| --- | --- | --- |
| `/analyze` | POST | Analyze prompt metadata |
| `/carbon` | POST | Estimate Green Carbon Score |
| `/optimize` | POST | Optimize prompt for sustainability |
| `/recommend` | POST | Recommend best LLM |
| `/process` | POST | Run complete pipeline |
| `/health` | GET | Application health check |

## Legacy v1 pipeline

`POST /process` executes:

1. Prompt Analyzer (original)
2. Carbon Estimation (original)
3. Prompt Optimization with the local trained model
4. Carbon Estimation (optimized)
5. Model Recommendation

The optimizer flow is:

1. Generate 3-5 candidate rewrites with `models/greenprompt_model`
2. Reject candidates that lose explicit constraints or drift too far from the original meaning
3. Estimate carbon for valid candidates
4. Rank by semantic similarity, token reduction, readability, and carbon reduction
5. Return the best prompt to the dashboard

## Environment Variables

| Variable | Default | Description |
| --- | --- | --- |
| `APP_NAME` | GreenPrompt AI | Application name |
| `APP_VERSION` | 1.0.0 | Application version |
| `ENVIRONMENT` | development | Environment name |
| `HOST` | 0.0.0.0 | Server host |
| `PORT` | 8000 | Server port |
| `LOG_LEVEL` | INFO | Logging level |
| `LLM_PROVIDER` | rule_based | Optimizer provider (`trained_model`, `rule_based`, `openai`, `anthropic`, `gemini`, `mock`) |
| `TRAINED_MODEL_PATH` | models/greenprompt_model | Local fine-tuned FLAN-T5 model directory |
| `TRAINED_MODEL_DEVICE` | auto | `auto`, `cpu`, `mps`, or `cuda` |
| `OPTIMIZER_NUM_CANDIDATES` | 5 | Number of optimized candidates to generate/rank |
| `OPTIMIZER_NUM_BEAMS` | 5 | Beam-search width for candidate generation |
| `SEMANTIC_SIMILARITY_THRESHOLD` | 0.50 | Minimum similarity required before ranking |
| `OPENAI_API_KEY` | — | OpenAI API key |
| `ANTHROPIC_API_KEY` | — | Anthropic API key |
| `GOOGLE_API_KEY` | — | Google Gemini API key |
| `MAX_PROMPT_LENGTH` | 10000 | Maximum prompt length |
| `CORS_ORIGINS` | * | Allowed CORS origins |

See `.env.example` in the project root for the full list.

## Project Structure

```
backend/
├── app.py                 # FastAPI application
├── research/              # /v2 measured-energy core (platform)
├── main.py                # Entry point
├── config.py              # Environment configuration
├── routes/                # Gateway routes (/process, /health)
├── services/              # Pipeline orchestration
├── schemas/               # Shared response schemas
├── utils/                 # Logging, errors, timing
├── analyzer/              # PRD 1
├── carbon/                # PRD 2
├── optimizer/             # PRD 3
├── recommendation/        # PRD 4
├── logs/                  # Application logs
└── tests/                 # Gateway tests
```
