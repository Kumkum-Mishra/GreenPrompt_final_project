# Paper 2 writing plan: new manuscript from the P2-0 to P2-7 results

Written 19 Dec 2026, after all experiments were finished. This is a plan only; nothing has been written yet.
Sources: the rejected manuscript `paper2/Paper_2.docx` (about 18,500 words, 44 references, 8 figures, 8 tables), the
master plan (`MASTER_PLAN.md`), the preregistration, and the reports P2-0 to P2-7 in `docs/`.

---

## 0. What changes, in one paragraph

The old paper proposed GMES and DGMES and tested them against their own arithmetic. Reviewers rejected it for novelty.
The new paper treats catalogue-based multi-criteria selection, including GMES and DGMES, as the thing under test.
It measures what 14 open models actually spend in GPU energy per correct answer, and asks whether catalogue scores,
price, size, per-token energy labels and selection policies pick the efficient model. Every result can fail, and two
preregistered hypotheses did fail. It is a new paper, not a revision, so there is no response sheet. It goes to a
new journal.

---

## 1. Deliverables

| # | File | Contents |
|---|---|---|
| 1 | `paper2/Paper_2_R.docx` | The new manuscript, in the same layout as `Paper_2.docx`: same fonts, front-matter order, heading style and reference style. The original file is left unchanged. |
| 2 | `paper2/Paper_2_supplement.docx` | Per-model tables, prompt templates, the full preregistration, and the legacy-catalogue audit |
| 3 | `experiments/paper2_restructure/RELEASE/Paper2_reproducibility_bundle.zip` | Items, raw measurements, graded answers, analysis scripts, preregistration with hashes, catalogue snapshot (built as for Paper 1) |
| 4 | `experiments/paper2_restructure/writing/build_paper2.py` | A build script that generates every data table from the result CSVs and numbers citations automatically, so no number or citation is typed by hand |
| 5 | `paper2/Cover_letter.docx` | A short cover letter to the editor, which states the link to Paper 1 |

Target length: 7,500–8,500 words in the main text, against 18,500 now. Everything else goes to the supplement.

---

## 2. Title, abstract, keywords

### Title options

- **A (recommended).** *Do Efficiency Scores Pick Efficient Language Models? Measured Energy per Correct Answer of 14 Open Models and the Limits of Catalogue-Based Selection*
- B. *Choosing a Language Model by Energy: Catalogue Scores, Multi-Criteria Rankings and Selection Policies Tested on Measured GPU Energy*
- C. *Price, Size and Catalogue Scores Do Not Tell You Which Language Model Saves Energy: A Preregistered Measurement Study*

A follows the question-then-study pattern that worked for Paper 1 and names the measured quantity.

### Abstract (structured, about 250 words; every number from the reports)

- **Context:** organisations pick LLMs by catalogue attributes and composite scores, but these rarely include energy.
- **Objective:** test whether catalogue-based selection picks energy-efficient models, and when switching model per task
  or per prompt saves energy without losing accuracy.
- **Method:**
  - 14 open models (3–32B, including two MoE models) on one A100, with a validated board-energy counter;
  - 800 items from GSM8K, MMLU, SQuAD and MBPP;
  - six preregistered hypotheses, a 50/50 calibration/test split for policies, and SMAA-2 for ranking robustness.
- **Results:**
  - Energy per correct answer varied 7.4-fold.
  - Catalogue score vs energy: τ = 0.21, not distinguishable from chance across models. Measured composite: τ = 0.65.
  - Output price was unrelated to per-token energy (ρ = 0.15).
  - Per-token cost followed active parameters (ρ = 0.94), but smaller models often cost more per answer.
  - Two MoE models dominated.
  - The break-even rule predicted the cascade outcome in 4 of 4 tasks.
  - Task-aware selection saved 12% but just missed the 5 pp accuracy guard.
  - Prompt-keyword weighting (DGMES) saved 49% only by losing 17 pp of accuracy.
- **Conclusion:** measure energy per correct answer on your own task and hardware. Catalogue attributes are not a
  substitute, and a single efficient model was hard to beat.

### Keywords

model selection; inference energy; multi-criteria decision making; large language models; energy per correct answer;
mixture of experts; LLM routing; preregistration.

"Green" is dropped from the score names and keywords, because the catalogue score was not shown to track energy.

---

## 3. Manuscript structure, with sources

