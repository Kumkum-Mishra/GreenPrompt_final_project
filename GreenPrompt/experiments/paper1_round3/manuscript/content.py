"""Text of the revised manuscript (R3). Numbers in data tables come from data_tables.py;
numbers quoted in the prose come from the experiment reports in docs/ (claims ledger: docs/CLAIMS_LEDGER.md)."""
from pathlib import Path

import data_tables as T

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "figures"

TITLE = ("When Does Prompt Compression Save Inference Energy? A Break-Even Model and Measurement Study "
         "of Input Compression and Output Control on Locally Served Language Models")

DATA_AVAILABILITY = ("The item sets, raw energy blocks, per-request logs, analysis outputs, the frozen preregistration "
                     "with SHA-256 hashes of all scripts, and the scripts that produce every table and figure are "
                     "provided as a supplementary reproducibility bundle and are available from the corresponding "
                     "author. Public datasets used: SQuAD v1.1, GSM8K, Databricks Dolly-15k, OpenAssistant oasst2 and "
                     "awesome-chatgpt-prompts.")


def abstract(D):
    D.p("Abstract:", bold=True)
    D.lead("Background:", "Prompt compression and rewriting are promoted as ways to cut the energy of large language "
           "model (LLM) inference, but evaluations rarely count the compressor's own energy or the change in output "
           "length that a shorter prompt can cause.", before=240)
    D.lead("Objective:", "To determine when a prompt intervention lowers the energy of locally served LLM inference, and "
           "to give engineering managers a rule for adopting one.")
    D.lead("Methods:", "We derive an energy-accounting model with a break-even prompt length, a reuse threshold and a "
           "rebound ratio, calibrate it with a validated GPU energy counter for Llama 3.2 3B and Mistral 7B, and test six "
           "preregistered hypotheses, including a factorial study of five interventions on SQuAD (150–2,000 context "
           "tokens) and GSM8K (0–16 worked examples) with 7,168 measured blocks.")
    D.lead("Results:", "An output token cost as much as 28–37 input tokens, and output length explained 99.9% of energy "
           "variance across 300 natural prompts, against 6–8% for a hand-weighted prompt score, which we withdraw. Input "
           "compression saved energy in 1 of 34 cells (LLMLingua-2 on Mistral at 2,000 tokens, 9%, with a 15-point "
           "accuracy loss), never below the predicted break-even length, and induced longer outputs delayed it further; "
           "a fine-tuned rewriter never paid, and filler removal saved under 3%. Output-length instructions saved 14–40% "
           "on SQuAD and 4–35% on GSM8K but stayed within a 5-point accuracy margin in only one of four model–workload "
           "combinations. The model predicted held-out savings with R² = 0.99, and a decision rule built on it cut "
           "energy by 13.2% at equal accuracy where output control was safe.")
    D.lead("Conclusion:", "For short and medium prompts on local models, inference energy is decided by the output, not "
           "the prompt. Compression should be adopted only above a break-even length measured on the target hardware, "
           "and output control only after an accuracy check.")
    D.lead("Keywords:", "Large language models; Inference energy; Prompt compression; Break-even analysis; Rebound "
           "effect; Output-length control; Engineering decision-making", before=240)


def introduction(D):
    D.h1("1. Introduction")
    D.p("Large language models (LLMs) now sit inside many organisational processes, from customer support to software "
        "development and document analysis [@zhao2023]. A growing share of this use runs on models that organisations "
        "host themselves, for reasons of data protection, cost control and latency. Once a model is deployed, "
        "inference rather than training accounts for most of its energy use over its life, because every request "
        "consumes energy and requests accumulate [@patterson2021; @luccioni2024; @samsi2023]. Engineering managers who "
        "run such services therefore face a practical question: which measures actually reduce the energy of each "
        "request, and under what conditions are they worth adopting?")
    D.p("Prompt-level interventions look like an attractive answer. They need no retraining and no new hardware, and "
        "they can be applied in front of any model. Prompt-compression methods shorten long inputs by deleting "
        "low-information tokens or summarising retrieved context [@jiang2023llmlingua; @jiang2024long; @pan2024; "
        "@li2023selective; @xu2023recomp], and automatic rewriting methods reformulate prompts [@pryzant2023; "
        "@li2025survey; @chang2024]. The implicit argument is simple: fewer input tokens mean less computation and "
        "therefore less energy. Studies in green prompt engineering have measured the energy of different prompt "
        "designs [@canovas2024; @rubei2025; @demartino2025; @caravaca2025; @kumari2026; @mamun2026; @heinbach2025; @gupta2025], and prompt-level indicators of energy have "
        "been proposed, including in our own earlier work [@sathiya2026].")
    D.p("The argument leaves out three things. First, the compressor consumes energy itself, and that cost is paid on "
        "every request unless the compressed prompt is reused. Second, a shorter or reworded prompt can change the "
        "length of the answer, and on current hardware an output token is far more expensive than an input token, "
        "because input tokens are processed in parallel in a single prefill pass while output tokens are generated one "
        "at a time [@patel2024; @niu2025; @wilkins2024]. Third, a compressor that removes part of a short prompt has "
        "little to remove. Recent work confirms parts of this picture: output length dominates the energy of LLM "
        "responses [@poddar2025], and aggressive prompt compression can trigger output expansion that cancels or "
        "reverses the energy saving [@johnson2026a; @johnson2026b]. What is still missing is a way for a manager to "
        "decide in advance, for a given compressor, model and workload, whether an intervention will pay for itself "
        "once its own energy, its reuse and its effect on output length are counted, together with evidence that such "
        "a prediction holds.")
    D.p("This paper asks: when does changing a prompt reduce the end-to-end energy of locally served LLM inference, "
        "once the compressor's own energy and the induced change in output length are counted, and does input "
        "compression or output control matter more? We treat a prompt intervention as an engineering investment with a "
        "fixed cost per call and a return per request. This framing lets us borrow two established tools: break-even "
        "analysis from engineering economy [@sullivan2019], and the rebound effect from energy economics, in which an "
        "efficiency gain is partly taken back by increased consumption elsewhere [@khazzoom1980; @greening2000]. We "
        "calibrate the resulting model on a GPU with a validated hardware energy counter and test its predictions in a "
        "preregistered factorial study.")
    D.p("The study makes three contributions, each addressed to a specific strand of literature (Table 1). First, to "
        "the prompt-compression literature, which evaluates compressors by compression ratio, task accuracy and "
        "latency, we contribute an energy-accounting model that turns these quantities into an adoption decision. The "
        "model yields a closed-form break-even prompt length, a reuse threshold and a rebound ratio. It shows that "
        "whether a compressor can ever pay at a single use depends on one inequality, between the target model's "
        "prefill energy per removed token and the compressor's energy per input token. This moves the evaluation of "
        "compression from token ratios to a falsifiable cost condition, and it predicts the ordering of break-even "
        "lengths across models before any test. Second, to the Green-AI and green prompt engineering literature, which "
        "has measured the energy of prompt styles and proposed prompt-level energy indicators, we contribute "
        "preregistered evidence that a prompt's own features carry almost no information about inference energy once "
        "output length is known, and that a shorter prompt can raise energy through a rebound in output length. This "
        "explains why input-based indicators fail, including the score proposed in our own earlier work, and it "
        "directs attention to the output side. Third, to engineering management practice on energy-efficiency "
        "investment and technology adoption [@watson2010; @sullivan2019], we contribute a decision procedure and a "
        "measurement checklist. The procedure calibrates three coefficients on the target hardware, computes the "
        "break-even length and reuse threshold, and applies compression only above them and output control only after "
        "an accuracy check; we evaluate it on held-out items against \"always\" and \"never\" policies. The checklist "
        "shows how a common software-meter configuration silently turns energy into elapsed time.")
    D.caption_table("Table 1. Contributions, the literature strand each addresses, and the evidence")
    D.table([
        ["Contribution", "Literature strand", "Current practice or belief", "What this study adds", "Evidence"],
        ["C1. Break-even and rebound model of prompt interventions", "Prompt compression [@jiang2023llmlingua; "
         "@pan2024; @li2023selective]; engineering economy and rebound [@sullivan2019; @greening2000]",
         "Compressors are judged by token ratio, accuracy and latency; compressor energy and output change are rarely "
         "counted", "Closed-form break-even length L^{*}, reuse threshold N^{*} and rebound ratio R, with predictions "
         "fixed before testing", "Section 2.3; H4, H6 (Sections 4.5, 4.6)"],
        ["C2. Regime map and the failure of input-based indicators", "Green AI and green prompt engineering "
         "[@schwartz2020; @rubei2025; @demartino2025; @sathiya2026]", "Prompt features or prompt length are used as "
         "indicators of energy", "Output length explains 99.9% of energy variance; prompt style matters only through "
         "the answer it induces; a shorter prompt can raise energy", "H1, H2, H4, H5 (Sections 4.2, 4.3, 4.5)"],
        ["C3. Decision procedure and measurement checklist", "Engineering management of energy efficiency and "
         "technology adoption [@watson2010; @sullivan2019]", "Adopt an optimisation if it shortens prompts; measure "
         "with software estimators", "A held-out-tested rule for when to compress or constrain output, and a checklist "
         "of measurement boundaries", "H6, E6 (Section 4.6); Section 5.2"],
    ], size=18, widths=[1700, 1950, 1900, 2350, 1846])
    D.p("The rest of the paper is organised as follows. Section 2 reviews related work and develops the model and "
        "hypotheses. Section 3 describes the method, including what changed from the earlier prototype that this study "
        "grew out of. Section 4 reports the results, Section 5 discusses their implications for theory and for "
        "engineering managers, and Section 6 concludes. Figure 1 gives an overview of the study as a pipeline: a prompt "
        "passes through an intervention to a locally served model, its energy is metered, the break-even model turns "
        "the measurements into thresholds, and a decision rule chooses the intervention for each prompt.")
    D.figure(str(FIG / "fig0_overview.png"), 6.5)
    D.caption_fig("Figure 1. Study overview. Each stage is tested by the experiment shown below it: Step 0 validates the "
                  "meter, E1 calibrates the model, E2 tests prompt features, E3 rebuilds the rewriter, E4 tests the "
                  "interventions and E6 tests the decision rule.")


