# Step 0: meter validation

Goal: show that `powermetrics` package power sees Ollama inference, and measure how far the old CodeCarbon readings are from it. No other energy run starts until this passes.

## Before you start

- Laptop on mains power, battery not low.
- Quit other apps (browser, IDE indexing, Dropbox and similar). Leave Ollama running.
- Do not touch the laptop for about 12 minutes once it starts.

## Run

Terminal window 1 (asks for your sudo password there, never in chat):

```zsh
cd ~/Documents/GitHub/MajorProject/experiments/paper1_round3/meter
./start_power_logger.sh m0
```

Terminal window 2, once window 1 shows it is logging:

```zsh
cd ~/Documents/GitHub/MajorProject/experiments/paper1_round3/meter
../../../.venv/bin/python m0_validate.py
```

When window 2 prints `Done`, press Ctrl-C in window 1. Then:

```zsh
../../../.venv/bin/python m0_analyze.py
```

## Output (`experiments/paper1_round3/runs/m0/`)

| File | Content |
|---|---|
| `powermetrics.txt` | raw package-power log, 500 ms samples |
| `events.csv`, `requests.csv`, `codecarbon.csv` | exact event times, per-request Ollama timings, CodeCarbon readings |
| `m0_windows.csv` | mean watts for each idle, load and model window |
| `m0_requests.csv` | gross and net-of-idle energy per request |
| `m0_boundary.csv` | the same 10 requests under powermetrics and both CodeCarbon modes |
| `m0_verdict.json` | pass or fail |

## Pass criteria

1. Load-ladder watts rise with 1, 2, 4 and 8 busy processes.
2. Mean request watts for both models exceed idle mean + 5 × idle SD.
3. Every request window is at least 95% covered by power samples.

If it fails, the fallback in `MASTER_PLAN.md` §8 applies.