| Section | Content | Source | Words |
|---|---|---|---|
| Front matter | Same authors and order as `Paper_2.docx` (see Decision 3); declarations; data availability pointing to the bundle | old docx | — |
| **1 Introduction** | The selection problem and why energy is missing from it; the research question; contributions C1–C4 tied to literature strands; Table 1 (contributions); continuous text with no subheadings (the Paper 1 lesson) | MASTER_PLAN §2 | 900 |
| **2 Background and model** | 2.1 LLM evaluation, routing and cascades (FrugalGPT, RouteLLM, AutoMix, Hybrid LLM, the unified routing–cascading paper); 2.2 MCDM and weight robustness (SAW, TOPSIS, VIKOR, SMAA-2, weight-stability intervals); 2.3 Inference energy and measurement boundaries, citing Paper 1; 2.4 Accounting model across models: E = e0 + c_p·T_in + c_d·T_out + c_x·T_in·T_out, energy per correct answer, the verbosity term, the cascade break-even q*; 2.5 Hypotheses H1–H6 (Table 2) | old §2 (shortened), preregistration | 1,600 |
| **3 Method** | 3.1 Origin: the earlier prototype (GMES/DGMES) and why its catalogue was replaced; 3.2 Public catalogue snapshot (OpenRouter, dated, hashed); 3.3 Platform, meter and Step 0, citing Paper 1 for the protocol, with this card's validation numbers; 3.4 Models (Table 3) and tasks; 3.5 Measurement and grading; 3.6 Policies; 3.7 Preregistration, deviations D1–D2, statistics | P2-0, P2-1, P2-3, prereg | 1,400 |
| **4 Results** | 4.1 Meter and repeatability; 4.2 Energy coefficients by model (H4a); 4.3 Measured energy and accuracy, Pareto front; 4.4 Do catalogue scores and prices track energy? (H1, H1b, H2); 4.5 Per-token labels vs energy per answer (H3, H4b); 4.6 Ranking robustness: catalogue vs measured inputs (P2-2 vs §6 re-run); 4.7 Selection policies and the cascade break-even (H5, H6) | P2-3 to P2-7 | 2,400 |
| **5 Discussion** | 5.1 What the results mean for MCDM-based model selection (inputs, not methods, caused the instability); 5.2 Implications for managers: decision procedure (Table 10) and reporting checklist (Table 11); 5.3 Limitations | reports | 1,300 |
| **6 Conclusion** | Answers to the research question, with no new claims | — | 300 |
| **Appendices** (in the supplement) | A: legacy catalogue audit and what the old results did and did not show; B: full per-model × task table; C: grading rules and format-failure rates; D: exploratory analyses, labelled; E: prompt templates | P2-0, P2-5–P2-7 | — |

### Contributions (Table 1)

| | Literature strand | Common belief or practice | What this study adds | Evidence |
|---|---|---|---|---|
| C1 | LLM catalogues and MCDM model selection | Composite scores of price, speed and context identify efficient models | First test against measured energy per correct answer: catalogue τ = 0.21 (n.s. across models); price unrelated; measured inputs τ = 0.65 | H1, H1b, H2 |
| C2 | Energy leaderboards and per-token labels | Energy per token ranks models for efficiency | Per-token and per-answer rankings disagree (τ = 0.69); verbosity can double energy at equal size; active, not total, parameters set per-token cost | H3, H4 |
| C3 | Weight robustness in MCDM | Rankings are unstable mainly because weights are arbitrary | With measured inputs, five methods agree on the winner and weight-stability intervals are wide; most instability came from catalogue inputs | P2-2 vs P2-6 |
| C4 | Routing and cascades | Routing to smaller models saves energy | A closed-form break-even q* predicts cascade outcomes (4 of 4); against an efficient MoE baseline, realistic policies either lose accuracy or spend more; oracle headroom is 56% | H5, H6 |

---

## 4. Tables and figures (main text)

| # | Type | Content | Source file |
|---|---|---|---|
| Fig 1 | Overview | Study pipeline: catalogue → candidate models → meter → measurement → hypotheses → policies; minimal text (the Paper 1 lesson) | new |
| Fig 2 | Scatter | Accuracy vs energy per correct answer, 14 models, Pareto front marked, MoE models highlighted | p2_5_model_task.csv |
| Fig 3 | Rank plot | Catalogue rank vs measured rank (E_correct), with H1/H1b τ | p2_6_attributes.csv |
| Fig 4 | Scatter | c_d vs active parameters (dense and MoE marked), with total-parameter positions shown faintly | p2_4_coefficients.csv |
| Fig 5 | Bar or dot | Policy saving vs accuracy change, with CIs and the −5 pp guard line | p2_7_policies.csv |
| Table 1 | Contributions | §3 above | — |
| Table 2 | Hypotheses | H1–H6 with test and rule | preregistration |
| Table 3 | Models | Name, total and active params, quantisation, digest prefix, price, context | meta.json, candidate_pool.csv |
| Table 4 | Meter validation | Step 0 numbers for this card | P2-3 |
| Table 5 | Coefficients | c_p, c_d, c_d/c_p per model with CIs | P2-4 |
| Table 6 | Measured table | Pooled accuracy, E_req, E_correct, output tokens per model | P2-5 |
| Table 7 | Hypothesis results | Estimate, CI, verdict, Holm p (as in P2-6 and P2-7) | summary.json |
| Table 8 | Ranking robustness | Catalogue vs measured: winners per method, SMAA b¹, stability intervals | P2-2, p2_mcdm_*.csv |
| Table 9 | Policies | Test-half saving and accuracy with CIs | p2_7_policies.csv |
| Table 10 | Decision procedure | Steps for a manager choosing a model for energy | Discussion |
| Table 11 | Reporting checklist | What to report when claiming an "efficient" model | Discussion |

The figures will use one colour scheme, with every colour palette checked for colour-blind safety before use. The
data tables are generated by the build script from the CSVs.