def background(D):
    D.h1("2. Background and Theoretical Model")
    D.h2("2.1 Prompt Compression, Rewriting and Output Control")
    D.p("Prompt engineering covers the design of instructions, examples and reasoning formats that steer an LLM without "
        "changing its weights [@sahoo2024; @schulhoff2024; @chen2023; @liu2026]. Some formats lengthen prompts on "
        "purpose, such as few-shot demonstrations [@brown2020], or lengthen answers on purpose, such as chain-of-thought "
        "and ReAct reasoning [@wei2022; @kojima2022; @yao2023]. Automatic prompt optimisation searches for better "
        "prompts with respect to task accuracy [@pryzant2023; @li2025survey], and efficiency-oriented methods aim to "
        "reduce the cost of a prompt while keeping its effect [@chang2024].")
    D.p("Prompt compression is the most direct efficiency method. LLMLingua uses a small language model to drop "
        "low-information tokens [@jiang2023llmlingua]; LongLLMLingua adapts this to long, question-dependent contexts "
        "[@jiang2024long]; Selective-Context removes content with low self-information [@li2023selective]; LLMLingua-2 "
        "recasts compression as token classification with a small encoder trained on distilled data [@pan2024]; and "
        "RECOMP compresses retrieved documents into short summaries for retrieval-augmented generation [@xu2023recomp]. "
        "Generative rewriting with a fine-tuned sequence-to-sequence model such as FLAN-T5 [@raffel2020; @chung2024] is "
        "another option. These methods were designed for long inputs, typically retrieval contexts or demonstration "
        "blocks of thousands of tokens, and they are evaluated mainly by compression ratio, task accuracy and latency. "
        "Energy is rarely measured, and the compressor's own cost is often left out.")
    D.p("Output control works on the other side of the request. Instructions that ask for a short answer, or that "
        "constrain the length of reasoning, reduce the number of generated tokens; constrained chain-of-thought can "
        "keep accuracy while shortening reasoning [@nayab2024]. Poddar et al. [@poddar2025] found that LLM responses "
        "are often much longer than needed and that length-targeting prompts cut energy by 25–60% while keeping "
        "response quality. Johnson [@johnson2026a; @johnson2026b] found that aggressive prompt compression can make "
        "models produce longer outputs, raising energy by up to 2,140% for one provider, and that output-length control "
        "gave more consistent energy–quality trade-offs than compression. These studies establish that output length "
        "matters. None of them provides a decision model that includes the compressor's own energy and reuse, and none "
        "compares input compression and output control head to head on the same items across a controlled range of "
        "prompt lengths on metered hardware. That is the gap this study addresses.")
    D.h2("2.2 Energy of LLM Inference and Measurement Boundaries")
    D.p("The Green-AI literature has argued for reporting the energy and carbon cost of machine learning alongside its "
        "accuracy [@schwartz2020; @strubell2019; @verdecchia2023; @henderson2020]. For inference, benchmarks show that "
        "energy per request depends strongly on model size, hardware and output length [@samsi2023; @luccioni2024; "
        "@caravaca2025; @niu2025]. Inference has two phases: prefill, which processes all input tokens in parallel and "
        "builds the key–value cache, and decode, which generates output tokens one at a time [@patel2024; @kwon2023]. "
        "Prefill is compute-bound and fast per token; decode is memory-bound and slow per token. Workload-based energy "
        "models that separate the two phases fit measured GPU energy well [@wilkins2024], and TokenPowerBench "
        "attributes energy to the two phases directly [@niu2025].")
    D.p("How energy is measured matters as much as what is measured. Software estimators such as CodeCarbon "
        "[@codecarbon] read hardware counters where they are available and otherwise estimate power from processor "
        "load and rated power. In process mode they attribute energy to the tracked process only. When an LLM runs in "
        "a separate server process, as it does with Ollama [@ollama], a process-mode tracker on the client records the "
        "client waiting for the server, so the reported energy is elapsed time multiplied by an estimated power. "
        "Hardware counters, such as the cumulative energy counter that NVIDIA GPUs expose through NVML [@nvml], measure "
        "the board directly but exclude the host CPU, memory and power supply. Any energy figure therefore needs a "
        "stated boundary.")
    D.p("Carbon emissions equal energy multiplied by the carbon intensity of the electricity used, which varies by "
        "more than an order of magnitude between grids and over the day within one grid [@dodge2022]. In the "
        "literature, \"carbon-aware\" computing means adapting when or where work runs to that varying intensity "
        "[@radovanovic2023]. The present study does not do this. It reports energy only and, for readers who need "
        "emissions, gives a conversion over a range of grid intensities in Appendix F.")
    D.h2("2.3 An Energy-Accounting and Break-Even Model for Prompt Interventions")
    D.p("Consider one request to a target model with T_{in} input tokens and T_{out} output tokens, counted with the "
        "target model's own tokenizer. We model its net energy, that is the energy above the idle draw of the loaded "
        "model, as")
    v, mr, sub, frac = D.v, D.mr, D.sub, D.frac
    D.eq(v("E", "req") + mr(" = ") + v("e", "0") + mr(" + ") + v("c", "p") + v("T", "in") + mr(" + ") + v("c", "d")
         + v("T", "out") + mr(" + ") + v("c", "x") + v("T", "in") + v("T", "out"), "1")
    D.p("where e_{0} is a fixed overhead per request, c_{p} is the energy per prefill (input) token, c_{d} is the "
        "energy per decode (output) token, and the interaction c_{x} captures the growth of decode cost with context "
        "length, because each new token attends to the whole cache. Net energy is obtained from measured gross energy "
        "as")
    D.eq(v("E", "net") + mr(" = ") + v("E", "gross") + mr(" − ") + v("P", "idle") + mr(" · ") + mr("t"), "2")
    D.p("where P_{idle} is the power of the idle GPU with the model loaded and t is the duration of the measurement "
        "window.")
    D.p("An intervention k (for example a compressor or an output instruction) changes the prompt that reaches the "
        "target model, and it may itself consume energy C_{k} per call. If the transformed prompt is used N times, the "
        "net saving per request relative to the original prompt (I0) is")
    D.eq(v("S", "k") + mr(" = ") + v("E", "0") + mr(" − ") + v("E", "k") + mr(" − ") + frac(v("C", "k"), mr("N")), "3")
    D.p("The intervention pays if S_{k} > 0. Substituting Equation (1), the saving has three parts: a prompt-side "
        "saving from fewer input tokens, a change in output-side energy if the answer becomes longer or shorter, and "
        "the compressor's own energy. We model the compressor's energy as a linear function of the length L of the "
        "segment it processes:")
    D.eq(v("C", "k") + mr("(L) = ") + v("a", "k") + mr(" + ") + v("b", "k") + mr("L"), "4")
    D.p("where a_{k} is a fixed cost per call and b_{k} a cost per input token. Suppose the compressor removes a "
        "fraction r of the L tokens and the output length does not change. Each removed token then saves "
        "κ = c_{p} + c_{x}T_{out}, and the intervention pays at a single use (N = 1) when κrL > a + bL. Solving for L "
        "gives the break-even segment length")
    D.eq(sub(mr("L"), mr("*", plain=True)) + mr(" = ") + frac(mr("a"), mr("κr − b")) + mr(",   defined only if κr > b"),
         "5")
    D.p("Equation (5) is the central theoretical statement. It says that a compressor can pay at a single use only if "
        "the target model's energy saved per removed token exceeds the compressor's energy per input token. If κr ≤ b, "
        "no prompt is long enough. In engineering-economy terms, a is a fixed cost, κr − b is the margin per unit, and "
        "L^{*} is the break-even volume [@sullivan2019]. When a compressed prompt is reused, for example a system prompt "
        "or a fixed document, the compressor's cost is spread over N uses, and the reuse threshold is")
    D.eq(sub(mr("N"), mr("*", plain=True)) + mr(" = ") + frac(v("C", "k"), mr("κ|Δ") + v("T", "in") + mr("| − ")
                                                               + v("c", "d") + mr("Δ") + v("T", "out")), "6")
    D.p("where ΔT denotes the change in tokens caused by the intervention (negative when tokens are removed). Finally, "
        "a shorter prompt may induce a longer answer. By analogy with the direct rebound effect in energy economics, in "
        "which part of an efficiency gain is consumed by increased use [@khazzoom1980; @greening2000], we define the "
        "rebound ratio for interventions that shorten the input as")
    D.eq(mr("R = ") + frac(v("c", "d") + mr("Δ") + v("T", "out"), v("c", "p") + mr("|Δ") + v("T", "in") + mr("|")), "7")
    D.p("R is the share of the prompt-side saving that is taken back by output growth. R ≥ 1 means the output growth "
        "cancels the whole prompt-side saving, before the compressor's cost is even counted.")
    D.p("The model makes four predictions that can be tested before any intervention is run. (i) A generative rewriter, "
        "which reads and writes text with a sequence model and therefore has a large b, may never pay, whereas an "
        "encoder that only classifies tokens, with a small b, can. (ii) Break-even lengths are shorter for larger "
        "target models, because their c_{p} is larger. (iii) Longer outputs lower the break-even length through the "
        "interaction term. (iv) Any induced growth in output raises the break-even length, and because c_{d} is many "
        "times c_{p}, a small output change can outweigh a large input change.")
    D.h2("2.4 Hypotheses")
    D.p("Table 2 lists the six hypotheses. H4 to H6 and the decision-rule evaluation were preregistered with fixed tests "
        "and criteria before the main experiment was run (Section 3.5). H1 to H3 were stated in the study plan before "
        "their experiments.")
    D.caption_table("Table 2. Hypotheses and tests")
    D.table([
        ["", "Hypothesis", "Test", "Experiment"],
        ["H1", "On a GPU host, an output token costs more energy than an input token (c_{d} > c_{p}) for every model, by a "
               "large factor", "Coefficients of Equation (1) with block-bootstrap CIs", "E1"],
        ["H2", "Hand-assigned prompt-style and task weights add no explained variance in inference energy beyond token "
               "counts; output length does", "Nested regressions, ΔR² with item-bootstrap CIs; Spearman ρ", "E2"],
        ["H3", "A fine-tuned rewriter's token reduction falls from prompts like its training data to held-out and "
               "external prompts", "Paired token change and lengthening rate by test tier; human audit", "E3"],
        ["H4", "Input compression saves net energy only above the predicted break-even length L^{*}, and L^{*} is "
               "shorter for the larger model", "Saving with 95% CI per length level; observed versus predicted L^{*}", "E4"],
        ["H5", "Output control reduces energy at every level of the output-heavy workload; its accuracy effect is "
               "reported either way", "Paired energy difference per level; exact McNemar", "E4"],
        ["H6", "The accounting model predicts per-item savings on held-out items", "Fit on a calibration half, predict "
               "the test half: R² > 0 and correct sign in more than half of items", "E4"],
    ], size=18, widths=[500, 4100, 3646, 1500])


