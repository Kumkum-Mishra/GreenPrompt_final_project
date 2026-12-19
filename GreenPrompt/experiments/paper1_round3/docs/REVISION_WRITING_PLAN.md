# Revision plan: manuscript, response letter and submission package

EMJ manuscript 261354938.R2 → R3. Decision of 12 Dec 2026, due 09 Jan 2027.
Plan written 18 Dec 2026 after reading the R2 manuscript ("pdf paper.r1.pdf", 39 pages) and the previous response sheet ("Response_Sheet.R1").
This is a plan only. No manuscript text has been written yet.

---

## 0. Why the last response sheet failed (and what we do differently)

Reading the previous sheet next to the R2 manuscript shows four faults. Reviewer 3's comment ("Round 2 comments were not answered") is fair.

| Fault in the last sheet | Example | Rule for this round |
|---|---|---|
| Changes were claimed but not made | R3.1 says the intro subheadings were removed, but §1.1–1.3 (Methodological Overview, Research Questions, Contributions) are still there. R3.2 says §2.2/§2.4 were consolidated; they still repeat each other. | Every claimed change is checked in the final PDF before the letter is sent (step 7 below). |
| Answers were generic | "We have clarified…", "We have reviewed the statistical reporting…" with no new numbers. R1 C3 and R2 C2 asked for CIs; none were added. | Every reply quotes the new manuscript text, gives page and line, and states the number that answers the comment. |
| Only section numbers were given as references | "Reference: Sections 5.2, 5.6, and 6.4." | Page and line from the final PDF, and the table or figure number. |
| Problems were softened, not admitted | The constraint engine, process-mode energy and the HumanEval harness fault were not disclosed. | Each one is stated plainly as a correction in the letter and in the manuscript (§6 below). |

---

## 1. Deliverables

| # | File | Format | Notes |
|---|---|---|---|
| D1 | Clean revised manuscript | .docx (python-docx, existing EMJ layout) | Anonymised if EMJ needs blind review: check the old submission |
| D2 | Manuscript with changes highlighted | .docx, all new text in colour | Track changes are useless after a full restructure. Send a coloured version plus a one-paragraph note |
| D3 | Point-by-point response letter | .docx | Round-3 comments in full, plus a table for the Round-2 comments (§5) |
| D4 | Cover letter to the editor | .docx, 1 page | States the restructure, the three corrections and the new title |
| D5 | Online appendix / supplement | .docx or PDF | Prompt examples, boundary audit, old results, carbon table, claims ledger |
| D6 | Reproducibility bundle | .zip + .sha256 | Round-3 data, scripts, preregistration with hashes, figure script. Replaces the round-1 bundle |
| D7 | Claims ledger + checker script | `docs/CLAIMS_LEDGER.csv`, `scripts/check_claims.py` | Every number in D1/D3/D5 links to a CSV cell; the script fails on any mismatch |
| D8 | Data availability statement | in D1 | Points to D6 |

---

## 2. Title, abstract, keywords

- **Title (A, decided):** the energy-accounting / break-even title from MASTER_PLAN §1. Remove "Carbon-Aware" and "Sustainable".
- **Keywords:** remove "Carbon-Aware Computing" and "Green Carbon Score". Use: LLM inference energy; prompt compression; break-even analysis; rebound effect; output-length control; engineering decision-making.
- **Abstract (about 200–250 words, EMJ format to check):**
  1. Problem: prompt interventions are sold as energy savers, but their own cost and their effect on output length are rarely counted.
  2. Method: accounting model with a prefill/decode split, measured on GPU board energy (NVML, A100) with a validated idle protocol; two local models; two workloads; a preregistered factorial study.
  3. Findings, each with one number:
     - output length, not prompt length, drives energy (E1 c_d/c_p ratio ≈ 27–34);
     - compression does not pay below its break-even length (compression significant in 1 of 34 cells; FT rewriter never pays; LLMLingua-2 predicted L* 3,254–8,302 tokens on llama and 434–501 on mistral);
     - output control saves 14–40% on SQuAD within the accuracy guard;
     - the model predicts held-out savings (R² 0.994/0.996, sign right in 92%).
  4. Implication: a decision procedure for engineering managers.
  - Leave out the 99% self-consistency figure (R1.8) and any carbon number (R1.9).

---

## 3. New manuscript structure, with sources

Source keys: **M** = MASTER_PLAN.md, **S0** = STEP0_REPORT, **E1–E4** = reports, **LR** = LEGACY_REANALYSIS_REPORT, **old §x** = R2 manuscript.

