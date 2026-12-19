# The Complete Guide to GreenPrompt, Paper 1 and Paper 2

This guide explains the whole project in plain language: the problem, the two research papers, the website, and how everything fits together. It assumes no background in energy measurement or statistics. Read it from start to finish once, then use the section headings to look things up.

---

## 1. The project in one minute

Large language models (LLMs) such as Llama, Mistral, Gemma and Qwen use electricity every time they answer a question. A company that runs them answers millions of questions, so small differences per answer add up to a large energy bill and carbon footprint.

People try to reduce this energy in two ways:

1. **Change the prompt** (the question). Make it shorter, compress it, or ask for a shorter answer.
2. **Change the model.** Pick a smaller, cheaper or "more efficient" model, or send easy questions to a small model and hard ones to a big model.

Our project measured, with real hardware, whether these ideas actually save energy.

- **Paper 1** studies changing the prompt. Main finding: the energy is decided by the **answer**, not the question. An output token costs 28–37 times as much as an input token. Compressing the prompt almost never pays off; asking for a shorter answer saves 14–40% but can cost accuracy.
- **Paper 2** studies changing the model. Main finding: the attributes people use to choose models (price, context length, size) do **not** tell you which model uses the least energy. You have to measure **energy per correct answer** on your own task and hardware. Across 14 models this varied 7.4-fold.
- **The GreenPrompt website** turns both studies into tools anyone can use: estimate a prompt's energy, see which change saves energy, and choose a model by measured energy per correct answer.

---

## 2. Background ideas you need

### 2.1 Tokens

LLMs do not read words; they read **tokens**, pieces of words. "Photosynthesis" might be three tokens. Roughly, 100 tokens ≈ 75 English words.

- **Input tokens** (prompt tokens): the question you send.
- **Output tokens**: the answer the model writes.

### 2.2 Prefill and decode: why output is expensive

A model handles a request in two phases.

1. **Prefill**: it reads all input tokens at once, in parallel. This is fast per token.
2. **Decode**: it writes the answer **one token at a time**, and each new token needs a full pass through the model. This is slow per token.

That is why one output token costs far more energy than one input token. This single fact explains most of Paper 1.

### 2.3 Energy units

- **Joule (J)**: the basic unit of energy. A 100 W bulb uses 100 J every second.
- **Watt (W)**: power, which is energy per second.
- **Watt-hour (Wh)** = 3,600 J. **Kilowatt-hour (kWh)** = 1,000 Wh = 3.6 million J. Electricity bills use kWh.

A typical answer in our studies used between about 18 J and 1,150 J of GPU energy.

### 2.4 How we measured energy

We rented an **NVIDIA A100** data-centre GPU. Every NVIDIA GPU has a built-in **energy counter** (read through a library called **NVML**) that keeps a running total of the energy the graphics board has used. We read the counter before and after a batch of requests and subtract.

Four details make the measurement trustworthy:

1. **Validation.** We checked the counter against power readings taken every 50 milliseconds. They agreed within about 1%.
2. **Idle power.** A GPU with a model loaded uses 36–45 W even when doing nothing. We subtract this so that we measure only the energy caused by the request. This is the **net energy**.
3. **Minimum block length.** The counter only updates about every 0.11 s, so very short measurements read about 19% too low. We repeated each request until the measurement window lasted at least 3 seconds, then divided by the number of repeats.
4. **No caching.** Each repeat carried a random ID so the server could not reuse earlier work.

**Measurement boundary:** we measured the **GPU board only**. Host CPU, memory, networking, cooling and the energy to manufacture the hardware are not included. Real total energy is higher. We do not convert to carbon emissions, because that depends on the local electricity grid.

### 2.5 Why we threw away our earlier energy numbers

Before these studies, the prototype measured energy with a software tool called **CodeCarbon** on laptops. The model ran in a separate program (the **Ollama** server), but CodeCarbon only watched the client program. So every "energy" value was really **elapsed time × about 10 W**, not measured energy. We discovered this, withdrew those numbers, and rebuilt everything on the GPU counter. Both papers say this openly. It is an important part of their credibility.

