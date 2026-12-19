"""Build the point-by-point response inside the existing response-sheet .docx (same layout and fonts).

Reads   experiments/paper1_round3/backup_R2_submitted/Response_Sheet.R1.docx
Writes  paper2/Response_Sheet.R1.docx
Section, table and figure numbers refer to the revised manuscript built by build_manuscript.py.
"""
from __future__ import annotations

import sys
from pathlib import Path

import docx

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import content  # noqa: E402
import mtools  # noqa: E402

ROOT = HERE.parents[2]
SRC = HERE.parent / "backup_R2_submitted" / "Response_Sheet.R1.docx"
DST = ROOT / "papers" / "paper1_prompt_compression_energy" / "Paper1_Response_to_Reviewers.docx"
WIDTH = 10224  # US Letter, 0.7 in margins


def set_text(par, text):
    runs = par.runs
    for r in runs[1:]:
        r._r.getparent().remove(r._r)
    runs[0].text = text


def block(D, label, comment, response, reference):
    D.lead(f"{label}:", comment)
    D.lead("Response:", response)
    D.lead("Reference:", reference)
    D.p("")


def build():
    d = docx.Document(str(SRC))
    P = d.paragraphs
    assert P[0].text.startswith("RESPONSE")
    set_text(P[0], "RESPONSE SHEET.R2")
    set_text(P[1], content.TITLE)
    body = d.element.body
    start = list(body).index(P[2]._p)
    for el in list(body)[start:]:
        if not el.tag.endswith("}sectPr"):
            body.remove(el)
    D = mtools.Doc(d, color=None)
    D.resolve = lambda t: t  # no citations in the letter

    D.p("Manuscript 261354938.R2, Engineering Management Journal", align="center")
    D.p("")
    D.p("Dear Editor and Reviewers,")
    D.p("We thank the editor and the three reviewers for a third careful reading. Reviewer 1 asked us to carry our "
        "disclosures into the framing of the paper and to test the long-prompt regime. Reviewer 2 showed that our "
        "downstream energy values were elapsed time multiplied by idle power, that the pipeline had lengthened the "
        "prompts it was meant to shorten, and that several statistics were wrong. Reviewer 3 pointed out that changes "
        "promised in our previous response had not reached the manuscript and that the contributions restated results. "
        "We agree with all three reviewers.")
    D.p("Rather than revise the previous text again, we rebuilt the study around the question the reviewers' comments "
        "point to: when does changing a prompt actually reduce inference energy? We validated a hardware energy meter "
        "on a GPU, re-measured everything, rebuilt the rewriter with a source-level split, preregistered a factorial "
        "experiment that includes long prompts, and rewrote the paper from a new outline. Because almost all of the "
        "text is new, the revised manuscript shows all new and changed text in blue, as the decision letter allows; "
        "unchanged front matter is in black. Section, table and figure numbers below refer to the revised manuscript.")
    D.p("Summary of major changes", bold=True, before=240)
    for i, t in enumerate([
        "New title and framing: \"When Does Prompt Compression Save Inference Energy? A Break-Even Model and Measurement "
        "Study of Input Compression and Output Control on Locally Served Language Models\". The CAPEF name, the Green "
        "Carbon Score as a contribution, and the carbon framing are removed; the paper reports energy only.",
        "A theoretical model (Section 2.3): an energy-accounting model with a closed-form break-even prompt length, a "
        "reuse threshold and a rebound ratio, with predictions stated before the experiment, and six hypotheses "
        "(Table 2).",
        "A validated meter (Sections 3.2, 4.1): all energy is now measured with the GPU board's hardware energy counter "
        "on one NVIDIA A100, after a validation step; all earlier energy values are withdrawn.",
        "New experiments: coefficient calibration (E1), 300 natural prompts for the score question (E2), a rewriter "
        "rebuild with source-level split and human audit (E3), a preregistered factorial study of five interventions "
        "on SQuAD contexts of 150–2,000 tokens and GSM8K with 0–16 worked examples (E4, 7,168 measured blocks), and a "
        "held-out test of a decision rule (E6).",
        "Contributions rewritten against named literature strands (Introduction, Table 1), and a new managerial section "
        "with a decision procedure and a measurement checklist (Section 5.2, Tables 15–16). A study overview figure "
        "(Figure 1) shows the pipeline from prompt to decision and the experiment that tests each stage.",
        "All earlier experiments re-analysed and corrected in Appendices A and D, so that every reviewer question about "
        "them is answered with numbers.",
        "A reproducibility bundle with item sets, raw measurements, analysis outputs, scripts and the preregistration "
        "with SHA-256 hashes (Data Availability Statement).",
    ], 1):
        D.item(f"{i}.", t)
    D.p("Corrections we state openly", bold=True, before=240)
    for i, t in enumerate([
        "The deployed prototype contained a rule-based output-constraint engine, enabled by default, that appended "
        "sentences such as \"Respond in at most 60 words. Be direct; no preamble. No fluff.\". Earlier versions did not "
        "describe it. It explains the lengthened prompts (Reviewer 2, comment 3) and the Mistral GSM8K accuracy drop "
        "(comment 4). Section 3.1 and Appendix A now describe it.",
        "The earlier energy values were recorded with CodeCarbon in process mode, which measured the Python client and "
        "not the Ollama server; they equal elapsed time multiplied by about 10 W. They are withdrawn (Reviewer 2, "
        "comment 2).",
        "Our earlier Steiger test contained a coding error; the correct value is p = 0.173, in agreement with Williams's "
        "test (Reviewer 1, comment 3; Reviewer 2, comment 5).",
        "The earlier HumanEval harness was faulty and scored correct fenced solutions as failures; HumanEval is dropped "
        "(Reviewer 2, comment 4).",
        "Section 7.1 of the previous version contradicted Section 5.2; that section no longer exists and the new text is "
        "consistent (Reviewer 2, comment 1).",
        "Our previous response sheet stated that the introduction subheadings had been removed and that Sections 2.2 and "
        "2.4 had been consolidated, but the submitted manuscript did not contain these changes. We apologise; both are "
        "now done (Reviewer 3).",
    ], 1):
        D.item(f"({i})", t)
    D.p("")

    # ---------------- Reviewer 1 ----------------
    D.p("Reviewer 1", bold=True)
    block(D, "General Comment",
          "The disclosures have not been carried into the framing: the title, the framework name, the abstract's order and "
          "the contribution list still present as achievements things the paper's own tables refute; the work required "
          "is reframing plus one experiment.",
          "We agree, and we thank the reviewer for a precise diagnosis. The framing is now built on what the data show. "
          "The title, abstract and contributions no longer present the pipeline or the score as achievements; the score "
          "is reported as a tested and rejected hypothesis, and the pipeline appears only as the earlier prototype whose "
          "problems shaped the new design (Section 3.1). We also ran the experiment the reviewer asked for (comment 5), "
          "within a preregistered study with a validated meter.",
          "Title; Abstract; Section 1; Section 3.1.")
    block(D, "Comment 1",
          "The title promises sustainable inference while the score did not reach significance and the framework "
          "increased downstream energy; \"carbon-aware\" has a settled meaning (adapting to grid carbon intensity) that "
          "the framework does not meet. Please retitle to reflect the finding.",
          "Agreed on both points. The new title is \"When Does Prompt Compression Save Inference Energy? A Break-Even "
          "Model and Measurement Study of Input Compression and Output Control on Locally Served Language Models\". It "
          "follows the form the reviewer suggested (a question, then the study type) and names the break-even model, "
          "which is the paper's theoretical contribution; we did not use the suggested wording verbatim because the study "
          "now evaluates five interventions rather than one pipeline. \"Carbon-aware\" and \"sustainable inference\" are "
          "removed from the title, abstract, keywords and text. Section 2.2 now defines carbon-aware computing in its "
          "literature sense and states that this study does not do it: \"In the literature, 'carbon-aware' computing "
          "means adapting when or where work runs to that varying intensity. The present study does not do this. It "
          "reports energy only…\"",
          "Title; Abstract; Keywords; Section 2.2.")
    block(D, "Comment 2",
          "Table 5.3 is a monotone ladder in which every weight removed improves the correlation, and uniform weights "
          "recover token count exactly; GCS should be withdrawn as a contribution and the finding reported.",
          "We agree and have done this. The score is removed from the abstract's claims, the contributions and the "
          "framework diagram (the diagram itself is removed), and is reported as a tested hypothesis (H2). We state the "
          "reviewer's point explicitly: \"With uniform weights the score is token count times a constant, so its "
          "Spearman correlation equals that of token count by construction.\" We also re-tested the question on 300 "
          "natural prompts with the new GPU meter (E2). Output tokens explain 99.9% of the variance in inference energy, "
          "the score 6–8%, and prompt style and task add ΔR² ≤ 0.0001 once output length is known. Refitting the weights "
          "on half of the old prompts lost to plain token count in 90% of 1,000 prompt splits. We report this, as the "
          "reviewer suggests, as a finding that closes off a plausible design direction: hand-assigned prompt-style and "
          "task weights carry no usable information about energy.",
          "Section 4.3; Tables 7 and 8; Appendix D.2 (Table D1); Section 5.1, third paragraph.")
    block(D, "Comment 3",
          "The Williams (p = 0.171) and Steiger (p = 0.032) tests should agree; report r(token count, GCS) and recheck. "
          "Both assume Pearson correlations, so the bootstrap should be primary. The analysis rests on 40 pairs; extend to "
          "a few hundred or state that it is underpowered.",
          "Thank you; all three points were correct. (i) r(token count, GCS) = 0.756 (Spearman) and 0.879 (Pearson). On "
          "rechecking, our Steiger function used the determinant of the correlation matrix in place of Steiger's "
          "covariance term, which inflated Z. The correct values are Steiger Z = 1.36, p = 0.173; Williams t = 1.39, "
          "p = 0.171; Meng–Rosenthal–Rubin Z = 1.36, p = 0.174. They now agree. (ii) The bootstrap is primary. Because the "
          "40 rows are 20 prompts measured under two backends (Reviewer 2, comment 5), it now resamples prompts: "
          "ρ(tokens) − ρ(score) = 0.143 (95% CI 0.014–0.293). The parametric tests are reported only in the appendix. "
          "(iii) The question was re-tested on 300 prompts with a validated GPU meter (E2), with bootstrap CIs for every "
          "correlation and ΔR²; the result is unambiguous (comment 2). The old 40-row analysis is labelled a small-sample "
          "re-analysis, and its energies are in any case process-mode values (Reviewer 2, comment 2).",
          "Section 4.3, last paragraph; Table 7; Appendix D.2, Table D1.")
    block(D, "Comment 4",
          "In Table 5.9 simple filler stripping used less energy than CAPEF on all three models; this is the most "
          "actionable result and should be in the abstract and the decision matrix.",
          "We agree that the comparison must be reported prominently, and the abstract now reports filler removal. The "
          "re-analysis also explains the earlier ordering. Filler stripping changed only 5 of the 30 prompts (73.2 to "
          "70.2 characters on average), whereas the prototype lengthened 26 of 30 prompts by 84% because its constraint "
          "engine appended text (Appendix A, Table A1), and the energies themselves were elapsed time × a constant "
          "(Reviewer 2, comment 2). The earlier table therefore showed that doing almost nothing beat a pipeline that "
          "added text. In the new study filler removal is intervention I1, measured on the GPU: it was accuracy-neutral "
          "everywhere, changed 2% of SQuAD and 28% of GSM8K prompts, and saved under 3% in every cell. The abstract now "
          "reads: \"a fine-tuned rewriter never paid, and filler removal saved under 3%. Output-length instructions saved "
          "14–40% on SQuAD and 4–35% on GSM8K…\". The old decision matrix is replaced by a held-out evaluation of a "
          "decision rule (Table 14) and a decision procedure (Table 15).",
          "Abstract; Section 4.5 (paragraph on Table 13); Tables 13–15; Appendices A and E.")
    block(D, "Comment 5",
          "Prompts of about 50 tokens are the wrong regime for compression; run on long prompts (RAG contexts of "
          "1,000–4,000 tokens or 8–16 demonstrations) to find whether compression pays above some length.",
          "Done, and the result gives the applicability boundary the reviewer anticipated. E4 places every question at "
          "four context lengths, 150, 500, 1,000 and 2,000 tokens of SQuAD paragraphs, and every GSM8K problem with 0, 2, "
          "8 and 16 worked examples (up to about 2,250 tokens). Before the experiment, the break-even model predicted "
          "from separately measured coefficients where each compressor could pay. The results: LLMLingua-2 pays on "
          "Mistral at 2,000 tokens (12.6 J, 9% per request), but with a 15-point accuracy loss. For Llama the predicted "
          "break-even lengths (3,254 and 8,302 tokens) lie beyond the tested range, and no saving appeared. The rebuilt "
          "rewriter never pays at any length, because its energy per input token exceeds what a removed token saves. "
          "Induced longer answers (rebound) push the observed break-even beyond the prediction. The negative result for "
          "the generative rewriter is therefore stronger, because it holds where compression is supposed to work, and "
          "the token-classifier compressor has a measurable threshold that depends on the model. Two notes. First, we "
          "could not run the old pipeline unchanged on long prompts: its 128-token input limit truncates them (65% of a "
          "corpus of long prompts were cut off), so the earlier rewriter appears only at the shortest level (I5) and the "
          "rebuilt rewriter (512-token input) at all levels. Second, our ladder ends near 2,000 tokens rather than 4,000, "
          "so Llama's break-even lengths are predicted rather than observed; Section 5.3 states this.",
          "Sections 2.3, 3.4, 4.5; Tables 11 and 12; Figures 2 and 3; Section 5.3.")
    block(D, "Comment 6",
          "LongLLMLingua and Selective-Context were tested outside their design range; tune them or state that the "
          "results are not a method comparison.",
          "We agree. The earlier LongLLMLingua and Selective-Context results are withdrawn and described as outside "
          "their design range: \"LongLLMLingua and Selective-Context were applied to 50-token prompts, far outside their "
          "design range… so those results are not a comparison of methods and are withdrawn.\" In the new study the "
          "compression family is represented by LLMLingua-2, applied in its design regime, to long contexts and "
          "demonstration blocks, with its standard model and rate fixed in the preregistration before any run, not tuned "
          "afterwards. We did not re-run the two other methods; Section 5.3 lists this as a limitation.",
          "Section 3.3, Table 4; Section 4.5; Appendix D.6; Section 5.3.")
    block(D, "Comment 7",
          "The split was by synthetic pair, not source prompt; re-split by source and report both numbers.",
          "Done. We first quantified the problem: 99.7% of the old test targets also appeared as training targets. "
          "Re-splitting the old data by base prompt and retraining changed exact match only from 0.90 to 0.88, because "
          "the ten filler templates are shared across splits, so stripping them reproduces the targets; the old metric "
          "measured template removal. We therefore rebuilt the training data from 20,008 human-written prompts (Dolly-15k "
          "and OpenAssistant), grouped near-duplicates and split by group, with no group crossing splits, and evaluated "
          "old and new rewriters on prompts neither saw. Table 9 reports both numbers: the old rewriter reduced tokens by "
          "about 27% on prompts like its training data but by 5.4% on held-out natural prompts, and left 71% of them "
          "unchanged; the earlier 13.30% and 16.35% figures are upper bounds measured on in-distribution prompts.",
          "Section 3.3 (last paragraph); Section 4.4; Table 9; Appendix C.")
    block(D, "Comment 8",
          "The 99% figure is the self-consistency of the paper's own classifier; remove it from the abstract or relabel "
          "it.",
          "Removed from the abstract and from the results. Appendix D.6 describes it once, as the reviewer suggests: "
          "\"The earlier 99% figure was the agreement of the prototype's own task classifier before and after rewriting, "
          "that is task-category self-consistency, not a measure of meaning, and it is no longer reported.\" Meaning "
          "preservation is now assessed by a two-rater blinded human audit (Table 10) and by task accuracy (Table 13).",
          "Abstract; Appendix D.6; Tables 10 and 13.")
    block(D, "Comment 9",
          "Carbon is a linear rescaling of energy; remove the duplicated row and either add a sensitivity analysis or "
          "report energy only.",
          "We report energy only. The duplicated carbon row is removed (Appendix D.2 notes it was a rescaling), carbon is "
          "removed from the title and score, and Appendix F gives a simple sensitivity conversion at 50, 400 and "
          "800 g CO₂e per kWh, noting that the conversion is linear and changes no comparison.",
          "Section 2.2, last paragraph; Appendix F, Table F1.")
    block(D, "Comment 10",
          "The idle baseline is as large as the signal; all measurement is CPU-based with CodeCarbon estimates, limited "
          "repetition and no intervals; the model-dependence conclusion is not supported.",
          "All of these points are addressed by new measurements. Energy is now read from the GPU board's hardware energy "
          "counter, validated before any experiment: requests draw 5–7 times the loaded idle power, a duty-cycle ladder "
          "rises monotonically, and the counter agrees with integrated power samples within 1.1%. Each measurement block "
          "has a warm-up and at least five back-to-back requests and 3 s (coefficient of variation 0.04 at five repeats, "
          "against 0.27 for one request), idle power is measured repeatedly and subtracted, and 25% of items were "
          "measured twice (ICC 0.98–0.99). Net energy per request is 18–290 J, far above the noise. Every comparison has a "
          "95% bootstrap CI. The earlier \"model- and workload-dependent\" conclusion from the 70-item pilot is withdrawn "
          "with its energies. Conclusions are stated as specific to a GPU host, and the board-only boundary is stated.",
          "Sections 3.2 and 4.1; Table 3; Appendix D.1; Section 5.3.")

    # ---------------- Reviewer 2 ----------------
    D.p("Reviewer 2", bold=True)
    block(D, "General Comment",
          "The revision adds the requested statistics, backend names, overlap analysis and McNemar tests; the new data "
          "raise further issues.",
          "Thank you. The issues raised were correct and led us to re-measure and re-analyse the study. Each is answered "
          "below.",
          "Revised manuscript throughout.")
    block(D, "Comment 1",
          "Section 7.1 reverses the GCS result; credit for \"a measurable ordering signal\" belongs to the token term.",
          "Agreed. The old Section 7.1 no longer exists, and every statement about the score now says the same thing: "
          "token count tracks energy at least as well as the score, and the score's weights add no information. On the "
          "ordering signal, we now attribute it as the reviewer says. In the earlier data it came entirely from the "
          "token term (ρ = −0.03 without it). In the new E2 data the score ranks inference energy slightly better than "
          "raw input tokens only because its high-weight styles happen to produce long answers, which Section 4.3 "
          "explains: \"The heuristic score ranks energy slightly better than raw input tokens, because its high-weight "
          "styles happen to produce long answers, but it explains only 6–8% of the variance.\"",
          "Sections 4.3 and 5.1.")
    block(D, "Comment 2",
          "The downstream energy values look like elapsed time multiplied by idle power; state the CodeCarbon power "
          "source and tracking mode, report average power, and re-measure or relabel; Figure 5.2 mixes boundaries.",
          "Confirmed, and we thank the reviewer for finding it. CodeCarbon ran in process mode on both machines, power "
          "came from its CPU-load estimate, and the Ollama server process was not measured. Average power implied by every "
          "downstream value is 9.7–10.8 W, the idle rate. In the score experiment the local-LLM backend averaged 8.5 W, "
          "below idle, against 13.9 W for in-process FLAN-T5, so Figure 5.2 did mix two boundaries. We chose to "
          "re-measure rather than relabel. All earlier energy values (Tables 5.5, 5.9, 5.13, 5.14 and the break-even "
          "estimate) are withdrawn, and every new value comes from the GPU board counter after a validation step. "
          "Appendix D.1 documents the earlier problem, and the measurement checklist (Table 16) states the lesson for "
          "practitioners.",
          "Section 3.1, item (2); Section 3.2; Table 3; Appendix D.1; Table 16.")
    block(D, "Comment 3",
          "CAPEF lengthened the downstream prompts (35–74%); report cl100k_base counts for the 30 prompts, example pairs "
          "and confirm the pipeline adds no text, GSM8K and HumanEval counts and handling of prompts over 128 tokens, and "
          "reconcile \"no restriction\" with num_predict = 64 and report cap-hit rates.",
          "Confirmed: the pipeline does add text of its own, through the output-constraint engine that earlier versions "
          "did not describe (correction 1). (a) cl100k_base counts for the 30 prompts: original 18.2, filler stripping "
          "17.6, LLMLingua-2 9.9, prototype 33.5 tokens (+84%); the prototype lengthened 26 of 30 (Table A1). (b) Example "
          "pairs are in Table A3, and the added sentences with their frequencies in Table A2; every one of the 30 "
          "prototype prompts contains at least one added sentence. (c) GSM8K: 56.7 tokens original, 73.1 prototype, all "
          "50 longer. HumanEval: 118.9 and 118.0; 11 of 20 prompts exceeded the 128-token limit, and the pipeline did not "
          "rewrite any HumanEval prompt, it only stripped 1–3 whitespace characters (Appendix D.3). (d) The \"no "
          "restriction\" sentence was wrong: the cap was 64 tokens in the 30-prompt evaluation and 256 in the pilot; "
          "4–13% of original answers, 17–26% of prototype answers and 37–43% of LLMLingua-2 answers hit the 64-token cap, "
          "and 10–32% of original GSM8K answers hit the 256-token cap. The earlier claim that Experiment 6 showed shorter "
          "prompts need not save energy is withdrawn, since those prompts were longer; shortening is now tested properly "
          "in E4, where caps are stated (64 and 384) and cap-hit rates recorded.",
          "Section 3.1, item (1); Appendix A, Tables A1–A3; Appendix D.3.")
    block(D, "Comment 4",
          "Public-benchmark pilot: report Mistral's energy and accuracy together with McNemar tests; check HumanEval for "
          "harness faults; report GSM8K cap-hit rates; report both llama3.2 runs; state run order and whether model "
          "loading fell inside measurements.",
          "All done (Appendix D.3). (a) Mistral's lower energy came with GSM8K accuracy falling from 0.42 to 0.22, exact "
          "McNemar p = 0.031 (14 vs 4 discordant pairs), because the appended 60-word limit cut its mean output from 204 to "
          "64 tokens; Llama 3.2 went from 0.64 to 0.70 (p = 0.61) and Llama 2 from 0.08 to 0.10 (p = 1.0). In the new "
          "study accuracy is reported with every energy result, including the abstract and the decision-rule table. "
          "(b) The harness was faulty, as the reviewer suspected: it cut the reply at the first function definition and "
          "so discarded the fenced function the chat models return. Rescored, pass rates are 0.65/0.70 (Llama 3.2, "
          "original/prototype), 0.30/0.45 (Mistral, in line with its published pass@1) and 0.10/0.10 (Llama 2), with no "
          "significant differences. Because the prototype changed HumanEval prompts only by whitespace, HumanEval is "
          "dropped. (c) The 256-token cap cut off 10%, 32% and 10% of original GSM8K answers. (d) The two Llama 3.2 runs "
          "gave identical outputs and accuracy (0.70 on GSM8K in both); only their timing differed (mean HumanEval "
          "latency 440 s vs 38 s, a sign of host contention). (e) For each model all original prompts ran as one batch, "
          "then all prototype prompts, with no warm-up, so model loading fell inside the original condition. E4 avoids "
          "all of these: random order within items, a warm-up before every block, and a prompt-cache guard.",
          "Appendix D.3; Section 3.2; Table 3.")
    block(D, "Comment 5",
          "Statistics in Section 5.2: resample by prompt, split by prompt and report within-backend correlations; report "
          "r(token, GCS) and recheck Williams and Steiger with the bootstrap primary; report the refitted weights and "
          "explain why ρ on Half B stayed at 0.371; the \"Uniform Weights\" row duplicates token count.",
          "All done (Appendix D.2, Table D1). Prompt-clustered bootstrap: ρ(tokens) 0.453 (0.236–0.622), ρ(score) 0.311 "
          "(0.056–0.533), difference 0.143 (0.014–0.293). Within backends, token count beats the score in both: FLAN-T5 "
          "0.79 vs 0.57, local LLM 0.60 vs 0.34. r(tokens, score) = 0.756; the Steiger error and corrected tests are as "
          "in our reply to Reviewer 1, comment 3. The refit is now split by prompt (10 to fit, 10 held out, and 1,000 "
          "random splits): held-out ρ was 0.377 for token count, 0.148 for published weights and 0.208 for refitted "
          "weights at seed 42, and the refit beat token count in only 9.7% of splits. Example refitted weights are "
          "reported (zero-shot 1.0 → 0.7, reasoning 1.6 → 0.9, summarisation 1.1 → 1.4). ρ on Half B stayed at 0.371 for "
          "two reasons: the earlier halves were split by row, so ten prompts were in both, and the earlier \"refit\" "
          "searched one global scale per weight family, which cannot change a Spearman correlation. The Uniform Weights "
          "row is removed, with the reason stated.",
          "Section 4.3, last paragraph; Appendix D.2, Table D1.")
    block(D, "Comment 6",
          "Explain 26.93% (Experiment 3) vs 13.30% (Experiment 4); state δ and the similarity measure it applies to, and "
          "which measure Table 5.7 reports (0.880 vs 0.943); did model versions or quantisation differ between Windows "
          "and macOS?",
          "(a) From the logged outputs on the same 200 prompts: FLAN-T5's top beam cut 26.93% (mean per prompt), the "
          "deployed pipeline 16.35% per prompt, which is 13.30% of pooled tokens. The two percentages also use different "
          "definitions. The gap came from candidate ranking: in 96 of 200 prompts the pipeline chose a longer candidate "
          "than the top beam, because the ranking weighted lexical similarity to the original at 0.35. (b) δ = 0.50 "
          "applied to the pipeline's lexical ranking score (the maximum of 0.65 × SequenceMatcher + 0.35 × Jaccard, "
          "0.92 × content-word coverage of the original, and 0.6 × coverage of the candidate). Table 5.7's 0.880 is that "
          "lexical score; Table 5.5's 0.943 is cosine similarity of all-MiniLM-L6-v2 embeddings. They are on different "
          "scales and not comparable. Every candidate exceeded δ, which is why removing the floor changed nothing. (c) The "
          "earlier runs used \":latest\" tags without logging digests or quantisation, and on the GPU host we observed the "
          "same tag resolving to a newer build than our pinned copy. We therefore cannot attribute the Windows–macOS "
          "difference and say so. The new study pins both models by digest on a single host.",
          "Appendix D.4 and D.5; Section 3.2.")
    block(D, "Comment 7",
          "Editorial errors look like the output of a paraphrasing tool (pages 5–7, 19–22, 33–36); outdated table and "
          "section numbers; caption mismatches; prompt styles were compared only in Experiment 1; the FLAN-T5 trade-off "
          "came from Experiment 3; the FLAN-T5 paper documents no measurement procedure.",
          "We accept this. The manuscript was rewritten from a new outline rather than edited, so the pages the reviewer "
          "names no longer exist in their old form. Every number in the data tables is now generated by script directly "
          "from the result files, and the numbers in the text were checked against those files. Captions and cross-"
          "references were checked against the final table and figure numbers. The specific misstatements are gone: "
          "prompt styles are now compared in one place (E2, Table 8), the rewriter's results come from one experiment (E3, "
          "Tables 9–10), and FLAN-T5 is cited only as a model, not for a measurement procedure.",
          "Revised manuscript throughout.")

    # ---------------- Reviewer 3 ----------------
    D.p("Reviewer 3", bold=True)
    block(D, "Comment",
          "The authors have not responded to the comments raised in the second round of review. In addition, the stated "
          "research contributions merely restate the results and findings of the study, without demonstrating "
          "substantive contributions to relevant theories.",
          "We accept this criticism fully. Our previous response sheet said that the introduction subheadings had been "
          "removed and that Sections 2.2 and 2.4 had been consolidated, but the submitted manuscript did not contain these "
          "changes. We apologise. In this revision: (i) the Introduction is continuous text with no subheadings; (ii) the "
          "former Sections 2.1, 2.2 and 2.4 are merged into one non-repeating review (Section 2.1), and the research gap "
          "is stated once, at its end; (iii) the contributions are rewritten. Each contribution now names the literature "
          "strand it addresses, the belief or practice in that strand, what this study adds, and the evidence (Introduction "
          "and Table 1). The theoretical contribution is an energy-accounting model of prompt interventions with a "
          "closed-form break-even prompt length and a rebound ratio (Section 2.3). It connects the prompt-compression "
          "literature to break-even analysis in engineering economy and to the rebound effect in energy economics, and "
          "its predictions were stated before the experiment and tested (H4 and H6; Sections 4.5–4.6, 5.1). The table "
          "below lists every second-round comment, what our previous sheet claimed, and where it is addressed now.",
          "Section 1 and Table 1; Section 2; Section 5.1; Table A below.")
    D.caption_table("Table A. Second-round comments and where they are addressed in this revision")
    D.table([
        ["Second-round comment", "Previously claimed", "Where addressed now"],
        ["R1-1 Contribution is integration of known techniques", "\"Integrated workflow\"",
         "Contributions C1–C3 tied to literature strands; break-even and rebound model (Section 1, Table 1, Section 2.3)"],
        ["R1-2 GCS justification weak; weights; name", "\"Heuristic indicator\"",
         "Score withdrawn; tested as H2 on 300 prompts (Section 4.3, Tables 7–8)"],
        ["R1-3 CIs and dependent-correlation tests missing", "\"Clarified\" (no CIs were added)",
         "Bootstrap CIs throughout; corrected tests (Table 7, Appendix D.2)"],
        ["R1-4 Token counts, prefill/decode, overhead", "Table 5.10 added (process-mode energy)",
         "Prefill and decode coefficients measured (Table 6); compressor energy charged; decomposition (Figure 3)"],
        ["R1-5 Contradictory overlap statements", "Corrected text", "Source-level re-split and rebuild (Section 4.4, Table 9)"],
        ["R1-6 Only 30 constructed examples", "Pilot GSM8K/HumanEval subsets",
         "SQuAD and GSM8K ladders, 96 + 100 base items × 4 levels × 2 models (Section 3.4)"],
        ["R1-7 Measurement boundary, idle, repeats", "\"Clarified\" in text", "Validated GPU meter and protocol (Sections 3.2, 4.1; Table 3)"],
        ["R1-8 Ablation and Combined Score inconsistencies", "Corrected text",
         "Ablation removed from the main text; earlier figures explained (Appendix D.4)"],
        ["R2-2 CIs missing", "\"Clarified\"", "CIs on every estimate (Tables 6–14)"],
        ["R2-3 Editorial issues", "Revised", "Full rewrite (see Reviewer 2, comment 7)"],
        ["R2-4 Scope: 40 pairs, 30 prompts, CPU only", "Acknowledged", "300 prompts (E2), 7,168 GPU blocks (E4); limits in Section 5.3"],
        ["R2-5a Name the backend and API model", "Named", "Models and versions pinned by digest (Section 3.2)"],
        ["R2-5b Source-level split", "Future work", "Done (Section 4.4)"],
        ["R3-1 Remove introduction subheadings", "\"Removed\" (not done)", "Done: no subheadings (Section 1)"],
        ["R3-2 Merge redundant Sections 2.2 and 2.4", "\"Consolidated\" (not done)", "Done: one review section (Section 2.1)"],
        ["R3-3 Contributions should advance literature strands", "Revised (restated results)",
         "Rewritten by strand with the theory contribution (Section 1, Table 1)"],
    ], size=18, widths=[3400, 2600, 4224])
    D.p("We thank the reviewers again. Their comments led to a different and, we believe, more useful paper.")
    D.p("Yours sincerely,")
    D.p("Kapil Kumar, on behalf of all authors")
    d.save(str(DST))
    print(f"wrote {DST}")


if __name__ == "__main__":
    build()
