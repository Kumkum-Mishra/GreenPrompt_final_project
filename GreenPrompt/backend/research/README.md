# research: the measured-energy core (v2 API)

| File | What it does |
|---|---|
| `build_registry.py` | Reads the frozen outputs of Paper 1 and Paper 2 from `experiments/` and writes `data/registry.json` (also copied to `frontend/data/research/`), the download CSVs and the paper figures. Run from the repo root: `.venv/bin/python backend/research/build_registry.py` |
| `registry.py` | Loads the registry once per process |
| `energy.py` | Pure functions: request energy, energy per correct answer, compression break-even L*, rebound R, cascade q* |
| `task_profile.py` | Maps a prompt to the closest measured task (maths, knowledge, reading, code) or marks it as not measured (open, image) |
| `compression.py` | Safe filler trimming with a meaning guard (numbers, code, quotes, names, negations, question words) |
| `recommender.py` | Smallest-adequate model by energy per correct answer, Pareto front, cascade check |
| `service.py` | `/v2/analyze`: estimate, ranked levers, trim, model advice |
| `routes.py` | The `/v2` endpoints (see `/docs`) |

Every number served comes from a measured file; the tests in `tests/` check
that the papers' headline values are reproduced.