### 2.6 Accuracy and grading

To count correct answers we used public benchmarks with known answers:

- **GSM8K**: school maths word problems (the answer is a number).
- **MMLU**: multiple-choice questions on many subjects (the answer is a letter).
- **SQuAD**: questions about a paragraph (the answer is a short phrase from the text).
- **MBPP**: small Python programming tasks (the answer is code, checked by running tests).

Grading was strict about format: the answer had to end with an "Answer:" line. An application cannot use an answer it cannot parse.

### 2.7 Statistics in plain words

- **Confidence interval (CI)**: a range that probably contains the true value. "12% saving (95% CI 8.6–15.2%)" means we are fairly sure the true saving is between 8.6% and 15.2%.
- **Bootstrap**: a way to get a CI by re-sampling the data thousands of times and seeing how much the result moves.
- **p-value**: how surprising the result would be if there were really no effect. A small p (below 0.05) means the effect is unlikely to be chance.
- **Kendall's τ (tau) and Spearman's ρ (rho)**: measures of how well two rankings agree. 1 = same order, 0 = unrelated, −1 = reversed.
- **R²**: how much of the variation a formula explains. 0.999 means it explains 99.9%.
- **Preregistration**: writing down the hypotheses, tests and pass/fail rules **before** collecting data, and freezing the analysis code with a **SHA-256 hash** (a digital fingerprint that changes if a single character changes). This proves we did not adjust the analysis after seeing the results.
- **Hypothesis "supported"**: the result met the pass rule fixed in advance.

### 2.8 Other terms

- **Ollama**: free software that runs open LLMs on your own machine or server.
- **Quantisation (4-bit)**: storing model weights with fewer bits so the model is smaller and faster, with little loss in quality.
- **Parameters**: the numbers inside a model; "7B" means 7 billion. More parameters usually means more capable but more expensive.
- **Mixture of experts (MoE)**: a large model in which only a small part is used for each token. qwen3:30b-a3b has 30B parameters but uses about 3B per token.
- **Pareto front**: the set of models where you cannot get better accuracy without spending more energy. Every other model is beaten by one of them on both.
- **Cascade**: try a cheap model first and pass the question to a big model only if needed.

---

## 3. How the project started and why it changed

The project began as **GreenPrompt AI**, a student system with four parts:

1. A **prompt analyser** that classified a prompt's style (zero-shot, few-shot, chain-of-thought…) and task.
2. A **Green Carbon Score (GCS)**: token count × hand-chosen weights for style and task × a constant, presented as a measure of a prompt's sustainability.
3. A **prompt optimiser**: a fine-tuned **FLAN-T5 Small** model that rewrote prompts to be shorter.
4. A **model recommender** that ranked models with **GMES** (an equal-weight score of speed, latency, context and cost) and **DGMES** (weights that change with the prompt).

When the papers went to journals, reviewers raised hard questions, and we re-examined everything. We found serious problems:

- The energy numbers were time × 10 W (Section 2.5).
- The prototype had a hidden rule that **added** "Respond in at most 60 words…" to prompts. This made 26 of 30 short prompts longer and halved one model's maths accuracy.
- The rewriter's training and test data overlapped (99.7% of test targets also appeared in training), so its near-perfect scores were not real.
- The GCS's link to energy came entirely from its token count, and an earlier significance test had a coding error.
- The model catalogue for GMES came from a third-party website (Yupp) that has since shut down. Its data had copy errors and an outlier, and the evaluation was circular.

Instead of patching, we **rebuilt both studies around real measurement** and turned the old claims into hypotheses to test. Some old ideas were confirmed, some were withdrawn, and both papers report this honestly. That honesty, plus the preregistration, is what makes the new versions strong.

---

## 4. Paper 1: When does prompt compression save energy?

**Full title:** *When Does Prompt Compression Save Inference Energy? A Break-Even Model and Measurement Study of Input Compression and Output Control on Locally Served Language Models*

**Authors:** Kumkum Mishra (first), Devesh Kumar Gola, Himanshu Dhaka, Kapil Kumar (corresponding).