| New section | Content | Built from | Answers |
|---|---|---|---|
| **1 Introduction** (no subheadings) | Problem in engineering-management terms; gap; research question; three contributions, each tied to a literature strand (C1 theory, C2 regime map, C3 managerial); paper map | old §1 trimmed; M §1–2 | R3 (round 3), Round-2 R3.1 and R3.3, R1.1 |
| **2 Background and theory** | | | |
| 2.1 Prompt compression and output control | Merge old §2.1, §2.2 and §2.4 into one non-repeating review (LLMLingua family, Selective-Context, rewriting, length control, Brevity 2025, Johnson 2026) | old §2 | Round-2 R3.2, R1.6 |
| 2.2 Energy accounting of inference | Prefill vs decode, measurement boundaries (board / host / process), why process-time × idle power is not energy | old §2.3; S0 | R1.10, R2.2 |
| 2.3 Break-even and rebound model | E_req formula, compressor cost E_rw(L), L*, N*, rebound R; links to engineering-economy break-even and the Jevons/Khazzoom rebound literature | M §3 | R3 theory contribution, R1.5 |
| 2.4 Hypotheses H1–H6 | As preregistered | M §4, preregistration.md | |
| **3 Method** | | | |
| 3.1 Interventions | I1 filler removal, I2 FT rewriter, I3 LLMLingua-2, I4 output control, I5 (harmful arm, reported); **disclosure paragraph on the deployed prototype and its constraint engine** | E3 §2–3, E4 §1 | R2.3, R2.6 |
| 3.2 Workloads and length ladder | SQuAD (A) and GSM8K (B) ladders, sizes, item selection | E4 §1 | R1.5, R1.6, R2.4 |
| 3.3 Measurement protocol | NVML board energy, A100-PCIE-40GB, driver/Ollama versions, model digests, settled + interpolated idle, nonce prefixes, ≥ 5 requests and ≥ 3 s per block, 25% retest | S0, E1 §5, E4 §1 | R1.10, R2.2, R2.6 |
| 3.4 Experiments and statistics | E1–E4/E6 in one table; preregistration with SHA-256; item/prompt-cluster bootstrap, McNemar exact, Wilcoxon, Holm, ICC; −5 pp accuracy guard | M §5, E4 §1 | R1.3, R2.2 |
| **4 Results** | | | |
| 4.1 Meter validation and boundary audit | Step 0 passes; the old energies were time × idle power (9.7–10.8 W), so they are withdrawn | S0, LR | R2.2, R1.10 |
| 4.2 H1 coefficients | c_p, c_d, c_x per model; decode is about 30× prefill per token | E1 §3.1–3.2 | R1.4 (context) |
| 4.3 H2 token proxy vs GCS | GCS withdrawn; tokens explain energy; n = 300 | E2 + LR §3 | R1.2, R1.3, R2.1 |
| 4.4 H3 rewriter generalisation | Source re-split, leakage, guard, human audit; why 26.93% ≠ 13.30% | E3 §4 | R1.7, R2.6, R2.3 |
| 4.5 H4/H5 factorial: break-even and output control | Regime map (Fig 1), rebound decomposition (Fig 2), guard table, trade-off (Fig 4) | E4 §2–4 | R1.4, R1.5, R1.6, R2.4 |
| 4.6 H6 prediction and decision rule | Held-out prediction (Fig 3); E6 result | E4 §4–5 | C3 |
| **5 Discussion** | | | |
| 5.1 Theoretical implications | What the break-even + rebound model adds to prompt-compression and Green-AI work | | R3 theory |
| 5.2 Implications for engineering managers | Decision procedure (flow or table); measurement checklist (what to log, which meter, idle settling) | M §2 C3 | EMJ fit |
| 5.3 Relation to prior work | Agree/disagree with Johnson 2026, Brevity 2025, TokenPowerBench | | R1.1 |
| 5.4 Limitations | One GPU type, small quantised models, ladder stops near 2,000 tokens (llama L* is predicted, not observed), board-only boundary, subset sizes, single host | E4 §5, LR | R1.5, R2.4 |
| **6 Conclusion** | One paragraph, no new numbers | | |
| **Appendices** | A prompt examples before/after (constraint engine visible); B rewriter-choice table; C ablation (old Table 5.3 without the "Uniform Weights" framing); D boundary audit of earlier runs (old pilot, Tables 5.9/5.13/5.14, energies withdrawn); E old accuracy and McNemar; F HumanEval harness diagnosis; G carbon footnote table at 50/400/800 g CO₂/kWh; H claims ledger summary | | R1.8, R1.9, R2.4, R2.5 |