def method(D):
    D.h1("3. Method")
    D.h2("3.1 Origin of the Study and Changes from the Earlier Prototype")
    D.p("This study grew out of an earlier prototype pipeline that combined a prompt classifier, a heuristic "
        "sustainability score built from token count and hand-assigned prompt-type and task-type weights, and a "
        "fine-tuned FLAN-T5 Small rewriter with candidate ranking. Re-examining that prototype and its logs showed four "
        "problems, which shaped the present design and are reported here so that readers can judge the earlier results "
        "for themselves (details in Appendices A and D).")
    D.item("(1)", "The deployed prototype contained a rule-based output-constraint engine, enabled by default, that "
           "appended instructions such as \"Respond in at most 60 words. Be direct; no preamble. No fluff.\" to prompts. "
           "Earlier descriptions of the pipeline did not mention it. It explains why the prototype lengthened 26 of 30 "
           "short evaluation prompts (from 18.2 to 33.5 tokens on average) and all 50 GSM8K prompts, and why Mistral's "
           "GSM8K accuracy fell from 0.42 to 0.22 when its reasoning was cut to about 60 words.")
    D.item("(2)", "The earlier energy values were recorded with CodeCarbon in process mode on CPU-only laptops. The "
           "tracker recorded the client process, not the separate Ollama server, so every downstream energy value equals "
           "elapsed time multiplied by about 10 W (9.7–10.8 W in all 12 model–method cells, the machine's idle rate). "
           "These values are withdrawn.")
    D.item("(3)", "The rewriter's training data were 1,031 base prompts each wrapped in ten filler templates, split by "
           "synthetic pair rather than by source prompt; 99.7% of test targets also appeared as training targets.")
    D.item("(4)", "The heuristic score's correlation with energy came entirely from its token-count term, and its "
           "dependent-correlation test contained a coding error (Appendix D).")
    D.p("The present study therefore treats the score as a hypothesis to be tested (H2), rebuilds the rewriter with a "
        "source-level split (H3), turns the constraint engine into an explicit, task-matched output-control "
        "intervention (I4), keeps the prototype rewriter only as a comparison arm (I5), and replaces the meter with a "
        "validated hardware counter. The prototype's name and the score are no longer proposed as contributions.")
    D.h2("3.2 Platform and Energy Measurement")
    D.p("All energy results come from one rented NVIDIA A100-PCIE-40GB GPU with a 250 W power limit, driver "
        "615.78.08, on an AMD EPYC 7F52 host, running in an unprivileged container. The target models were served with "
        "Ollama 0.40.22 [@ollama]: Llama 3.2 3B [@grattafiori2024] and Mistral 7B Instruct v0.3 with 4-bit q4_0 "
        "weights [@jiang2023mistral], pinned by model digest. Decoding used temperature 0, seed 42 and a context window "
        "of 16,384 tokens. Energy was read from the GPU's cumulative NVML energy counter [@nvml] at the start and end of "
        "each measurement window. Table 3 summarises the protocol.")
    D.p("Before any experiment, a validation step (Step 0) checked that the counter sees the model's work. Power during "
        "requests was 5–7 times the loaded idle power; a duty-cycle ladder rose monotonically from 36 W at idle to "
        "235 W at full load; the counter agreed with integrated 50 ms power samples within 1.1%; and the "
        "coefficient of variation of energy per request fell from 0.27 for a single request to 0.04 for five "
        "back-to-back repeats and 0.02 for ten. A preregistered matrix-size ladder did not rise monotonically, because "
        "the card reached its 250 W cap from the second size upwards; we report this and replaced the ladder with the "
        "duty-cycle test. Step 0 was repeated on three cards of the same type; per-output-token energy varied by about "
        "±5% between cards, so all final results come from a single card, and coefficients are described as specific "
        "to that card and host. The first idle window after activity reads 1–4 W high while the card cools, so it is "
        "always discarded.")
    D.caption_table("Table 3. Platform and measurement protocol")
    D.table([
        ["Item", "Setting"],
        ["GPU and host", "NVIDIA A100-PCIE-40GB, 250 W limit, driver 615.78.08; AMD EPYC 7F52 host; one instance for all "
                         "final experiments"],
        ["Serving", "Ollama 0.40.22; context 16,384 tokens; temperature 0; seed 42; models pinned by digest"],
        ["Meter", "NVML cumulative board energy counter, read at window start and end; 50 ms power sampler as a "
                  "cross-check"],
        ["Boundary", "GPU board only (GPU, its memory and on-board power delivery); host CPU, DRAM, power-supply losses "
                     "and cooling excluded"],
        ["Measurement block", "One unmeasured warm-up, then back-to-back requests until at least 5 requests and 3 s; "
                              "energy divided by the number of requests"],
        ["Prompt cache", "Each request starts with a unique random identifier, so the server cannot reuse cached "
                         "prefill"],
        ["Idle and net energy", "Loaded idle measured in 20 s windows at session start and end and every 100 items "
                                "(first window discarded), interpolated in time; net = gross − idle power × duration"],
        ["Order and repeatability", "Items and conditions in random order; 25% of items measured twice for test–retest "
                                    "reliability"],
        ["Compressor energy", "Measured separately on the same GPU, per distinct input, with the same block rule; "
                              "rule-based filler removal runs on the CPU and is charged zero GPU energy"],
    ], size=18, widths=[2200, 7546])
    D.h2("3.3 Interventions")
    D.p("Table 4 lists the interventions. Each was applied to the part of the prompt it is designed for, and an "
        "intervention that left the prompt unchanged reused the original prompt's measurement, while its compressor "
        "energy was still charged.")
    D.caption_table("Table 4. Interventions")
    D.table([
        ["Code", "Intervention", "Segment changed", "Compressor energy"],
        ["I0", "Original prompt", "–", "none"],
        ["I1", "Rule-based filler removal (regular expressions that delete politeness and filler phrases)", "question",
         "CPU only, not charged"],
        ["I2", "FT-Rewriter: FLAN-T5 Small fine-tuned on 9,448 distilled pairs, beam search 5, with a guard that sends "
               "the original unless the rewrite is shorter and keeps every number, code span, URL and quotation",
         "question", "measured"],
        ["I3", "LLMLingua-2 (xlm-roberta-large, MeetingBank), rate 0.5, newline and question mark kept [@pan2024]",
         "context (SQuAD) or demonstrations (GSM8K)", "measured"],
        ["I4", "Output control. SQuAD: \"Answer with the shortest span from the context only.\" GSM8K: \"Solve the math "
               "word problem briefly, in as few steps as possible.\"", "instruction", "none"],
        ["I5", "Earlier prototype rewriter (128-token input, 96-token output, deployed decoding); output used only if "
               "not longer", "whole prompt, shortest level only", "measured"],
    ], size=18, widths=[600, 4900, 2400, 1846])
    D.p("The FT-Rewriter was rebuilt for this study. Its training prompts are 20,008 human-written instructions from "
        "Databricks Dolly-15k [@conover2023] and the English first turns of OpenAssistant oasst2 [@kopf2023], grouped "
        "into 19,622 near-duplicate groups (cosine similarity ≥ 0.92 with all-mpnet-base-v2 [@reimers2019]) and split "
        "80/10/10 by group, so that no group crosses splits. Target rewrites were produced by a different model family, "
        "Qwen2.5-14B-Instruct with 4-bit AWQ weights [@qwen2024; @lin2024awq] served with vLLM [@kwon2023], instructed "
        "to remove only filler and to keep every requirement, number, name, format request, code span and quotation. "
        "Pairs were kept only if the target was not longer, kept every number and verbatim span, and had cosine "
        "similarity ≥ 0.80 with the source, giving 9,448 training pairs from 9,341 groups (sequence-level "
        "distillation [@kim2016]). FLAN-T5 Small and Base students were trained with early stopping on validation loss "
        "[@chung2024; @wolf2020]. The choice between them was made by a rule fixed in advance: the student with the "
        "larger mean single-use saving on 80 calibration prompts. Small won (−7.0 J against −24.6 J), because Base "
        "costs 3.6 times as much per call.")
    D.h2("3.4 Workloads")
    D.p("Two workloads represent the input-heavy and output-heavy ends of practical use. Workload A (input-heavy) uses "
        "SQuAD v1.1 development questions [@rajpurkar2016] whose gold paragraph has 100–150 tokens, at most two per "
        "article. Because the development set has 48 articles, this rule yields 96 base questions. Each question "
        "appears at four context lengths, 150, 500, 1,000 and 2,000 tokens, built by adding distractor paragraphs from "
        "other articles (within 5% of the level) with the gold paragraph at a random position. Outputs were capped at 64 "
        "tokens, and an answer counted as correct if a normalised gold answer appeared in it. Workload B (output-heavy) "
        "uses 100 GSM8K test problems [@cobbe2021], each with k = 0, 2, 8 or 16 worked examples from the training set "
        "(nested, about 0, 280, 1,140 and 2,250 tokens), outputs capped at 384 tokens and scored by the final number. "
        "The prompt templates are given in Appendix B. The scoring rule for workload A was changed from exact match to "
        "answer containment after a three-item harness test, before any measured run, because exact match scored "
        "correct full-sentence answers as wrong and would have credited output control with accuracy gains that were "
        "only a change of format.")
    D.h2("3.5 Experiments, Preregistration and Statistics")
    D.p("Table 5 summarises the experiments. E1 calibrates Equations (1) and (4). E2 tests whether prompt features "
        "predict energy. E3 rebuilds and evaluates the rewriter. E4 is the factorial study, and E6 evaluates the "
        "decision rule on its held-out half. (The label E5 in our study plan denoted the break-even and rebound "
        "analysis, which is reported with E4.) The E4 design, item sets, interventions, outcomes, tests and decision "
        "criteria were frozen in a preregistration on 17 December 2026 at 08:10 UTC, before any E4 run, together with "
        "SHA-256 hashes of every script; all scripts matched these hashes at analysis time, and there were no "
        "deviations from the preregistered analysis. The one difference from the planned sample size, 96 instead of "
        "100 SQuAD base questions, follows from the frozen two-per-article rule.")
    D.caption_table("Table 5. Experiments")
    D.table([
        ["Exp.", "Question", "Design", "Size"],
        ["E1", "Energy per input token, per output token and per compressor call", "Grid of input length (50–8,000 "
               "tokens) × output cap (1–512) × 3 filler texts; compressors on 80 real prompts (FT-Rewriter) and 21 texts "
               "(LLMLingua-2)", "105 blocks per model"],
        ["E2", "Do prompt style, task and a hand-weighted score predict energy?", "300 prompts stratified by 10 styles "
               "× 10 tasks, sent as written, output cap 256", "600 blocks"],
        ["E3", "Does the rewriter generalise beyond its training data?", "Old and new rewriters on six test tiers; rule "
               "guard; two-rater blinded audit", "5,696 prompts; 97 audited rewrites"],
        ["E4", "When does each intervention pay, and at what accuracy cost?", "2 models × 2 workloads × 4 length levels "
               "× I0–I5; 25% retest", "1,960 item-model passes; 7,168 blocks"],
        ["E6", "Does a decision rule built on the model choose well?", "Preregistered 50/50 split of base items; rule "
               "fitted on the calibration half, evaluated on the test half", "98 of 196 base items in each half"],
    ], size=18, widths=[600, 2900, 4446, 1800])
    D.p("Confidence intervals are 95% intervals from a bootstrap that resamples base items, so that all length levels of "
        "an item stay together (10,000 resamples) [@efron1993]. Paired energy differences are tested with the Wilcoxon "
        "signed-rank test [@wilcoxon1945] and paired accuracy with the exact McNemar test [@mcnemar1947], with Holm "
        "correction within each hypothesis family [@holm1979]. Repeatability is reported as the intraclass correlation "
        "ICC(2,1) [@shrout1979]. An intervention is called accuracy-preserving for a model and workload if the lower "
        "bound of the 95% CI of its paired accuracy change, pooled over levels, is above −5 percentage points.")