**Status:** revision for the journal (manuscript 261354938, round R2) is complete and due 9 January 2027, but not yet submitted. Files: `papers/paper1_prompt_compression_energy/`.

### 4.1 The question

People say "shorter prompts save energy". Paper 1 asks: **when does changing a prompt actually reduce energy**, once you count:

1. the energy of the **compressor** itself (the tool that shortens the prompt uses energy too);
2. **reuse** (a compressed prompt used many times spreads the compressor's cost);
3. **rebound** (a shorter prompt can make the model write a longer answer, and answers are expensive).

### 4.2 The energy formula

For one request with T_in input tokens and T_out output tokens:

**E = e0 + c_p·T_in + c_d·T_out + c_x·T_in·T_out**

- e0: fixed cost per request;
- c_p: energy per input token (prefill);
- c_d: energy per output token (decode);
- c_x: extra decode cost when the context is long (each new token looks back at all earlier ones).

We measured these coefficients for each model with a calibration grid. The formula fitted with R² ≥ 0.999.

### 4.3 The break-even idea

Treat a compressor like a business investment: it has a cost per call and saves something per token removed. It pays off only if:

**energy saved per removed token × fraction removed > compressor's energy per input token**

From this comes the **break-even prompt length L\***: the compressor saves energy only for prompts longer than L\*. If the compressor's cost per token is higher than what each removed token saves, **no prompt is long enough** and it never pays.

Two more quantities come from the same model:

- **Reuse threshold N\***: how many times a compressed prompt must be reused to repay the compressor.
- **Rebound ratio R**: the share of the saving that is eaten by a longer answer. R ≥ 1 means the longer answer cancels the whole saving.

These ideas come from engineering economics (break-even analysis) and energy economics (the rebound effect).

### 4.4 What we tested

- **Models:** Llama 3.2 3B and Mistral 7B, 4-bit, served by Ollama on one A100.
- **Workloads:**
  - SQuAD questions with 150, 500, 1,000 or 2,000 tokens of context. This workload is input-heavy.
  - GSM8K maths problems with 0, 2, 8 or 16 worked examples. This workload is output-heavy.
- **Interventions (changes to the prompt):**
  - I1 filler removal (delete words like "please", "basically");
  - I2 the rebuilt fine-tuned rewriter (FLAN-T5);
  - I3 **LLMLingua-2**, a published compressor that deletes low-information tokens;
  - I4 **output control**, an instruction matched to the task that asks for a short answer;
  - I5 the original prototype, for comparison.
- **Experiments:**

| Experiment | What it did |
|---|---|
| Step 0 | Validated the GPU energy counter |
| E1 | Calibrated the energy formula and the compressors' own energy |
| E2 | 300 natural prompts: do prompt features predict energy? |
| E3 | Rebuilt the rewriter with clean data and tested it on unseen prompts, with a blinded human audit |
| E4 | The main preregistered factorial study: 7,168 measured blocks |
| E6 | Tested a decision rule on held-out items |

### 4.5 Results, hypothesis by hypothesis

| Hypothesis | Result | Verdict |
|---|---|---|
| **H1** Output tokens cost much more than input tokens | 36.5× more on Llama, 28.5× on Mistral | Supported |
| **H2** Prompt features (style, task, the GCS) add little once output length is known | Output length alone explains **99.9%** of energy variance across 300 prompts; the GCS adds 0.0002. The GCS is **withdrawn** | Second half strongly supported; first half not as worded |
| **H3** The original rewriter does not generalise | It left 71% of unseen natural prompts unchanged; its big "savings" came from cutting off prompts at 128 tokens | Supported |
| **H4** Compression pays only above the predicted break-even length, which is shorter for the larger model | No saving ever appeared below L\*; L\* was 6–17× shorter for Mistral | Supported |
| **H5** Output control saves energy on output-heavy tasks | Saved 14–40% on SQuAD and 4–35% on GSM8K, but stayed within the 5-point accuracy margin in only 1 of 4 model–workload combinations | Partly supported |
| **H6** The formula predicts held-out savings | R² = 0.994–0.996, correct sign for about 92% of items | Supported |

Key numbers to remember:

- **Input compression saved energy in only 1 of 34 cases**: LLMLingua-2 on Mistral at 2,000 tokens, 9% saving, with a 15-point accuracy loss.
- **The fine-tuned rewriter never paid.** It costs 0.36 J per input token to save 0.02–0.04 J per removed token. It would need 145–276 reuses to repay itself, and in the human audit about half its rewrites dropped a requirement.
- **Rebound is real.** LLMLingua-2 made answers longer in 13 of 14 cases. The original prototype more than doubled energy on SQuAD by making answers longer.
- **The decision rule** (apply a change only if its predicted saving is positive and it passed the accuracy check) cut energy by **13.2% at equal accuracy** where output control was safe.

### 4.6 What Paper 1 means

- For short and medium prompts on local models, **energy is decided by the answer, not the prompt**.
- Treat prompt optimisation like an investment: measure the costs on your own hardware, compute the break-even length, and compress only above it.
- **Output control is the biggest lever**, but always check accuracy, because a generic "be brief" instruction can break maths answers.
- Energy claims need a stated measurement boundary. Paper 1 gives a checklist that would have caught our own earlier CodeCarbon error.

### 4.7 Limitations of Paper 1

- One GPU type and host.
- Two small, quantised models.
- Prompts up to about 2,000 tokens, so Llama's break-even lengths of about 2,700–2,900 tokens are predictions, not observations.
- The GPU board only.
- Two English benchmarks of about 100 items each.

---

## 5. Paper 2: Do efficiency scores pick efficient models?

**Full title:** *Do Efficiency Scores Pick Efficient Language Models? Measured Energy per Correct Answer of 14 Open Models and the Limits of Catalogue-Based Selection*

**Authors:** Devesh Kumar Gola (first), Kumkum Mishra, Himanshu Dhaka, Kapil Kumar (corresponding).

**Status:** written and revised after a reviewer-style critique, aimed at a sustainable-AI journal; the journal is not yet chosen and it has not been submitted. Files: `papers/paper2_energy_per_correct_answer/`.

### 5.1 The question

Organisations choose models from **catalogues** that list price per token, context length and size, often combined into one score. Paper 2 asks:

1. Do these catalogue attributes identify the models that use the **least energy for a correct answer**?
2. What is the right metric for "efficient"?
3. When do model-selection rules and cascades actually save energy?

### 5.2 Energy per correct answer

**E_correct = total energy over all questions ÷ number of correct answers**

This metric charges a model for every answer, including wrong ones, and credits it only for correct ones. It captures three things at once:

1. **per-token cost**: big models cost more per token;
2. **verbosity**: some models write much longer answers;
3. **accuracy**: a model that is often wrong wastes energy.

A model can be cheap per token and still expensive per correct answer if it is wordy or often wrong.

### 5.3 The cascade break-even rule

An **agreement cascade** sends every question to two cheap models, s1 and s2. If they agree, their answer is used; if not, the question goes to a large model L. With escalation rate q (the share of questions that go to L), the cascade saves energy only if:

**q < q\* = 1 − (E_s1 + E_s2) / E_L**

q\* can be computed **before** deploying the cascade, from a few calibration measurements. If the two cheap models together cost more than the large one, q\* is negative and the cascade can never pay.

### 5.4 What we tested

- **14 open models**: 3B to 32B parameters, six families (Llama, Gemma, Qwen, Mistral, Phi, Granite), including two MoE models, qwen3:30b-a3b and gemma4:26b. All 4-bit, on one A100, with the same meter as Paper 1.
- **800 questions**: 200 each from GSM8K, MMLU, SQuAD and MBPP, the same for every model.
- **Catalogue data**: a dated public snapshot of the OpenRouter model list (prices, context length) taken on 18 December 2026.
- **Calibration**: 18 measurement blocks per model to fit the same energy formula as Paper 1.
- **Six hypotheses**, frozen with hashes before any data.
- **Selection policies** fitted on one half of the questions and tested on the other half.
- **Scale**: a 16.7-hour GPU run of 12,320 benchmark blocks, with a 10% retest for repeatability.

### 5.5 Main results

**Energy and accuracy**
- Energy per correct answer ranged from **117 J (llama3.2:3b) to 869 J (gemma3:27b)**, a **7.4-fold** spread.
- Accuracy ranged only from **0.71 to 0.90**.
- The **Pareto front** has three models: llama3.2:3b (cheapest), qwen3:30b-a3b, and gemma4:26b (most accurate). Both MoE models are on it.
- The big dense models (qwen3:32b, gemma3:27b) were 2 points less accurate than gemma4:26b and spent 3.5–4 times as much per correct answer.

**Per-token cost follows active parameters**
- An output token cost 22–41 times as much as an input token, which agrees with Paper 1.
- Energy per output token tracks **active** parameters (ρ = 0.94), not total parameters (ρ = 0.50). That is why the MoE models are cheap.

**Hypotheses**

| Hypothesis | Result | Verdict |
|---|---|---|
| **H1** A catalogue score (price + context) ranks models like energy per correct answer | τ = 0.21: weak. Across models it is not established (model-level p = 0.17) | Rule met but weak; not evidence that catalogues predict energy |
| **H1b** A score with **locally measured** speed and latency does | τ = 0.65 | Supported at both levels |
| **H2** Price tracks energy per token | ρ = 0.15, p = 0.30 | Not supported: price says nothing about energy |
| **H3** Per-token ranking and per-answer ranking disagree | τ = 0.69, below the 0.8 threshold | Supported for these models |
| **H4** Per-token cost rises with size, but smaller is not always cheaper per answer | ρ = 0.94; smaller-but-costlier pairs appeared in all 4 tasks | Supported |
| **H5** The break-even rule predicts whether a cascade saves energy | Correct in **4 of 4** tasks | Supported |
| **H6** Task-aware selection saves energy without losing more than 5 points of accuracy | 12% saving, but accuracy −3.0 points with a lower bound of −5.25, just outside the guard; DGMES saved 49% by losing 17 points | Not supported |

**Policies against "always use the most accurate model" (gemma4:26b)**

| Policy | Energy saving | Accuracy change |
|---|---|---|
| Task-aware smallest adequate model | 12.0% | −3.0 points |
| DGMES (our old prompt-based weighting) | 48.9% | −17.3 points |
| Always the smallest model | 31.5% | −15.0 points |
| Preregistered cascade | spent 175% **more** | — |
| Oracle (perfect knowledge, a bound only) | 56% | +7 points |

### 5.6 The multi-criteria analysis, fixed after critique

A reviewer-style critique pointed out a circularity. The original analysis put energy per correct answer **into** the multi-criteria ranking (SAW, TOPSIS and VIKOR, with SMAA over 10,000 random weightings) and then praised the ranking for choosing energy-efficient models.

We split it into two questions.

1. **Validation, with energy left out of the inputs.**
   - With catalogue inputs only (price, context), the five methods agreed with each other (τ 0.89–0.98) but **not with measured energy** (τ 0.18–0.24).
   - With locally measured accuracy, speed, latency and context (still no energy), the methods chose a Pareto-front model under 94–100% of weightings and agreed with energy at τ 0.41–0.69.
2. **Decision analysis, with energy included.** Every method chose gemma4:26b.

The honest conclusion: **measurement adds validity, not stability.** Catalogue rankings were stable but uninformative about energy.

Two more checks added in revision:

- **Two-level statistics.** Every rank result is reported for the 14 measured models (item level) and for models in general (model level). Only H1b holds at both levels.
- **Grading bound.** Counting every wrongly formatted answer as correct changed accuracy rankings (τ 0.72) but hardly changed the energy ranking (τ 0.98), and left the Pareto front and the recommended model unchanged.

### 5.7 What Paper 2 means for sustainability

Answering one million questions of this mix correctly would take about:

| Model | GPU-board energy per million correct answers |
|---|---|
| llama3.2:3b | 33 kWh |
| qwen3:30b-a3b | 41 kWh |
| gemma4:26b | 60 kWh |
| gemma3:27b | 241 kWh |

Among models of similar accuracy (0.87–0.90), **model choice alone changes energy four- to six-fold**. The best realistic routing policy saved only 12%. So the biggest sustainability lever is choosing the model by measured energy per correct answer.

Paper 2 also gives practitioners:

- a seven-step decision procedure: use catalogues only for the shortlist, measure on your own task and hardware, choose from the Pareto front, check q\* before a cascade;
- a reporting checklist for claims that something is "energy-efficient".

### 5.8 Novelty, stated narrowly

Energy-aware routers already exist (GreenServ, GUIDE/CAMO, PEARL and others). Paper 2 does **not** claim a new router. Its contributions are:

1. a test of whether catalogue attributes identify efficient models;
2. energy per correct answer as the metric;
3. a closed-form cascade break-even rule evaluated against the most efficient single model;
4. an honest negative result for our own earlier GMES/DGMES method.

### 5.9 Limitations of Paper 2

- One GPU type, one runtime, 4-bit models, one request at a time (no batching).
- 14 models up to 32B, so not the whole model ecosystem.
- One price snapshot.
- 100 test questions per task in the policy test.
- The GPU board only, with no carbon estimate.
- The preregistration was hashed but not posted on a public registry.

---

## 6. How the two papers fit together

| | Paper 1 | Paper 2 |
|---|---|---|
| What changes | The prompt | The model |
| Models | 2 | 14 |
| Main metric | Net energy per request, break-even length | Energy per correct answer |
| Shared method | Same A100 meter, idle subtraction, energy formula | Same |
| Shared finding | Output tokens dominate energy | Output tokens dominate energy; verbosity matters |
| Break-even idea | For compressors | For cascades |
| Old idea withdrawn | GCS score, FLAN-T5 rewriter | GMES/DGMES catalogue ranking |

One model, llama3.2:3b, was measured in both studies. Its energy per output token was 0.780 J in Paper 1 and 0.782 J in Paper 2, on a different card. This cross-check shows that the meter is reliable.

---

## 7. The GreenPrompt website

### 7.1 What it is for

A user can:

- paste a prompt and see its estimated energy, with a range;
- see which change would save energy, ranked by measured effect;
- see what the same prompt would cost on all 14 models;
- choose a model by energy per correct answer;
- check whether a cascade would pay;
- explore the equations, datasets and research.

### 7.2 Pages

| Page | What you see |
|---|---|
| `/` Home | Overview, quick energy estimator, headline findings |
| `/optimizer` | Prompt analysis: detected task, energy estimate, ranked levers (output control, compression with its break-even length, and so on), cost on all 14 models |
| `/models` | Chart of accuracy against energy per correct answer, the smallest adequate model, selection policies, cascade calculator |
| `/mathematics` | Every equation with interactive calculators, validation and regime maps |
| `/datasets` | Every dataset behind the numbers, with downloads and SHA-256 checksums |
| `/research` | Both papers: hypotheses, results, figures |

### 7.3 How it works inside

```
Paper 1 and Paper 2 frozen outputs (experiments/)
            │  backend/research/build_registry.py
            ▼
backend/research/data/registry.json  ───────►  frontend data (built in at build time)
            │
            ▼
FastAPI v2 API (backend/research/)  ◄──── /optimizer page calls it
```

- **Frontend**: Next.js 14 with TypeScript, Tailwind CSS, Recharts for charts and KaTeX for equations. It has light and dark mode and self-hosted fonts. Every page except `/optimizer` works without the backend, because the measured data are built in.
- **Backend**: FastAPI (Python).
  - The **v2 research core** in `backend/research/` has four modules:
    - `energy.py`: the energy formula, the break-even length, q\*, and unit conversion.
    - `recommender.py`: the lowest energy per correct answer under an accuracy rule, the Pareto front, and cascade checks.
    - `service.py`: the full prompt analysis.
    - `registry.py`: loads the measured data.
  - The older **v1 modules** (analyzer, carbon, optimizer, recommendation) are kept so the original API still works.
- **Data registry**: one JSON file built from the frozen research outputs, so the website shows exactly the numbers in the papers.
- **Tests**: 334 backend tests and 93 frontend tests.

### 7.4 Main API endpoints

| Endpoint | What it returns |
|---|---|
| `POST /v2/analyze` | Full prompt analysis |
| `POST /v2/estimate` | Energy for given input and output token counts on a model |
| `GET /v2/recommend` | Recommended model for a task and accuracy rule |
| `POST /v2/cascade`, `GET /v2/q-star` | Cascade check and break-even rate |
| `POST /v2/break-even` | Break-even prompt length for a compressor |
| `GET /v2/health` | Service status |

### 7.5 Running and deploying

See the main `README.md`. In short: `./start-dev.sh` runs everything locally. For the public deployment, the website and the API are two Vercel projects from the same repository (root folders `frontend` and `backend`).

---

## 8. Reproducibility: how anyone can check our results

- **Preregistration and hashes**: each study froze its hypotheses and code before data collection. `preregistration_hashes.txt` lists the SHA-256 fingerprint of every frozen file, and anyone can check that the files still match.
- **Reproducibility bundles**: each study has a zip file with the data, scripts and instructions. For Paper 2 we re-ran the analysis from a fresh copy of the bundle and got byte-identical outputs.
- **Raw data**: every measurement block is stored in `experiments/*/runs_gpu/`.
- **Deviations** from the plan are recorded and reported in the papers. For example, in Paper 2 we raised the number of repeats per block after a smoke test showed short blocks read low.

---

## 9. Questions you may be asked, with short answers

**Why measure at the GPU and not with CodeCarbon?**
CodeCarbon in process mode watched the wrong program and reported elapsed time × 10 W. The GPU counter measures the board directly, and we validated it against independent power readings.

**Why is an output token so much more expensive than an input token?**
Input tokens are processed together in one parallel pass. Output tokens are generated one by one, each needing a full pass through the model.

**Does a shorter prompt save energy?**
Usually not by much, because answers dominate energy. A shorter prompt can even make answers longer (rebound). Compression pays only above a break-even length that depends on the model and the compressor.

**What is the single best way to save energy, according to our results?**
Choose the model by measured energy per correct answer: a four- to six-fold difference at similar accuracy. Second, ask for shorter answers where accuracy allows (14–40%).

**Why not just choose the smallest model?**
Smaller models are often less accurate or wordier, so they can cost more per correct answer. Always-smallest lost 15 points of accuracy.

**Why are the MoE models so efficient?**
They use only a few billion parameters per token (cheap like a small model) while having the knowledge of a large one (accurate like a large model).

**Are the results valid on other hardware?**
The exact joules will differ. The relative findings (output dominates; catalogues do not predict energy; measure energy per correct answer) should transfer, but other GPUs and batched serving were not tested.

**What is preregistration and why does it matter?**
Writing the hypotheses and pass rules down, and fingerprinting the analysis code, before seeing data. It shows we did not tune the analysis to get the results we wanted.

**What did you get wrong before, and how did you fix it?**
The earlier energy meter, the hidden output rule, the leaky rewriter data, the circular catalogue evaluation and an analysis coding error. We rebuilt both studies on validated hardware measurement and report all of these in the papers.

---

## 10. Where to find everything

| You want… | Look in |
|---|---|
| The papers | `papers/` |
| Paper 1 experiments and raw data | `experiments/paper1_round3/` |
| Paper 2 experiments and raw data | `experiments/paper2_restructure/` |
| One report per experiment | `experiments/*/docs/` |
| Reproducibility bundles | `experiments/paper1_round3/RELEASE_R2/`, `experiments/paper2_restructure/RELEASE/` |
| Website code | `frontend/` |
| API code | `backend/` (research core in `backend/research/`) |
| How the platform was rebuilt | `docs/platform/` |

---

## 11. Open items before submission

**Paper 1**
- Submit the revision by 9 January 2027.

**Paper 2**
- Choose the journal.
- Verify the PEARL citation and three references written from memory (Patterson, Wu, BLOOM).
- Deposit the reproducibility bundle (for example on Zenodo) if a DOI is wanted.

**Both papers**
- Confirm author contribution statements.
- Check the equations in Word.