### What happens to each part of the R2 manuscript

| Old part | Fate | Reason |
|---|---|---|
| §1.1–1.3 subheadings | Removed; text merged into one narrative | Round-2 R3.1 (claimed done last time but not done) |
| §1.3 Contributions (restated results) | Rewritten as C1–C3, each naming the literature strand it advances | Round-2 R3.3 and Round-3 R3 |
| §2.2 / §2.4 | Merged into new 2.1 | Round-2 R3.2 |
| §3 CAPEF framework, complexity analysis, GCS formula | Dropped from the main text; the prototype is described in 3.1 and Appendix A; GCS is only tested (H2) | R1.1, R1.2 |
| Exp 1 (GCS validation, 40 pairs) | Replaced by E2 (n = 300) + LR re-analysis in Appendix | R1.3 |
| Exp 3 (rewriter quality) | Appendix B/C; main text uses E3 | R1.7, R2.6 |
| Exp 4 (downstream, 30 constructed prompts) | Replaced by E3 tiers and E4 | R1.4, R2.3 |
| Exp 5 (ablation) | Appendix C | |
| Exp 6 / public pilot, Tables 5.9, 5.13, 5.14 | Appendix D as a boundary audit; energies withdrawn | R2.2, R2.4 |
| §7.1 "GCS had a higher correlation than token count" | Deleted; replaced by the corrected statement (tokens ≥ GCS; Williams p = 0.171, correct Steiger p = 0.173; old Z = 2.14 came from a code bug) | R2.1, R1.3 |
| Carbon numbers in the text and abstract | Removed; footnote table only | R1.9 |
| 99% self-consistency claim | Removed from the abstract; footnote | R1.8 |
| "Uniform Weights" row (Table 5.3) | Appendix only, relabelled | Round-2 R1 C8 |

---

## 4. Tables and figures (main text)

| No. | Content | Source file |
|---|---|---|
| Table 1 | Contributions × literature strand × evidence | M §2 |
| Table 2 | Interventions, what each changes, compressor cost | E3, E4 |
| Table 3 | Measurement protocol checklist (hardware, versions, digests, idle, block rules) | S0, E4 |
| Table 4 | Experiments E1–E6: question, n, design, hypothesis | M §5 |
| Table 5 | E1 coefficients with CIs | `runs_gpu/e1/e1_coefficients.csv` |
| Table 6 | H2: tokens vs GCS, correlations with CIs and the dependent-correlation tests | E2, LR §3 |
| Table 7 | H3: rewriter transfer and guard | E3 §4.2–4.3 |
| Table 8 | E4 per-cell net saving, Δaccuracy and guard verdict (compact; full table in the supplement) | `e4_cells.csv`, `e4_guard.csv` |
| Table 9 | Break-even L* predicted vs observed | `e4_breakeven.csv` |
| Table 10 | Decision procedure for managers | E4 §5, `e4_e6.csv` |
| Fig 1 | Regime map | `figures/fig1_regime_map.pdf` |
| Fig 2 | Rebound decomposition | `figures/fig2_rebound_decomposition.pdf` |
| Fig 3 | H6 held-out prediction | `figures/fig3_h6_prediction.pdf` |
| Fig 4 | Energy–accuracy trade-off | `figures/fig4_tradeoff.pdf` |
| (new) Fig 0 | Accounting model diagram: prompt → compressor → prefill → decode, with where each term lives | to draw |

---

## 5. Response letter plan

### 5.1 Layout

1. Opening paragraph to the editor and reviewers: what was restructured and why, in one paragraph.
2. **Summary of major changes** (8–10 bullets) and **three corrections** (§6).
3. Round-3 comments, point by point. For each: the comment quoted in full → our response → the change (quoted manuscript text with page:line) → evidence (table/figure). When we disagree, say why, politely, with data.
4. **Table A: Round-2 comments revisited.** Every Round-2 comment (R1 C1–C8, R2 C1–C5b, R3 C1–C3), with what was claimed last time, whether it was actually done, and where it is now. This directly answers Reviewer 3.
5. Closing.

### 5.2 Round-3 comment map