def results(D):
    D.h1("4. Results")
    ic = T.icc()
    D.h2("4.1 Measurement Reliability")
    D.p("All 1,960 planned item–model passes of E4 were completed, giving 7,168 measured blocks, with no exclusions. In "
        f"the 25% retest, the intraclass correlation of block energy was {float(ic['llama3.2:latest']['icc_2_1']):.3f} "
        f"for Llama and {float(ic['mistral:7b-instruct-v0.3-q4_0']['icc_2_1']):.3f} for Mistral (716 pairs each), and "
        f"the mean absolute difference between two measurements of the same block was "
        f"{float(ic['llama3.2:latest']['mean_abs_rel_diff'])*100:.1f}% and "
        f"{float(ic['mistral:7b-instruct-v0.3-q4_0']['mean_abs_rel_diff'])*100:.1f}%. Net energy per request ranged "
        "from about 18 J (Llama, 150-token SQuAD prompts) to about 290 J (Mistral, GSM8K with 16 examples), well above "
        "the measurement noise.")
    D.h2("4.2 Energy Coefficients (H1)")
    D.p("Table 6 gives the coefficients of Equation (1). Equation (1) fits the 105 calibration blocks per model with "
        "R² of 0.999 or more. An output token costs 36.5 times as much as an input token on Llama and 28.5 times on "
        "Mistral, with narrow intervals far from 1, so H1 is supported. The interaction is material: at 8,000 tokens "
        "of context the decode cost per token rises by 22% on Llama (0.78 to 0.95 J) and 19% on Mistral (1.17 to "
        "1.38 J), and including it halves the leave-one-text-out error. The larger model costs 1.9 times as much per "
        "input token but only 1.5 times as much per output token.")
    D.caption_table("Table 6. Energy coefficients of Equation (1) with 95% CIs (E1)")
    D.table(T.e1_coefficients(), size=18, widths=[3746, 3000, 3000])
    D.p("The two compressors differ by a factor of about 37 in cost per input token. LLMLingua-2 costs a = 5.9 J per "
        "call plus b = 0.0097 J per input token (it is flat at 5.5–6 J below about 500 tokens) and removes about half "
        "of the tokens it reads. The FT-Rewriter costs b = 0.36 J per input token, because beam search writes a new "
        "sequence, and it removes only about 4% of tokens after the guard. Its energy is driven by the length of its "
        "output: 51.5 J on 171-token role prompts but 1.3–1.8 J on short questions. Inserted into Equation (5), these "
        "values give the predictions that were fixed before E4: the FT-Rewriter can never pay at a single use "
        "(κr − b < 0 for both models), while LLMLingua-2 should pay above about 450 tokens on Mistral and above about "
        "1,300–3,200 tokens on Llama, depending on output length. For the FT-Rewriter, the reuse threshold N^{*} is "
        "about 276 uses on Llama (95% CI 135–526) and 145 on Mistral (70–278).")
    D.h2("4.3 Prompt Features versus Output Length as Predictors of Energy (H2)")
    D.p("E2 sent 300 natural prompts, stratified by style and task, to both models and related their measured energy "
        "to token counts, prompt style and task, and to the heuristic score of the earlier prototype (GCS, input tokens "
        "× style weight × task weight × a constant). Table 7 shows the result. Output tokens alone explain 99.9% of "
        "the variance in energy per request; input tokens explain 0.5–2%. Style and task add explained variance over "
        "input tokens (ΔR² 0.43–0.49), but nothing once output length is known (ΔR² ≤ 0.0001). The heuristic score "
        "ranks energy slightly better than raw input tokens, because its high-weight styles happen to produce long "
        "answers, but it explains only 6–8% of the variance. The second half of H2 is therefore strongly supported. The "
        "first half, as worded, is not: style and task do add explained variance over input tokens. They add nothing "
        "once output length is known, so their apparent effect on energy is an effect of the length of the answer they "
        "induce.")
    D.caption_table("Table 7. Predictors of net energy per request for 300 natural prompts (E2), with 95% CIs")
    D.table(T.e2_predictors(), size=18, widths=[4346, 2700, 2700])
    D.p("Table 8 shows why. Few-shot prompts have about twice the input tokens of zero-shot prompts yet are among the "
        "cheapest to answer, because the examples make answers shorter. Chain-of-thought and tree-of-thought prompts "
        "are no longer than zero-shot prompts but cost 20–40% more, because their answers are longer. A score built on "
        "input tokens points the wrong way for few-shot prompts. Of the token-driven energy across the 300 prompts, "
        "98.7% is decode and 1.3% prefill, and the coefficients from E1, fitted on artificial counting prompts, predict "
        "the energy of these natural prompts with R² = 0.997 (Llama) and 0.999 (Mistral).")
    st = T.e2_by_style()
    order = ["zero-shot", "one-shot", "few-shot", "chain-of-thought", "tree-of-thought", "ReAct", "role-prompting",
             "persona-prompting", "structured-prompt", "Other"]
    idx = {(x["model"], x["style"]): x for x in st}
    trows = [["Style (score weight)", "Llama: input / output tokens", "Llama: J per request",
              "Mistral: input / output tokens", "Mistral: J per request"]]
    for s in order:
        L, Mi = idx[("llama3.2:latest", s)], idx[("mistral:7b-instruct-v0.3-q4_0", s)]
        trows.append([f"{s} ({float(L['w_style']):.2f})", f"{float(L['t_in']):.0f} / {float(L['t_out']):.0f}",
                      f"{float(L['e_net']):.0f}", f"{float(Mi['t_in']):.0f} / {float(Mi['t_out']):.0f}",
                      f"{float(Mi['e_net']):.0f}"])
    D.caption_table("Table 8. Mean tokens and net energy per request by prompt style (E2, 30 prompts per style)")
    D.table(trows, size=18, widths=[2546, 1900, 1500, 2300, 1500])
    D.p("A re-analysis of the earlier 40-row validation data, which measured rewriting rather than inference energy, "
        "points the same way (Appendix D.2). The two predictors were correlated (Spearman r = 0.756). With correctly "
        "computed tests, Williams's test (p = 0.171), Steiger's test (p = 0.173) and the Meng–Rosenthal–Rubin test "
        "(p = 0.174) agree [@williams1959; @steiger1980; @meng1992]; the earlier Steiger value (p = 0.032) came from a "
        "coding error. A bootstrap that resamples prompts rather than rows gives a difference of "
        "ρ(tokens) − ρ(score) = 0.143 (95% CI 0.014–0.293), so token count tracked rewriting energy better than the "
        "score. Refitting the weights on half of the prompts lost to plain token count in 90% of 1,000 random prompt "
        "splits. With uniform weights the score is token count times a constant, so its Spearman correlation equals "
        "that of token count by construction. We conclude that the hand-assigned weights carry no usable information "
        "about energy, and we withdraw the score as a contribution.")
    D.h2("4.4 Generalisation of the Fine-Tuned Rewriter (H3)")
    D.p("The earlier rewriter reported near-perfect agreement with its targets (exact match 0.85), but its training "
        "and test pairs shared the same ten filler templates. Splitting the old data by base prompt barely changed the "
        "result (exact match 0.90 with leakage, 0.88 without), because stripping the shared templates is enough to "
        "reproduce the targets: the old metric measured template removal on synthetic data. Table 9 shows what happens "
        "on prompts that neither model saw. The old rewriter left 71% of held-out natural prompts, 90% of the gold "
        "prompts and 98% of SQuAD questions unchanged; its large reductions on long prompts came from truncation at its "
        "128-token input limit, which cut off the rest of 65% of those prompts. Its reduction fell from 27% on prompts "
        "like its training data to 5% on held-out natural prompts and 0–3% on task prompts, and it lengthened 4% of "
        "held-out prompts, so H3 is supported. The rebuilt rewriter roughly doubles the rate of safe compression on "
        "natural and unseen prompts, and with the guard no output is longer and none loses a number or verbatim span, "
        "by construction.")
    D.caption_table("Table 9. Rewriter generalisation by test tier (E3): mean token change with 95% CI, share "
                    "lengthened, and token change after the guard")
    D.table([
        ["Test tier (n)", "Old rewriter", "Old: lengthened", "Rebuilt rewriter (Small)", "Rebuilt: after guard"],
        ["Old synthetic pairs, base held out (973)", "−27.6% (regrouped model)", "–", "–", "–"],
        ["Held-out natural prompts (1,993)", "−5.4% (−6.0, −4.8)", "4%", "−6.2% (−6.9, −5.5)", "−7.0% (−7.5, −6.4)"],
        ["Unseen corpus, long role prompts (500)", "−40.6% (65% truncated)", "1%", "−19.8% (−21.8, −17.6)",
         "−12.9% (−14.3, −11.5)"],
        ["Gold task prompts (30)", "−3.4% (−8.8, 0.0)", "0%", "−13.1% (−20.1, −6.8)", "−12.1% (−19.1, −6.0)"],
        ["GSM8K questions (100)", "−2.5% (−3.4, −1.7)", "0%", "−10.7% (−23.9, +9.0)", "−8.8% (−11.5, −6.3)"],
        ["SQuAD questions (100)", "−0.3%", "0%", "−2.1%", "−2.5% (−3.6, −1.4)"],
    ], size=18, widths=[2700, 1900, 1100, 2100, 1946])
    D.p("Automatic checks cannot see every change of meaning, so two raters (two of the authors, rating separately and "
        "blind to the model) audited 97 rewrites of 50 prompts that a model had changed after the guard. Agreement was "
        "substantial (Cohen's κ = 0.77 for meaning preserved and requirement lost) [@cohen1960]. Table 10 shows that "
        "about half of the rewrites that changed a prompt dropped something a human counts as a requirement, such as "
        "\"from the passage provided\", a requested format, a role or a second question, for every model. Long "
        "multi-part prompts fared worst. A small rewriter, even rebuilt with clean data and a guard, therefore carries a "
        "fidelity cost that token counts do not show, which is why E4 measures task accuracy directly.")
    D.caption_table("Table 10. Human audit of rewrites that changed the prompt (two blinded raters)")
    D.table([
        ["Rewrites that changed the prompt", "n", "Meaning preserved (both raters)", "Requirement lost (both / either)",
         "Content added (both)"],
        ["Old rewriter", "22", "0.55", "0.36 / 0.45", "0.00"],
        ["Rebuilt, FLAN-T5 Small", "36", "0.50", "0.44 / 0.50", "0.06"],
        ["Rebuilt, FLAN-T5 Base", "39", "0.51", "0.31 / 0.49", "0.05"],
        ["By tier: held-out natural prompts", "38", "0.58", "0.32 / 0.42", "0.03"],
        ["By tier: long role prompts", "28", "0.32", "0.64 / 0.68", "0.07"],
        ["By tier: task prompts (gold, GSM8K, SQuAD)", "31", "0.61", "0.19 / 0.39", "0.03"],
    ], size=18, widths=[3346, 600, 2000, 2200, 1600])
    D.h2("4.5 Break-Even of Input Compression and Effect of Output Control (H4, H5)")
    D.p("Table 11 gives the net saving per request of the three main interventions in every cell of E4, and Figure 2 "
        "plots them against the length of the compressible segment. Three patterns stand out. Output control saved "
        "energy in 14 of 16 cells. Input compression (I2, I3 and I5 together) saved energy, with a confidence interval "
        "above zero, in only 1 of 34 compressed cells: LLMLingua-2 on Mistral at 2,000 tokens of context (12.6 J, 9% of "
        "the original request). The FT-Rewriter never saved energy with a confidence interval above zero; on SQuAD it lost 1–3 J per request.")
    D.caption_table("Table 11. Net saving per request S (J) with 95% CI, by model, workload and length level (E4). "
                    "Positive values are savings; bold marks a CI entirely above zero.")
    D.table(T.e4_saving_table(), size=16, widths=[1300, 900, 1150, 900, 1800, 1850, 1846])
    D.figure(str(FIG / "fig1_regime_map.png"), 6.0)
    D.caption_fig("Figure 2. Regime map: net saving per request (95% CI) of the FT-Rewriter (I2), LLMLingua-2 (I3) and "
                  "output control (I4) against the length of the compressible segment, by model and workload. The "
                  "vertical line marks the break-even length L^{*} predicted for LLMLingua-2 from E1; where it lies beyond "
                  "the tested range this is noted in the panel.")
    D.p("Table 12 tests H4. The FT-Rewriter's per-token cost exceeds what a removed token saves on both models "
        "(c_{p}r < b), so Equation (5) has no solution, and indeed it never paid. For LLMLingua-2 the predicted break-even "
        "lengths are 434 (SQuAD) and 501 (GSM8K) tokens for Mistral, against 3,254 and 8,302 tokens for Llama, beyond "
        "the tested range. Both criteria of H4 are met: no cell shows a saving below its predicted L^{*}, and L^{*} is 7 "
        "to 17 times shorter for the larger model. H4 is supported.")
    D.caption_table("Table 12. Break-even of input compression: predicted L^{*} from E1, observed savings and rebound "
                    "ratio by level (E4)")
    D.table(T.e4_breakeven_table(), size=16, widths=[1250, 1250, 900, 950, 1500, 1600, 2296])
    D.note("Note: R is not shown for the FT-Rewriter because its guard leaves most prompts unchanged, so the mean "
           "input change is close to zero and the ratio is not informative. Negative R means the answers became "
           "shorter.")
    D.p("The observed break-even for Mistral came later than predicted: at 2,000 rather than about 500 tokens on SQuAD, "
        "and not within the tested range on GSM8K. The reason is the rebound term, which the preregistered prediction "
        "left out. LLMLingua-2 made answers longer in 13 of 14 compressed cells, by 3–8 tokens on Mistral SQuAD and "
        "13–27 tokens on Mistral GSM8K. At 1.17 J per output token, a few extra tokens cost about as much as the "
        "prompt-side saving at 500–1,000 tokens. The rebound ratio R was 3.3 at 150 tokens, 0.78 at 500 and 0.17 at "
        "1,000 tokens on Mistral SQuAD, and 0.4–2.4 on Mistral GSM8K (Table 12). Figure 3 decomposes the saving into its "
        "three parts, predicted from the E1 coefficients and the measured token changes alone, and shows that at short "
        "lengths the output growth is about as large as the compressor's own energy.")
    D.figure(str(FIG / "fig2_rebound_decomposition.png"), 6.0)
    D.caption_fig("Figure 3. Decomposition of LLMLingua-2's net saving into prompt-side saving, compressor energy and "
                  "the change in output energy (rebound), predicted from the E1 coefficients and measured token "
                  "changes, with the measured E4 saving (diamonds, 95% CI).")
    D.p("Accuracy matters as much as energy, and Table 13 applies the preregistered guard. Filler removal passed "
        "everywhere but changed only 2% of SQuAD and 28% of GSM8K prompts and saved less than 3% in every cell. "
        "LLMLingua-2 lost 19–21 points of accuracy on SQuAD, because deleting half the context often deleted the answer; "
        "on GSM8K it passed only for Llama. The earlier prototype (I5) used 108–151% more energy than the original "
        "prompt on SQuAD, because it shortened the prompt but induced much longer answers, and it cut accuracy by up to "
        "74 points.")
    D.caption_table("Table 13. Accuracy guard: paired accuracy change in percentage points pooled over levels "
                    "(95% CI); pass if the lower bound is above −5 points")
    D.table(T.e4_guard_table(), size=16, widths=[1946, 1950, 1950, 1950, 1950])
    D.p("Output control saved 7.1–18.7 J (14–40%) in all eight SQuAD cells. On GSM8K, the output-heavy workload of H5, "
        "its saving had a confidence interval above zero in six of eight cells (4–35% of the original energy); the two "
        "exceptions were Llama with 16 examples, where the instruction was ignored and outputs grew, and Mistral with "
        "8 examples, where the saving was positive but its interval included zero. H5 is therefore partly supported. "
        "The accuracy cost depends on the model and task. It passed the guard only for Mistral on GSM8K "
        "(+0.3 points); for Llama on GSM8K it lost 8.5 points, and on SQuAD both models lost 4–6 points. No Holm-adjusted McNemar test of output control on "
        "GSM8K was significant at any level (smallest p = 0.053). Figure 4 shows the trade-off: only output control "
        "reaches large savings, and only in some cells within the accuracy margin.")
    D.figure(str(FIG / "fig4_tradeoff.png"), 6.2)
    D.caption_fig("Figure 4. Energy saving (% of the original request) against accuracy change (percentage points) for "
                  "every cell, with the 5-point accuracy margin. Filler removal (near the origin) and the earlier "
                  "prototype (far outside the plotted range) are omitted for readability; they are listed in Table E1 (Appendix E).")
    D.h2("4.6 Prediction of Savings and the Decision Rule (H6)")
    h = T.h6()
    L, Mi = h["llama3.2:latest"], h["mistral:7b-instruct-v0.3-q4_0"]
    D.p("For H6, the preregistered split divided base items into a calibration half and a test half. Equation (1) was "
        "refitted on E1 plus the calibration half, and the saving of every changed item in the test half was "
        f"predicted from its token counts. The prediction explained R² = {float(L['r2_S']):.3f} (Llama) and "
        f"{float(Mi['r2_S']):.3f} (Mistral) of the variance in measured saving over {L['n_test_changed']} items per "
        f"model, with the correct sign in {float(L['sign_agree'])*100:.1f}% and {float(Mi['sign_agree'])*100:.1f}% of "
        "items (binomial p < 10^{−175}); H6 is supported (Figure 5). The refitted coefficients were within a few per cent "
        "of E1 (for example c_{d} = 0.773 against 0.780 J per token on Llama). The high R² has a clear meaning: once the "
        "input and output token counts of a request are known, its energy follows from them. The uncertainty in "
        "practice lies in predicting the output change before running the request, which is exactly where rebound "
        "appears.")
    D.figure(str(FIG / "fig3_h6_prediction.png"), 6.2)
    D.caption_fig("Figure 5. Predicted versus measured net saving per request for the held-out half of E4 "
                  "(995 changed items per model).")
    D.p("E6 applied the preregistered decision rule to the test half: use an intervention on an item only if its "
        "predicted saving is positive and the intervention passed the accuracy guard on the calibration half. Table 14 "
        "compares the rule with never and always applying each intervention. The rule never applied an intervention that "
        "had failed the guard on the calibration half, and never applied the FT-Rewriter or the earlier prototype. Where an intervention was both cheaper and accurate, output control on "
        "Mistral GSM8K, the rule applied it to every item and cut energy by 13.2% at equal accuracy (0.444 to 0.449). "
        "It had one cost: on Llama GSM8K, filler removal and LLMLingua-2 were predicted to save marginally, but energy "
        "rose by 0.3%, and with filler removal accuracy fell by 1.5 points. Applying output control always would have "
        "saved 25% on Llama SQuAD at a cost of 4.6 points of accuracy, which the guard excluded; applying LLMLingua-2 "
        "always raised energy in all four model–workload combinations.")
    D.caption_table("Table 14. Decision rule on the held-out test half (E6): energy relative to never applying the "
                    "intervention, and accuracy")
    D.table(T.e6_table(), size=16, widths=[1500, 700, 1300, 1100, 1300, 1300, 2546])