---

## 5. What is reused from the old manuscript, and what is dropped

| Old part | What happens |
|---|---|
| §1 Introduction | Rewritten around the new question; motivation paragraphs on model diversity kept in shortened form |
| §2 Related Work (2.1–2.6) | Merged into one review (§2.1–2.3); duplicated text removed; the garbled §2.6 sentence removed |
| §3 GMES/DGMES framework | Shrunk to §3.1 "the earlier prototype": formulas kept briefly so readers know what was tested |
| §4 Setup (Yupp catalogue, 200 synthetic prompts, 6 DGMES scenarios) | Removed from the main text; described in Appendix A |
| §5 Results (category rankings, rule comparison, cost ablation, scenarios) | Removed; the circular results are explained in Appendix A, not repeated |
| §6–§8 Discussion, Limitations, Future work | Rewritten from the new results; the 16 limitation and future-work subsections become one limitations section |
| §6.5 link to the Green Carbon Score | Removed (that score is withdrawn in Paper 1) |
| References | The 44 kept where still cited, renumbered automatically; new references added (§6) |

---

## 6. References to add

These are needed for the new content. Each will be checked against the publisher or arXiv page before it is used; none
will be cited from memory.

- **Benchmarks:** GSM8K (Cobbe et al. 2021), MBPP (Austin et al. 2021), SQuAD (Rajpurkar et al. 2016); MMLU is already cited.
- **MCDM:** TOPSIS (Hwang & Yoon, already cited), VIKOR (Opricovic & Tzeng 2004), SMAA-2 (Lahdelma & Salminen 2001).
- **MoE:** a standard reference (Shazeer et al. 2017, or Fedus et al. 2022), plus the model cards of the two MoE models.
- **Energy measurement and leaderboards:** the ML.ENERGY benchmark, the AI Energy Score, and NVML energy-counter
  studies (for example Yang et al. on GPU power measurement accuracy).
- **Tools and data:** Ollama, the OpenRouter models API (with snapshot date), and Paper 1 (cited as under review at
  Engineering Management Journal).
- **Statistics:** Kendall τ, ICC (Shrout & Fleiss 1979), Holm (1979), the bootstrap (Efron & Tibshirani).

---

## 7. Things to state openly in the paper

1. **The method of the rejected version is the object of the test.** GMES (the catalogue score) tracked energy only
   weakly, and DGMES saved energy by losing 17 pp of accuracy because it has no accuracy term.
2. **H2 and H6 failed** under their preregistered rules, and H1 passed only weakly. This is reported with the same
   prominence as the supported results.
3. **Deviations:**
   - D1: models were stored on the RAM disk;
   - D2: the benchmark block cap was raised from 5 to 200 requests after the smoke test and before any full-run data,
     with the reason given.
4. **Exploratory analyses are labelled as exploratory:**
   - the model-level permutation p for H1;
   - H4a without gemma4:26b;
   - the margin sensitivity for H6;
   - the benchmark-based coefficient refit;
   - the retest output-length decomposition.
5. **Limitations:** one GPU type, one runtime, Q4 quantisation, a single price snapshot, 100 test items per task; the
   Yupp catalogue is no longer available.
6. **Relationship to Paper 1:** it shares the meter protocol, which is cited, not copied. The question (which model,
   rather than which prompt) and the data are different.
7. **AI-use disclosure:** if the journal asks, state that AI tools assisted with code and drafting, and that the authors
   checked every number and claim.

---

## 8. Work order

1. Decisions in §9 (you).
2. Build script skeleton: reads the CSVs and writes the data tables and numbered citations into a docx in the
   `Paper_2.docx` layout.
3. Figures 1–5, each checked by rendering.
4. Draft sections in this order: Method, Results, Background and model, Discussion, Introduction, Abstract, Conclusion.
   The ones that depend most on the data come first.
5. Supplement (Appendices A–E).
6. Reference check: every reference verified, every citation in the text matched to the list.
7. Number check: every number in the text traced to a CSV or report, using a script that lists every number in the
   docx and its source.
8. Reproducibility bundle and SHA-256, as for Paper 1.
9. Cover letter.
10. Final read and render check, then hand-over to you for co-author review.

---

## 9. Decisions (answered 19 Dec 2026)

1. **Journal:** not chosen yet. The manuscript is written journal-neutral: the layout of `Paper_2.docx`, numbered
   references and a structured abstract. It will be adapted to the chosen journal's template before submission.
2. **Title:** A, *Do Efficiency Scores Pick Efficient Language Models? Measured Energy per Correct Answer of 14 Open
   Models and the Limits of Catalogue-Based Selection*.
3. **Authors:** Devesh Kumar Gola is first author, the order of `Paper_2.docx` (Devesh Kumar Gola, Kumkum Mishra,
   Himanshu Dhaka, Kapil Kumar; Kapil Kumar corresponding). The contributions statement is rewritten to match, with
   Devesh Kumar Gola listed first.
4. **Score names:** keep GMES and DGMES, described as the methods under test.
5. **File format:** a new docx in the layout of `Paper_2.docx`.