| Comment | What we do | Where in the manuscript | Evidence | Status of the evidence |
|---|---|---|---|---|
| R1.1 Title, not carbon-aware | New title; "carbon" and "sustainable" removed from title, abstract, keywords, contributions | Title, Abstract, §1 | — | Writing only |
| R1.2 Withdraw GCS | GCS withdrawn as a contribution; tested only as H2 | §4.3, App. C | E2, LR | Complete |
| R1.3 Williams/Steiger, Spearman, n = 40 | Report r(tokens, GCS) = 0.756/0.879; Williams p = 0.171, correct Steiger p = 0.173; disclose the bug (old Z = 2.14); cluster bootstrap Δρ; n = 300 in E2 | §4.3, Table 6, App. | LR §3, E2 | Complete |
| R1.4 Filler stripping in the abstract | I1 tested in E4; the abstract reports the best intervention per regime; explain the old result (only 5/30 prompts changed) | Abstract, §4.5 | E4 | Complete |
| R1.5 Long-prompt regime | Length ladder up to about 2,000 tokens; L* predicted and observed for mistral; for llama, predicted only | §4.5, Table 9, §5.4 | E4 | Complete, with a limitation |
| R1.6 Baselines out of design range | LLMLingua-2 tested where it is designed to work; old LongLLMLingua/Selective-Context rows labelled out of range | §2.1, §4.5, App. | E4 | Complete, with a limitation (no rerun of those two) |
| R1.7 Source re-split | Source-level split; leakage check; transfer | §4.4, Table 7 | E3 | Complete |
| R1.8 99% self-consistency | Removed from the abstract; footnote with the definition | Abstract, footnote | — | Writing only |
| R1.9 Carbon is rescaled energy | Energy only in the text; carbon range at 50/400/800 g/kWh in App. G | App. G | to compute (trivial) | Writing + small table |
| R1.10 Idle, CPU-only, repeats, intervals | GPU board meter, Step 0, idle protocol, ≥ 5 requests per block, ICC 0.984/0.990, bootstrap CIs | §3.3, §4.1, Table 3 | S0, E4 | Complete |
| R2.1 §7.1 reversal; "ordering signal" | Section rewritten; the ordering signal is attributed to tokens | §4.3, §5.1 | LR | Writing only |
| R2.2 Energy = time × idle power | Agreed and confirmed (9.7–10.8 W); old energies withdrawn; new meter | §4.1, App. D | S0, LR | Complete |
| R2.3 CAPEF lengthened prompts | Yes: constraint engine disclosed; examples; E3 tiers; reconcile caps | §3.1, App. A | E3 | Complete |
| R2.4 Public pilot issues | Mistral accuracy reported with energy; HumanEval harness fault disclosed and dropped; both llama3.2 copies; run order and load stated | App. D, App. F | LR | Complete |
| R2.5 20 prompts × 2 backends | Within-backend and cluster re-analysis; E2 independent | App., §4.3 | LR, E2 | Complete |
| R2.6 26.93% vs 13.30%; δ; similarity; Windows vs Mac | Ranking + definition explanation; δ = 0.50 on the named lexical measure; **check Table 5.7's 0.880 measure and the Windows/Mac Ollama versions** | §4.4, App. B | E3 §3, §4.4 | **Two checks left (§7, step 1)** |
| R2.7 Editorial; outdated numbers | Full rewrite; claims ledger; checker script; one human read of every section | Whole paper | D7 | Writing + script |
| R3 Round 2 not answered; theory contribution | Table A (all Round-2 comments) + C1 states the theory contribution and the literature it advances | Letter Table A, §1, §2.3, §5.1 | — | Writing only |

### 5.3 Table A draft content (Round-2 comments)