def discussion(D):
    D.h1("5. Discussion")
    D.h2("5.1 Theoretical Implications")
    D.p("The first implication concerns how prompt compression should be evaluated. The compression literature reports "
        "token ratios, accuracy and latency [@jiang2023llmlingua; @jiang2024long; @pan2024]. Our results show that these "
        "quantities do not determine whether compression saves energy. What determines it is the inequality in "
        "Equation (5): the target model's energy saved per removed token must exceed the compressor's energy per input "
        "token. This single condition explained the behaviour of two very different compressors. A generative rewriter "
        "spends about 0.36 J per input token to save 0.02–0.04 J per removed token, so it cannot pay at a single use on "
        "any prompt length. An encoder classifier spends 0.01 J per input token, so it can pay, but only above a length "
        "that depends on the target model. The model also predicted, before the experiment, that the break-even length "
        "is much shorter for the larger model, and the data confirmed the ordering. Compression is therefore not an "
        "efficiency property of a compressor; it is a relation between a compressor, a target model, a hardware "
        "platform and a workload. This reframing turns a descriptive literature into one that can make falsifiable "
        "predictions.")
    D.p("The second implication carries the rebound effect from energy economics to prompts [@khazzoom1980; "
        "@greening2000]. A shorter prompt changed the model's behaviour: LLMLingua-2 made answers longer in 13 of 14 "
        "cells, and the earlier prototype shortened prompts by 64–79 tokens but lengthened answers by 21–31 tokens and "
        "more than doubled energy. Because an output token costs 28–37 input tokens, a rebound of a few tokens outweighs "
        "a saving of many. This agrees with Johnson's finding of compression-induced output expansion on commercial "
        "APIs [@johnson2026a; @johnson2026b] and extends it in two ways: the rebound ratio gives the effect a measure "
        "that can be compared across settings, and the decomposition in Figure 3 shows when it decides the outcome "
        "(short and medium prompts, and reasoning tasks).")
    D.p("The third implication is for prompt-level energy indicators in Green AI. Indicators built on input features, "
        "including the score proposed in our earlier work [@sathiya2026], assume that a prompt's own properties "
        "determine its energy. On a GPU-served model they do not: output length explained 99.9% of the variance and "
        "prompt style mattered only through the answer it induced. This is consistent with Poddar et al.'s "
        "characterisation of response lengths [@poddar2025] and with phase-level measurements [@niu2025], and it "
        "explains why studies of prompt styles find energy differences [@rubei2025; @demartino2025]: styles differ in "
        "the answers they elicit. A useful prompt-level indicator would have to predict output length, not count input "
        "features.")
    D.h2("5.2 Implications for Engineering Managers")
    D.p("For managers deciding whether to invest in prompt optimisation for locally served models, the results lead to "
        "a short procedure (Table 15). Its logic is that of a break-even investment appraisal [@sullivan2019]: measure "
        "the cost structure on the hardware that will actually run the service, compute the break-even volume, and "
        "adopt only where the expected volume exceeds it, subject to a quality constraint.")
    D.caption_table("Table 15. Decision procedure for prompt interventions on a locally served model")
    D.table([
        ["Step", "Action", "Output"],
        ["1", "Calibrate Equation (1) on the target hardware: send prompts of several input lengths and output caps, with "
              "warm-up, repeats and idle subtraction (about 100 blocks per model)", "c_{p}, c_{d}, c_{x} for each model"],
        ["2", "Measure the candidate compressor's energy on inputs of several lengths and fit Equation (4)",
         "a, b and compression ratio r"],
        ["3", "Check κr > b. If it fails, the compressor cannot pay at a single use; consider it only for prompts reused "
              "more than N^{*} times (Equation 6)", "Go / no-go"],
        ["4", "Compute L^{*} (Equation 5) and compress only segments longer than L^{*}, allowing a margin for output rebound",
         "Length threshold"],
        ["5", "For output control, write a task-matched length instruction and test it on a sample with a fixed accuracy "
              "margin before deployment", "Accepted instructions"],
        ["6", "Re-measure periodically and when models, hardware or serving software change", "Updated coefficients"],
    ], size=18, widths=[600, 6146, 3000])
    D.p("A worked example shows the stakes. For a 2,000-token context with a 20-token answer, where LLMLingua-2 removes "
        "1,000 tokens, the saving on Llama is 1,000 × (0.0227 + 0.000021 × 20) = 23.1 J against a compressor cost of "
        "5.9 + 0.0097 × 2,000 = 25.3 J, a net loss of 2.2 J per request. On Mistral the same compression saves 43.7 J, a "
        "net gain of 18.4 J per request before any rebound. The same tool is a loss on one model and a gain on the other.")
    D.p("Three practical lessons follow. First, a fine-tuned generative rewriter is not a sound investment for "
        "energy on its own: it would need to be reused about 145–276 times per rewritten prompt to repay its energy, "
        "and its rewrites dropped a requirement in about half of the prompts it changed. Second, output control is the "
        "cheapest and largest lever, but the instruction must match the task; the earlier prototype's generic "
        "\"at most 60 words\" suffix on mathematics problems halved one model's accuracy, while the task-matched "
        "instruction in E4 kept Mistral's GSM8K accuracy and saved 13% of energy. Third, energy claims need a stated "
        "measurement boundary. Table 16 gives a checklist that would have caught the error in our own earlier "
        "measurements, where a process-mode tracker turned energy into elapsed time multiplied by a constant.")
    D.caption_table("Table 16. Measurement checklist for energy claims about LLM services")
    D.table([
        ["Check", "Why"],
        ["Does the meter include the process that runs the model (server, GPU)?", "Process-mode trackers on a client "
         "miss a separate server process and report time × estimated power"],
        ["Is average power reported next to every energy value?", "A constant implied power across conditions reveals "
         "an estimate rather than a measurement"],
        ["Is idle subtracted, and is the first idle window after activity discarded?", "Idle can dominate short "
         "requests; a warm card reads high"],
        ["Is each measurement long enough, with warm-up and repeats?", "Counters update every ~0.1 s; one short "
         "request gives coarse readings (CV 0.27 versus 0.04 with five repeats)"],
        ["Are conditions interleaved and the prompt cache defeated?", "Run order, model loading and cache reuse can "
         "masquerade as treatment effects"],
        ["Are models pinned by digest and settings logged?", "Model tags can silently point to different builds"],
        ["Is accuracy reported together with energy?", "Output control can save energy by truncating correct answers"],
    ], size=18, widths=[4600, 5146])
    D.h2("5.3 Limitations and Future Research")
    D.p("The results come from one GPU type on one host. Coefficients will differ on other hardware, although the "
        "card-to-card spread we measured was about ±5% and the qualitative predictions held on a second host. The "
        "models are small and quantised, served with one engine; larger models have larger prefill costs and therefore "
        "shorter break-even lengths, which Equation (5) can quantify but our data do not test. The length ladder ends at "
        "about 2,000–2,250 tokens, so Llama's break-even lengths (about 3,250 and 8,300 tokens) are predictions, not "
        "observations; long-context workloads of 4,000–16,000 tokens are the natural next test. The energy boundary is "
        "the GPU board; host CPU and memory are excluded, and filler removal's CPU cost is not charged. The workloads are "
        "two English benchmarks with 96 and 100 base items; the accuracy guard therefore has intervals of about ±4–5 "
        "points. The human audit was done by two of the authors, blind to the model but not independent of the study. "
        "LongLLMLingua and Selective-Context were evaluated in earlier versions outside their design range and were not "
        "re-run; LLMLingua-2 represents the compression family here. Finally, we report energy, not carbon; carbon "
        "depends on where and when the service runs (Appendix F).")


def conclusion(D):
    D.h1("6. Conclusion")
    D.p("This study asked when changing a prompt reduces the energy of locally served LLM inference. An "
        "energy-accounting model with a break-even length, a reuse threshold and a rebound ratio answered it before the "
        "experiment, and a preregistered factorial study on a validated hardware meter confirmed its predictions. On "
        "the tested models and workloads, an output token cost 28–37 times as much as an input token, so energy was "
        "decided by the answer rather than the prompt. Input compression paid in one of 34 cells, only above the "
        "predicted break-even length and only for the larger model, and induced output growth delayed it further. A "
        "fine-tuned generative rewriter never paid. Output-length instructions saved the most energy but needed an "
        "accuracy check. For engineering managers the message is to treat prompt optimisation as an investment: "
        "measure the cost structure on the target hardware, compress only above the break-even length, constrain "
        "output only where accuracy holds, and require every energy claim to state its measurement boundary.")


def appendices(D):
    D.h1("Appendix A. The Earlier Prototype: Added Text and Example Prompts")
    D.p("Table A1 gives the mean token counts (cl100k_base [@tiktoken]) of the 30 constructed evaluation prompts used in "
        "earlier versions, under the four prompt-processing methods. The prototype lengthened 26 of 30 prompts because "
        "its constraint engine appended text. Table A2 lists the added sentences, and Table A3 gives example pairs. The "
        "output cap in that evaluation was 64 tokens, not unrestricted as stated in earlier versions; 4–13% of answers to "
        "the original prompts, 17–26% of answers to the prototype's prompts and 37–43% of answers to LLMLingua-2's "
        "prompts reached it, depending on the model. In the GSM8K pilot the prototype's prompts averaged 73.1 tokens "
        "against 56.7 for the originals (all 50 longer).")
    D.caption_table("Table A1. Mean tokens of the 30 constructed prompts under four methods (earlier experiments)")
    D.table([
        ["Method", "Characters", "Tokens (cl100k_base)", "Longer than original", "Shorter than original"],
        ["Original", "73.2", "18.2", "–", "–"],
        ["Filler stripping", "70.2", "17.6", "0", "5"],
        ["LLMLingua-2", "45.9", "9.9", "0", "30"],
        ["Prototype pipeline", "134.5", "33.5 (+84%)", "26", "3"],
    ], size=18)
    D.caption_table("Table A2. Sentences added by the prototype's output-constraint engine")
    D.table([
        ["Added sentence", "30 constructed prompts", "50 GSM8K prompts"],
        ["\"Be direct; no preamble.\"", "14", "38"], ["\"No fluff.\"", "14", "38"],
        ["\"Respond in at most 60 words.\"", "13", "40"], ["\"No preamble.\"", "6", "–"],
        ["\"Answer in at most 100 words.\"", "4", "3"], ["\"Use at most 5 short bullet points.\"", "4", "3"],
        ["\"Use simple language a beginner can understand.\"", "4", "–"],
        ["\"Return code only; no prose explanation.\"", "4", "–"],
    ], size=18)
    D.caption_table("Table A3. Example original and prototype prompts (token counts in brackets)")
    D.table([
        ["Original", "Prototype output"],
        ["Could you please tell me: what is the capital of France? thanks in advance. (17)",
         "Tell me: what is the capital of France? Answer directly in one or two sentences. No preamble. (21)"],
        ["Classify sentiment as positive or negative only: I love this product. (14)",
         "Classify sentiment as positive or negative only: I love this product. Respond in at most 60 words. Be direct; "
         "no preamble. No fluff. (32)"],
        ["Compute 17 times 19 and reply with the number only. (13)",
         "Compliment 17 times 19 and reply with the number only. Respond in at most 60 words. Be direct; no preamble. "
         "No fluff. (33)"],
        ["Write Python function factorial(n) that returns n factorial. No extra text. (15)",
         "Write Python function factorial(n) that returns n factorial. No extra text. Return code only; no prose "
         "explanation. Keep the solution minimal and focused. No preamble. (33)"],
        ["A team of 4 painters worked on a mansion for 3/8ths of a day every day for 3 weeks. How many hours of work did "
         "each painter put in? (37)", "The same text followed by: Respond in at most 60 words. Be direct; no preamble. "
         "No fluff. (55)"],
    ], size=18, widths=[4873, 4873])

    D.h1("Appendix B. Prompt Templates Used in E4")
    D.p("Workload A (SQuAD): \"Read the context and answer the question. Context: {context} Question: {question} "
        "Answer:\". With output control, the line \"Answer with the shortest span from the context only.\" is inserted "
        "before \"Answer:\". Workload B (GSM8K): \"Solve the math word problem. End with 'The answer is <number>.' "
        "{examples} Question: {question} Answer:\". With output control the first sentence becomes \"Solve the math word "
        "problem briefly, in as few steps as possible.\" Every request was prefixed with a unique random identifier to "
        "defeat the server's prompt cache. Compressors were applied to the context (A) or the examples (B), and the "
        "rewriters to the question.")

    D.h1("Appendix C. Rewriter Rebuild: Data and Guard")
    D.p("Training pool: 20,412 prompts (Dolly-15k instructions, CC BY-SA 3.0; OpenAssistant oasst2 English first turns, "
        "Apache 2.0), 20,008 after a 3–300-word filter and exact deduplication. Near-duplicate groups within cosine "
        "0.92 of any test item were removed. Teacher filters passed 83.7% of pairs; the main failure was a longer "
        "output (13.3%). Unchanged pairs were capped at 25% of training and validation data. FLAN-T5 Small: input 512 "
        "tokens, target 384, learning rate 3 × 10^{−4}, batch 32, best epoch 2 of 4 (validation loss 0.354). The guard "
        "accepts a rewrite only if it has strictly fewer tokens and keeps every number, code span, URL and quotation; "
        "it accepted 37% of rewrites on held-out natural prompts, 68% on the unseen corpus and 58% on GSM8K questions. "
        "Without the guard, the rebuilt Small rewriter dropped a number or condition in 29% of GSM8K questions. A "
        "bidirectional entailment check was not used as an absolute measure of meaning, because only 27–29% of the old rewriter's "
        "outputs passed it although 90% matched the reference exactly (it does not treat \"Can you please X?\" → "
        "\"X.\" as entailment); the human audit "
        "(Table 10) is the measure of meaning.")

    D.h1("Appendix D. Re-Analysis of the Earlier Experiments")
    D.p("D.1 Energy boundary. Dividing each earlier downstream batch energy by the batch's total client latency gives "
        "9.7–10.8 W for all 12 model–method cells, the idle rate of the laptop, so those energies are elapsed time "
        "multiplied by a constant. In the earlier rewriter-energy experiment, the local-LLM backend averaged 8.5 W, "
        "below the 10.66 W idle rate, while the in-process FLAN-T5 backend averaged 13.9 W: the two backends were "
        "measured inside different boundaries, and process mode measured the Python client, not the Ollama server. All "
        "earlier energy values, including the break-even estimate, are withdrawn. The tracking mode was process on "
        "both machines, power came from CodeCarbon's CPU-load estimate, and model loading was not isolated.")
    D.p("D.2 Statistics of the earlier score validation (20 prompts × 2 rewriting backends = 40 rows) are given in "
        "Table D1.")
    D.caption_table("Table D1. Re-analysis of the earlier score validation (rewriting energy, process-mode meter)")
    D.table([
        ["Quantity", "Value"],
        ["Spearman r(token count, score) / Pearson r", "0.756 / 0.879"],
        ["Williams t (df 37)", "1.39, p = 0.171"],
        ["Steiger Z, correct formula (earlier coding error gave 2.14, p = 0.032)", "1.36, p = 0.173"],
        ["Meng–Rosenthal–Rubin Z", "1.36, p = 0.174"],
        ["Prompt-clustered bootstrap: ρ(tokens), ρ(score)", "0.453 (0.236–0.622), 0.311 (0.056–0.533)"],
        ["Prompt-clustered bootstrap: ρ(tokens) − ρ(score)", "0.143 (0.014–0.293), p = 0.031"],
        ["Within FLAN-T5 backend: ρ(tokens), ρ(score)", "0.79 (0.46–0.94), 0.57 (0.20–0.80)"],
        ["Within local-LLM backend: ρ(tokens), ρ(score), ρ(time)", "0.60 (0.17–0.88), 0.34 (−0.19 to 0.75), 0.81"],
        ["Refit by prompt split: held-out ρ tokens / published / refitted (seed 42)", "0.377 / 0.148 / 0.208"],
        ["Median over 1,000 prompt splits; share where refit beats tokens / published", "0.438 / 0.299 / 0.293; 9.7% / 50.5%"],
    ], size=18, widths=[6000, 3746])
    D.p("The earlier half-split was by row, so ten prompts appeared in both halves, and the earlier refit searched one "
        "global scale per weight family, which cannot change a Spearman correlation; this is why the held-out value "
        "stayed at 0.371. The refitted weights of the prompt split move in no consistent direction (for example "
        "zero-shot 1.0 → 0.7, reasoning 1.6 → 0.9, summarisation 1.1 → 1.4). The \"uniform weights\" row of the earlier "
        "ablation duplicated token count by construction and the carbon row duplicated the energy row by a constant "
        "factor; both are removed.")
    D.p("D.3 Public-benchmark pilot. Mistral's lower energy on GSM8K came with accuracy falling from 0.42 to 0.22 "
        "(exact McNemar p = 0.031; 14 versus 4 discordant pairs), because the appended 60-word limit cut its mean output "
        "from 204 to 64 tokens. For Llama 3.2 accuracy went from 0.64 to 0.70 (p = 0.61) and for Llama 2 [@touvron2023] "
        "from 0.08 to 0.10 (p = 1.0). The 256-token cap cut off 10%, 32% and 10% of original GSM8K answers (Llama 3.2, "
        "Mistral, Llama 2). On HumanEval the earlier harness was faulty: it appended the model's reply to the prompt "
        "and cut it at the first function definition, which removed the fenced function that chat models return. "
        "Rescored with the function from the reply, pass rates are 0.65/0.70 (Llama 3.2, original/prototype), "
        "0.30/0.45 (Mistral) and 0.10/0.10 (Llama 2), with no significant differences; the prototype changed HumanEval "
        "prompts only by stripping 1–3 whitespace characters, and 11 of 20 prompts exceeded its 128-token input limit, "
        "so this comparison never tested rewriting and is dropped. Both Llama 3.2 prototype runs gave identical outputs "
        "and accuracy; only their timing differed. Conditions ran in blocks (all original prompts, then all prototype "
        "prompts) without a warm-up, so model loading fell inside the original condition.")
    D.p("D.4 Rewriter figures and similarity measures. On the same 200 prompts the FLAN-T5 top beam reduced tokens by "
        "26.93% (mean per prompt) while the deployed pipeline reduced them by 16.35% per prompt, or 13.30% of pooled "
        "tokens. The difference came from candidate ranking: in 96 of 200 prompts the pipeline chose a longer candidate "
        "than the top beam, because its ranking score weighted lexical similarity to the original at 0.35. The rewriter "
        "comparison reported a similarity of 0.943 measured as cosine similarity of all-MiniLM-L6-v2 sentence embeddings; "
        "the component ablation reported 0.880 measured with the pipeline's lexical ranking score (the maximum of "
        "0.65 × SequenceMatcher ratio + 0.35 × Jaccard overlap, 0.92 × content-word coverage of the original, and 0.6 × "
        "coverage of the candidate). The two numbers are on different scales and are not comparable. The similarity "
        "threshold δ = 0.50 applied to the lexical score; every candidate exceeded it, which is why removing the floor "
        "changed nothing.")
    D.p("D.5 Windows and macOS accuracy. The earlier runs used Ollama \":latest\" tags without logging model digests or "
        "quantisation, and on the GPU host we observed that the same tag resolved to a newer build than the pinned "
        "copy. Different builds, or different numerical paths on different CPUs, can change greedy outputs, so the "
        "accuracy difference between the two machines cannot be attributed. The present study pins models by digest on "
        "a single host.")
    D.p("D.6 Other earlier results. LongLLMLingua and Selective-Context were applied to 50-token prompts, far outside "
        "their design range (LongLLMLingua lengthened all 30 prompts; Selective-Context at ratio 0.5 removed half of "
        "each instruction), so those results are not a comparison of methods and are withdrawn. The earlier 99% figure "
        "was the agreement of the prototype's own task classifier before and after rewriting, that is task-category "
        "self-consistency, not a measure of meaning, and it is no longer reported.")

    D.h1("Appendix E. Full E4 Results")
    D.p("Table E1 lists every E4 cell. Each cell gives the net saving as a percentage of the original request energy and the accuracy change in "
        "percentage points, with the share of prompts the intervention changed.")
    D.caption_table("Table E1. Net saving (% of original energy) / accuracy change (points), and share of prompts "
                    "changed, for every E4 cell")
    D.table(T.appendix_full_cells(), size=14, widths=[1150, 850, 1000, 1350, 1350, 1350, 1350, 1346])

    D.h1("Appendix F. Carbon Conversion")
    D.p("Carbon emissions equal energy multiplied by grid carbon intensity. Table F1 converts the measured GPU energy at "
        "50, 400 and 800 g CO_{2}e per kWh, a range that spans low-carbon and coal-heavy grids. The conversion is linear, "
        "so it changes no comparison in the paper; it only scales absolute values. The figures cover the GPU board only.")
    D.caption_table("Table F1. GPU energy and emissions per million requests, averaged over the four length levels")
    D.table(T.carbon_table(), size=16, widths=[1500, 1500, 1500, 1800, 1700, 1746])


def write(D):
    abstract(D)
    introduction(D)
    background(D)
    method(D)
    results(D)
    discussion(D)
    conclusion(D)