| Round-2 comment | Claimed last time | Actually in R2 manuscript? | Now |
|---|---|---|---|
| R1 C1 integration only | "integrated workflow" | Weak | C1–C3; theory model is the contribution |
| R1 C2 GCS weak | "heuristic indicator" | Partly; §7.1 contradicted it | GCS withdrawn (R1.2) |
| R1 C3 CIs / dependent-correlation tests | "clarified" | **No CIs added** | Bootstrap CIs + correct tests (R1.3) |
| R1 C4 token counts, prefill/decode, overhead | Table 5.10 | Yes, but on a wrong energy boundary | E1 coefficients + E4 decomposition (Fig 2) |
| R1 C5 overlap contradiction | Corrected | Partly | Source re-split E3 (R1.7) |
| R1 C6 30 constructed examples | GSM8K/HumanEval subsets | Yes, with the HumanEval fault | SQuAD/GSM8K ladders, n = 784 + 196 per model |
| R1 C7 measurement boundary | "clarified" | Text only | Step 0 + new meter (R1.10) |
| R1 C8 ablation inconsistencies | Corrected | Yes | App. C |
| R2 C1 acknowledgement | — | — | Thank |
| R2 C2 CIs missing | "clarified" | **No** | Table 6 |
| R2 C3 editorial | Revised | Partly | Full rewrite (R2.7) |
| R2 C4 scope limits (CPU, small n) | Acknowledged | Text only | GPU meter, larger n; remaining limits in §5.4 |
| R2 C5a backend/model names | Named | Yes | Kept + model digests |
| R2 C5b source split | Future work | No | Done now (E3) |
| R3 C1 intro subheadings | "Removed" | **No: §1.1–1.3 remain** | Removed; admit the miss |
| R3 C2 §2.2/§2.4 redundancy | "Consolidated" | **No** | Merged into one section |
| R3 C3 contributions vs literature | "Revised" | Restated results | C1–C3 × strand (Table 1) |

---

## 6. Corrections to state openly (letter + manuscript)

1. **Undisclosed constraint engine.** The deployed prototype added constraint text, which explains why prompts got longer (R2.3).
2. **Process-mode energy.** Old energy values were process time × idle power, not measured energy. They are withdrawn (R2.2).
3. **HumanEval harness fault.** The pilot harness was wrong, so the HumanEval results are dropped (R2.4).
4. **Steiger code bug.** The old Z = 2.14, p = 0.032 came from a coding error. The correct test gives p = 0.173 (R1.3).
5. **§7.1 reversal.** The text contradicted the results (R2.1).
6. **Round-2 R3.1/R3.2 claimed but not implemented.** Apologise once and show the change.

---

## 7. Work order

| Step | Task | Output | Done when |
|---|---|---|---|
| 1 | Close the R2.6 checks: (a) which similarity measure gives Table 5.7's 0.880; (b) Windows vs Mac Ollama versions from old logs | Note in LR §4 | Both answered, or stated as "not logged" |
| 2 | Carbon footnote table (50/400/800 g/kWh) from E4 energies | `outputs/carbon_range.csv` | Numbers in the ledger |
| 3 | Verify every new reference (Brevity 2025 arXiv 2506.08686; Johnson 2026 arXiv 2603.23527/23528; TokenPowerBench arXiv 2512.03024; one rebound classic; one engineering-economy break-even text) and recheck the old [1]–[49] | Reference list | Each opened and checked; no unverified citation |
| 4 | Check the EMJ author guidelines: word limit, abstract format, structured abstract?, managerial-implications requirement, blind review, reference style | Notes in this file | Recorded |
| 5 | Claims ledger + checker script | D7 | Script passes on the draft |
| 6 | Write the manuscript in this order: §3 Method → §4 Results → §2 Theory → §5 Discussion → §1 Intro → Abstract → Appendices | D1 draft | Ledger passes; every hypothesis reported |
| 7 | Self-review against every reviewer comment; build the PDF and record page:line | Checklist | Every row in §5.2 and Table A has page:line |
| 8 | Response letter + cover letter | D3, D4 | Every quoted passage matches the PDF |
| 9 | Coloured-changes version + restructure note | D2 | — |
| 10 | Round-3 reproducibility bundle + data availability statement | D6, D8 | Bundle hash recorded; rebuild of figures from the bundle succeeds |
| 11 | Co-author read; your final read | — | Sign-off |
| 12 | Git commit of `paper1_round3/` (only with your approval) | commit | — |

Rough effort: steps 1–5 take about 1 day; step 6 takes 3–4 days; steps 7–10 take 2 days. With your reads that is about 7–8 working days, well before 9 Jan.

---

## 8. Decisions needed from you before writing starts

1. **Output format:** .docx for the manuscript, letter and cover letter (recommended: EMJ/ScholarOne takes Word, and the old files are .docx).
2. **CAPEF name:** retire it from the title and contributions and mention it once as "the earlier prototype (CAPEF)" (recommended), or drop it entirely.
3. **Authors:** same author list and order as R2?
4. **Old R2 .docx as the template:** should I reuse its styles (fonts, heading levels, reference style)? If so, which file is the submitted R2 version?
5. **Git:** commit `experiments/paper1_round3/` now, before writing starts? (It is all untracked.)
