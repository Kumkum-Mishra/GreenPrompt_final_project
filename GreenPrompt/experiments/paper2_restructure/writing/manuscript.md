@ABSTRACT Context
Organisations choose among dozens of open large language models (LLMs) using catalogue attributes such as price, context length and model size, often combined into a multi-criteria score. Inference is a growing share of the energy used by deployed AI, yet these attributes say nothing directly about energy, and it is not known whether they point to the models that spend the least energy for a useful answer.

@ABSTRACT Objectives
To test whether catalogue-based and multi-criteria selection identifies energy-efficient models, to introduce energy per correct answer as a task-relevant efficiency metric, and to examine when energy-aware selection and cascade policies reduce inference energy without losing accuracy.

@ABSTRACT Methods
Fourteen open models (3–32B parameters, two mixture-of-experts) were served on one NVIDIA A100 with a validated GPU-board energy counter. Each answered the same 800 items from GSM8K, MMLU, SQuAD and MBPP. Six hypotheses, the analysis code and the decision rules were fixed and hashed before data collection. Selection policies were fitted on a calibration half and evaluated on a held-out half.

@ABSTRACT Results
Energy per correct answer varied 7.4-fold across models, while accuracy varied only from 0.71 to 0.90. A catalogue score of price and context was weakly associated with measured energy per correct answer for these 14 models (Kendall τ = 0.21, item-bootstrap 95% CI 0.19–0.23), but the evidence does not establish that this association generalises across models (model-level permutation p = 0.17). A composite of locally measured speed and latency agreed far better (τ = 0.65, p < 0.001). Output price was unrelated to energy per output token (ρ = 0.15). Energy per output token followed active parameters (ρ = 0.94), yet smaller models were often more expensive per correct answer, and the two mixture-of-experts models were among both the most accurate and the cheapest. Without energy as an input, multi-criteria methods applied to measured accuracy, speed, latency and context chose models on the accuracy–energy Pareto front; applied to catalogue price and context, they agreed with each other but not with measured energy. A closed-form break-even rule predicted whether a cascade would save energy in all four tasks. Task-aware selection saved 12% but narrowly missed the preregistered accuracy guard; prompt-keyword weighting saved 49% only by losing 17 percentage points of accuracy.

@ABSTRACT Conclusion
Catalogue attributes are not a substitute for measuring energy per correct answer on the target task and hardware. Locally measured operational data, not more elaborate weighting, is what makes multi-criteria selection informative about energy. Against an efficient single model, simple routing rules saved little energy without losing accuracy.

@KEYWORDS Sustainable AI; Green AI; large language models; inference energy; energy per correct answer; model selection; energy-aware routing; mixture of experts; preregistration

# 1. Introduction

Choosing a large language model has become a routine engineering decision. Public catalogues list hundreds of models with their price per token, context length and parameter count, and model marketplaces and routers rank them on these attributes [@helm; @arena; @openrouter]. A common way to combine the attributes is a multi-criteria score: normalise each attribute, weight it and add the results [@hwangyoon]. Our own earlier prototype did exactly this. Its Green Model Efficiency Score (GMES) averaged min–max normalised speed, latency, context and cost, and a prompt-conditioned variant (DGMES) shifted the weights according to keywords in the prompt. Scores of this kind are transparent and cheap to compute. They are also untested against the quantity that the word "efficiency" suggests in a sustainability context: the energy the model spends to produce a useful answer.

The energy and carbon cost of machine learning is now a recognised sustainability concern [@strubell; @schwartz; @patterson; @wusustainable], and for deployed language models inference accounts for a large and growing share of it [@luccioni; @bloom; @samsi]. The energy of one request depends on the model, the hardware and the length of the answer [@paper1]. Catalogues rarely report energy, so users rely on proxies: price is assumed to reflect compute, smaller models are assumed to be cheaper to run, and energy leaderboards report energy per token or per request [@mlenergy]. A recent line of work goes further and routes queries between models using measured or predicted energy [@greenserv; @guide; @pearl; @measuredjoules]. These energy-aware routers show that per-query model choice can reduce energy. They do not, however, test the attributes that most practitioners still use to shortlist and rank models, and they are usually evaluated against random routing or a fixed large model rather than against the most efficient single model available.

This study evaluates whether catalogue attributes identify energy-efficient models, introduces energy per correct answer as a task-relevant efficiency metric, and examines whether energy-aware selection and cascade policies can reduce inference energy without compromising accuracy. It asks two questions. First, do catalogue attributes and the multi-criteria scores built from them rank models in the same order as their measured energy per correct answer? Second, when does choosing a different model per task or per prompt save energy without losing accuracy? We treat GMES and DGMES as methods under test rather than as contributions, so each result can come out against them. We measured 14 open models from six families, including two mixture-of-experts (MoE) models, on one NVIDIA A100 with a board-energy counter validated before the study. Every model answered the same 800 items from four public benchmarks. The hypotheses, the analysis code and the decision rules were fixed and hashed before any data were collected, and two of the six hypotheses failed.

The study is complementary to our companion study, which held the model fixed and measured when shortening or restructuring the prompt saves energy [@paper1]. Here the prompt is fixed and the model varies; the companion study's meter protocol and accounting model are reused, and its prompt-level results are not repeated. Nor does this study propose a new router. Its contributions are narrower, and each is addressed to a strand of the literature (Table 1). C1 tests the construct validity of catalogue-based selection: whether price, context and composite scores track measured energy per correct answer. C2 shows that a per-token energy label ranks models differently from energy per answer, because answer length differs between models, and that active rather than total parameters set the per-token cost. C3 shows, with energy excluded from the inputs, that multi-criteria methods reach energy-efficient choices only when they are given locally measured operational data; with catalogue data they are consistent but uninformative. C4 provides a closed-form break-even condition for cascades that predicted their outcome on held-out data, and evaluates realistic selection policies against an efficient single-model baseline under an accuracy guard. For practitioners the result is a simple procedure: measure energy per correct answer on the target task and hardware, and treat catalogue attributes as a starting list rather than a ranking.

CAPTION Table 1: Contributions, the literature strand each addresses, and the evidence
| | Literature strand | Common belief or practice | What this study adds | Evidence |
|---|---|---|---|---|
| C1 | Model catalogues and multi-criteria selection [@hwangyoon; @oshea; @cruciani] | Composite scores of price, speed and context identify efficient models | A test against measured energy per correct answer: catalogue score τ = 0.21, weak for this pool and not established across models (p = 0.17); price unrelated to energy; with locally measured speed and latency τ = 0.65 | H1, H1b, H2 (Section 4.4) |
| C2 | Energy measurement and leaderboards [@luccioni; @samsi; @mlenergy] | Energy per token or per request ranks models for efficiency | Per-token and per-answer rankings disagree (τ = 0.69 for this pool); answer length can double energy at equal size; active, not total, parameters set per-token cost | H3, H4 (Sections 4.2, 4.5) |
| C3 | Multi-criteria decision making and weight robustness [@smaa2; @oshea] | A better weighting scheme or method makes rankings reliable | With energy excluded from the inputs, methods given measured operational criteria pick Pareto-efficient models and their rankings track energy (τ = 0.41–0.69); with catalogue criteria they agree with each other but not with energy (τ = 0.18–0.24) | Section 4.6 (exploratory) |
| C4 | Routing, cascades and energy-aware routing [@frugalgpt; @routellm; @unified; @greenserv; @guide] | Routing to smaller models saves energy | A closed-form break-even rule predicts cascade outcomes (4 of 4 tasks); against an efficient MoE baseline, realistic policies either lose accuracy or spend more; oracle headroom is 56% | H5, H6 (Section 4.7) |

# 2. Background and model

## 2.1 Model selection, routing and cascades

Holistic benchmarks and preference arenas compare models on quality across many tasks [@helm; @arena; @mmlu], and model cards document intended use and limitations [@modelcards]. Selection between models at serving time has developed in two directions. Routers predict, for each query, which model will answer well enough and send the query there; examples include FrugalGPT, Hybrid LLM, RouteLLM and MixLLM [@frugalgpt; @hybridllm; @routellm; @mixllm]. Cascades call a cheap model first and escalate when a check fails, using self-verification, answer consistency or a learned deferral rule [@automix; @yue; @unified]. These methods are evaluated mainly by monetary cost and quality.

## 2.2 Energy-aware routing and model selection

A smaller but growing set of studies puts energy into the selection itself. Cruciani and Verdecchia select among models of different sizes at run time to trade accuracy for energy [@cruciani], and Jareño et al. review techniques for energy-efficient language models [@jareno]. GreenServ routes each query among 16 open models with a contextual bandit over task type, semantic cluster and text complexity, using measured GPU energy, and reports 31% less energy and 22% higher accuracy than random routing [@greenserv]. GUIDE, later extended as CAMO, gives the orchestrator of an LLM-based system measured accuracy and per-request energy instead of textual model descriptions, and reports energy-efficiency improvements of up to 54% [@guide]. PEARL uses a proxy model to estimate query complexity and assigns each query to the best-performing model within an energy budget [@pearl]. Siddiqui et al. train a router on measured per-query GPU energy and accuracy from an offline tournament of models [@measuredjoules], and Ellis-Mohr et al. analyse energy-aware dispatch to reasoning models theoretically [@ellismohr]. These studies establish energy-aware model selection as a research area; the present study does not claim to be the first to address it. It differs in what it tests. The routers above optimise a selection policy given energy information. We ask whether the information that practitioners have before any measurement, the catalogue, identifies energy-efficient models at all, which metric should define efficiency, and when a cascade can pay for itself, and we evaluate policies against the most efficient single model rather than a random or always-large baseline.

## 2.3 Multi-criteria selection and weight robustness

Simple additive weighting (SAW), TOPSIS and VIKOR are standard ways to rank alternatives on several criteria [@hwangyoon; @vikor]. Their results depend on three choices: the normalisation, the weights and the method. Equal weights are a convenient default but have no special status. Stochastic multicriteria acceptability analysis (SMAA-2) replaces a single weight vector with a distribution over weights and reports, for each alternative, the share of weightings under which it ranks first, its rank acceptability b¹ [@smaa2]. Weight-stability intervals give, for each criterion, the range of its weight over which the winner stays the same [@oshea]. Stability and validity are different properties: a ranking can be robust to the weights and still fail to identify the alternative that is best on the outcome of interest. Our analysis of multi-criteria methods (Section 4.6) therefore keeps the outcome, energy per correct answer, out of the inputs when it assesses validity.

## 2.4 Inference energy, sustainability and the measurement boundary

Energy reporting in machine learning has moved from estimates to measurement [@strubell; @henderson; @schwartz; @verdecchia], and analyses of the environmental cost of AI now distinguish training from inference and operational from embodied impacts [@patterson; @wusustainable; @bloom]. For inference, energy depends on the work done in prefill, when the prompt is processed, and in decode, when each output token is generated one at a time [@vllm; @distserve]. Benchmarks such as MLPerf Inference and MLPerf Power define measurement rules at the system level [@mlperf; @mlperfpower], and studies of deployed models show large differences between tasks and model sizes [@luccioni; @samsi]. Our companion study measured the energy of prompt interventions on two fixed models with the board-energy counter of an A100 and validated that counter against integrated power samples [@paper1]. The present study uses the same meter protocol, cited rather than repeated, and varies the model instead of the prompt.

The measurement boundary is the GPU board. Host CPU, host memory, networking, power conversion and cooling are not included, nor are embodied emissions of the hardware. Full-system and facility energy are therefore higher than the values reported here, by amounts that depend on the server and the data centre, and we do not convert energy to carbon emissions because the result would depend on a grid intensity that varies by location and time. For model choice on a fixed server the GPU board is the component that changes most between models, so board energy is a suitable basis for comparing models; it is not a measure of total environmental impact.

## 2.5 An accounting model for model choice

For a model m, the net energy of a request with T_{in} input and T_{out} output tokens is modelled as

$$ E_{m} = e_{0} + c_{p}T_{in} + c_{d}T_{out} + c_{x}T_{in}T_{out} $$ (1)

where c_{p} is the energy per input token (prefill), c_{d} the energy per output token (decode) and c_{x} captures the growing cost of decoding with a longer context [@paper1]. The coefficients are model-specific and are estimated from a calibration grid (Section 3.5).

A user pays for answers, not tokens. Over a set of items I with correctness y_{i} ∈ {0, 1}, the energy per correct answer is

$$ E_{correct} = \frac{\sum_{i \in I} E_{m,i}}{\sum_{i \in I} y_{i}} $$ (2)

E_{correct} is a task-relevant efficiency metric: it charges a model for every answer it produces, including wrong ones, and credits it only for useful ones. Two models can therefore differ in E_{correct} for three reasons: per-token cost (c_{d}), answer length (T_{out}) and accuracy. If model A has a per-token cost r times that of model B but writes answers v times as long, its decode energy per request is about rv times as large. We call the effect of v the verbosity term. It means that a per-token label can rank models in a different order from energy per answer.

An agreement cascade runs two cheap models s1 and s2 on every item and accepts their answer if they agree; otherwise it calls a large model L. With escalation rate q, its expected energy per item is E_{s1} + E_{s2} + qE_{L}. It saves energy against always using L only if

$$ q < q^{*} = 1 - \frac{E_{s1} + E_{s2}}{E_{L}} $$ (3)

The threshold q^{*} can be computed from calibration measurements before the cascade is deployed. If the two cheap models together cost more than the large one, q^{*} is negative and no escalation rate can make the cascade pay.

## 2.6 Hypotheses

Table 2 lists the six preregistered hypotheses. H1 and H1b test construct validity; H2 tests price; H3 and H4 test per-token labels and size; H5 tests the break-even rule; H6 tests selection policies. Decision rules are confidence-interval criteria fixed in advance; p-values are Holm-corrected across the family [@holm].

CAPTION Table 2: Preregistered hypotheses, tests and decision rules
| | Hypothesis | Test | Supported if |
|---|---|---|---|
| H1 | A catalogue composite score (SAW over price in, price out and context; GMES form) ranks models like −E_{correct} | Kendall τ with item-bootstrap 95% CI [@kendall; @efron] | CI lower bound > 0 |
| H1b | The same, for a composite of locally measured speed and latency plus context and price | Same | Same |
| H2 | Output price per token rises with measured c_{d} | Spearman ρ, one-sided permutation p | p < 0.05 |
| H3 | Ranking by c_{d} and ranking by E_{correct} disagree | Kendall τ with item-bootstrap CI | CI upper bound < 0.8 |
| H4 | c_{d} rises with active parameters, but E_{correct} is not monotone in size | (a) Spearman ρ, one-sided; (b) pairs where the smaller model has the higher E_{correct}, CI excluding 0 | (a) p < 0.05 and (b) such pairs in ≥ 2 of 4 tasks |
| H5 | An agreement cascade saves energy only when q < q^{*} (Equation 3) | Sign of the test-half saving vs the sign predicted from the calibration half | Correct in ≥ 3 of 4 tasks |
| H6 | The task-aware smallest-adequate policy saves energy within an accuracy guard; DGMES does not save more | Test-half saving and accuracy change with item-bootstrap CIs; guard: lower bound > −5 pp | Task policy: saving CI > 0 and guard passed; DGMES saving not larger |

# 3. Method

Figure 1 summarises the design. A public catalogue supplies the attributes that a catalogue user would rank on; 14 models drawn from it are measured on one GPU with a validated board-energy counter; every model answers the same 800 items; and the measured energy per correct answer and accuracy are used to test the six preregistered hypotheses.

[[FIG:fig1_overview.png|16]]

CAPTION Figure 1: Study design, from catalogue attributes to measured energy per correct answer and the preregistered tests

## 3.1 Origin: the earlier prototype and its catalogue

The earlier version of this work ranked models with GMES, the mean of min–max normalised speed, latency, context and cost-efficiency (each scaled to 0–100), and with DGMES, which derived the four weights from features of the prompt such as urgency, task type and expected output length. Both were evaluated on a catalogue of 770 records obtained from a third-party platform that has since shut down. An audit of that catalogue and code (Supplementary Appendix A) found that the text and coding categories were largely copies of each other, that one price outlier compressed the cost criterion so that 98.6% of text models scored at least 95 on it, and that DGMES changed the top model for every evaluation prompt, mostly to the fastest model. The earlier evaluation was also circular: it showed that the top GMES model has a high GMES. None of the results reported here depend on that catalogue. It is replaced by a dated public snapshot and by measurement.

## 3.2 Public catalogue snapshot and model pool

On 18 December 2026 at 06:43 UTC we downloaded the public OpenRouter model list and per-provider endpoint records (472 models, 186 open-weight) and stored the raw responses with SHA-256 hashes [@openrouter]. The public interface provides price per token and context length for every model but no throughput or latency (null for all 472 endpoints), so a catalogue user can rank models on price and context alone.

A model was eligible if it had open weights, was listed in the snapshot with a price, was available in the Ollama registry, and fitted fully in the memory of one 40 GB GPU at 4-bit quantisation. From the eligible models we selected 14 to span six families, 3–32B parameters and both dense and mixture-of-experts architectures (Table 3) [@llama3; @gemma3; @qwen3; @phi4]. Two are MoE models [@shazeer; @fedus]: qwen3:30b-a3b activates about 3B of its 30B parameters per token and gemma4:26b about 4B of its 26B. The pool was frozen before any measurement. It represents open-weight models that an organisation can serve on a single data-centre GPU and that appear in a public catalogue; it does not represent the open-model ecosystem as a whole. Models larger than about 32B, proprietary models served only through an API, other quantisation levels and other serving runtimes are outside it, and with 14 models any statement about models in general carries wide uncertainty (Section 4.4).

CAPTION Table 3: Model pool. Prices are listed output prices from the public snapshot (US$ per million tokens); quantisation is as served by Ollama; qwen3:30b-a3b denotes the tag qwen3:30b-a3b-instruct-2507-q4_K_M
[[TABLE:models]]

## 3.3 Platform and meter

All measurements ran on one rented NVIDIA A100-PCIE-40GB (250 W power limit, driver 615.78.08) with Ollama 0.40.22 [@ollama], temperature 0, seed 42 and a context window of 8,192 tokens. Thinking mode was switched off for the five models that offer it, so that answer lengths are comparable. Energy was read from the GPU's cumulative board-energy counter through NVML. The net energy of a measurement block is the counter difference minus the model's settled loaded-idle power multiplied by the block duration; idle power was 42–45 W for every model. Net energy isolates the energy caused by serving a request; the idle power of a GPU that is switched on but not serving is a property of the deployment, not of the model, and is reported separately. Requests were served one at a time, without batching.

Before any study data, the meter was validated on this card with the unchanged scripts of the companion study [@paper1]. Power rose monotonically with load (64 to 240 W) and with duty cycle (42 to 229 W); requests drew 4.4–5.4 times the loaded idle power; the counter agreed with integrated 50 ms power samples within 0.6%; and net energy per request for the two reference models (39.6 and 69.2 J) was within 3% and 6% of the values measured on the companion study's cards. A smoke test on two models then showed that blocks shorter than 0.5 s read about 19% low, because the counter updates only every 0.11 s, whereas blocks of 3 s or more agreed with integrated power within 3% in the median. The minimum block length was therefore enforced for every benchmark block (Section 3.7).

## 3.4 Tasks and grading

The 800 items comprise 200 each from GSM8K (grade-school mathematics), MMLU (multiple choice), SQuAD (extractive question answering) and MBPP (Python programming) [@gsm8k; @mmlu; @squad; @mbpp], sampled once with a fixed seed and frozen. Every model received the same items in the same order with the same instruction to finish with an "Answer:" line (code: a fenced block). Output caps were 1,024, 512, 256 and 768 tokens respectively. Grading used one script for all models: exact numerical match for GSM8K, exact letter for MMLU, token F1 ≥ 0.5 against any reference for SQuAD, and execution of all test assertions in an isolated process with a 10 s timeout for MBPP. The MBPP harness passes all 200 reference solutions and fails empty answers. The rules are deliberately strict about format, because an answer that an application cannot parse is not useful to it; Section 4.3 reports how much this choice affects the comparison.

## 3.5 Measurement

Coefficient calibration used 18 blocks per model: prompt lengths of about 64, 1,024 and 4,096 tokens, output caps of 16, 128 and 512 tokens, and two filler texts. Equation (1) was fitted by least squares with block-bootstrap confidence intervals (2,000 resamples). For the benchmark, each item formed one block: a warm-up request, then the same request repeated until at least 3 s had passed. Each request carried a unique identifier, so no prompt cache could be reused. E_{m,i} is the net block energy divided by the number of requests. A frozen 10% of items (80 per model) were measured a second time at the end of each model's run to estimate repeatability with ICC(2,1) [@shrout]. Models were run one at a time; the run took 16.7 hours for 12,320 benchmark blocks.

## 3.6 Selection policies

The 800 items were split 50/50 into a calibration half and a test half, stratified by task, before any data were seen. Every policy was fitted on the calibration half and evaluated only on the test half. Always-large uses the model with the highest calibration accuracy. Always-small uses the smallest model in the pool, ministral-3:3b. Catalogue-GMES uses the top model by the H1 catalogue score. DGMES applies the production prompt-feature weights of the earlier prototype to the measured speed, latency, context and price of each model, prompt by prompt. The task-aware smallest-adequate policy chooses, for each task, the lowest-energy model whose calibration accuracy is within 5 percentage points (pp) of the best. The agreement cascade uses, per task, the two lowest-energy adequate models and escalates to always-large when their answers differ. An oracle that picks the cheapest correct model for each item is reported only as a bound.

## 3.7 Preregistration, deviations and statistics

The hypotheses, model pool, items, grading rules, split, decision rules and the analysis script were written down and frozen with SHA-256 hashes on 18 December 2026, before any GPU data existed [@nosek]; the analysis was run once on the complete data. The preregistration was not deposited on a public registry before data collection; its integrity rests on the hashes, which are listed with the frozen files in the reproducibility bundle so that reviewers can check that the analysed code and rules are the frozen ones. Two procedural deviations occurred, both before any benchmark data. D1: because the instance's disk was too small for the pool, models were stored in memory and downloaded one at a time; no download overlapped a measurement. D2: after the smoke test showed the short-block bias (Section 3.3), the cap of five requests per benchmark block was raised to 200 so that every block reached the preregistered minimum of 3 s; no block in the study was shorter.

Confidence intervals for the preregistered tests are percentile intervals from 2,000 bootstrap resamples of items within task [@efron]. Kendall's τ and Spearman's ρ are computed across the 14 models. Resampling items describes the measurement uncertainty in each model's energy and accuracy; it does not describe the uncertainty that comes from which 14 models were studied. For the rank-correlation hypotheses we therefore also report model-level inference: a one-sided permutation test across models and a percentile interval from resampling models (2,000 resamples). Three further analyses were added after the results were known, in response to review: the multi-criteria analysis with energy excluded from the inputs (Section 4.6), the model-level inference above, and a bound on the effect of the format rules (Section 4.3). These and all other analyses not in the preregistration are labelled exploratory, and none changes a preregistered verdict.

# 4. Results

## 4.1 Completeness and repeatability

All 14 models loaded fully on the GPU and completed all 880 blocks (800 items plus 80 retest items), with no failed requests. Every block lasted at least 3 s; the largest block used 74 requests. Retest repeatability was high: ICC(2,1) of per-request energy ranged from 0.87 (gemma3:4b) to 0.99 (gemma3:27b), and the median difference between the two passes was 1.8–4.9%. Larger differences came from answers of a different length on the second pass, since each request carries a new identifier: the change in energy correlated with the change in output tokens at r = 0.94–1.00 in every model (exploratory). When the output length was identical, the median difference was 1.0–3.4%.

## 4.2 Energy coefficients by model

Equation (1) fitted every model with R^{2} between 0.994 and 0.9999 (Table 4). An output token cost 22–41 times as much as an input token. The per-token decode cost c_{d} rose almost linearly with active parameters, from 0.78–0.81 J for the 3B dense models to 5.42 J for qwen3:32b (Figure 2). The two MoE models cost 0.74–0.90 J per output token, the same as the 3–4B dense models and four to seven times less than the dense 24–32B models. Across the pool, c_{d} correlated with active parameters at ρ = 0.94 (one-sided p < 0.001; H4a supported) but with total parameters only at ρ = 0.50. The interaction term was small: at 4,096 tokens of context it changed the cost of an output token by −4% to +22%, and by less than 10% for ten of the 14 models.

Two checks support these coefficients. llama3.2:3b, the only model also measured in the companion study, gave c_{d} = 0.782 J (95% CI 0.747–0.823) against 0.780 J on a different A100 there. Fitting the same model to the 800 benchmark blocks of each model, which have real prompts and free-length answers, reproduced the calibration c_{d} within 5% for 13 of the 14 models (exploratory). The exception, gemma4:26b, ended every calibration answer within 56 tokens, so its c_{d} is the least precise (CI 0.53–1.09 J); the benchmark estimate, 0.85 J, lies inside that interval.

CAPTION Table 4: Energy coefficients from the calibration grid (95% block-bootstrap CIs)
[[TABLE:coef]]

[[FIG:fig4_cd_params.png|11.5]]

CAPTION Figure 2: Energy per output token against parameters. Dense models (circles) follow a near-linear trend in parameters; the two mixture-of-experts models (filled triangles at active parameters, open triangles at total parameters) cost as much per token as the 3–4B dense models. Bars are 95% CIs

## 4.3 Measured energy and accuracy

Energy per correct answer varied 7.4-fold across the pool, from 117 J (llama3.2:3b) to 869 J (gemma3:27b), while pooled accuracy varied only from 0.705 to 0.896 (Table 5). The accuracy–energy Pareto front contains three models (Figure 3): llama3.2:3b, the cheapest and least accurate; qwen3:30b-a3b; and gemma4:26b, the most accurate model in the pool and the fifth cheapest per correct answer. Every other dense model is dominated by one of these. One of the two MoE models lies on the front in every one of the four tasks. The large dense models bought little accuracy at high cost: qwen3:32b and gemma3:27b were 2 pp less accurate than gemma4:26b and spent 3.5–4 times as much per correct answer.

Answer length mattered as much as per-token cost. granite4.2:8b and llama3.1:8b have the same size and similar c_{d} (1.66 and 1.45 J), but granite wrote twice as many tokens (240 against 116 on average) and spent 2.3 times as much energy per request. On SQuAD, mean answer length ranged from 8 tokens (gemma3:12b) to 143 (phi4:14b). Task mattered as well: a SQuAD request cost 21–367 J and a GSM8K request 155–1,148 J. On SQuAD a 4B model came within 3.5 pp of the best model for 31 J per request; on MBPP the 3B models were about 30 pp behind.

Format following affected accuracy differently across models. The grader reads the text after the last "Answer:" line and otherwise falls back to the last line; phi4:14b, for example, often answered SQuAD questions in full paragraphs, which lowered its SQuAD accuracy to 0.68. To bound the effect of the strict rules we counted every answer that broke the format rule as correct, as a perfectly lenient grader would (exploratory). Accuracy rose by up to 12 pp (llama3.2:3b, whose answers broke the rule in 27% of items) and the accuracy ranking changed noticeably (τ = 0.72 between strict and lenient rankings). The energy comparison did not: the ranking by energy per correct answer was nearly unchanged (τ = 0.98), the Pareto front and the recommended model were the same, and the spread in energy per correct answer widened from 7.4- to 8.6-fold. Energy differences between models are much larger than the accuracy that format rules can move (Supplementary Appendix C).

CAPTION Table 5: Measured accuracy and energy, pooled over 800 items, sorted by energy per correct answer. Asterisks mark the three models on the accuracy–energy Pareto front
[[TABLE:measured]]

[[FIG:fig2_pareto.png|11.5]]

CAPTION Figure 3: Accuracy against energy per correct answer for the 14 models. The dashed line is the Pareto front; the two mixture-of-experts models (triangles) are on it

## 4.4 Do catalogue scores and prices track energy?

Table 6 summarises the hypothesis tests at two levels of inference. At the measurement level, the catalogue score, computed in GMES form from price and context, agreed with energy per correct answer at τ = 0.21 (item-bootstrap 95% CI 0.19–0.23), so H1 meets its preregistered rule: for these 14 models the association is positive but weak, and measurement noise does not explain it. At the model level the evidence is insufficient. A permutation test across models gives p = 0.17, and resampling models gives an interval of −0.27 to 0.70, so the data do not establish that catalogue scores track energy across models in general (exploratory). H1 is therefore not evidence that catalogue scores predict energy efficiency. Figure 4 shows why the association is weak. The model with the lowest energy per correct answer, llama3.2:3b, is ranked 12th of 14 by the catalogue score, and qwen3.5:9b is ranked second by the catalogue, on its long context and low price, but tenth by measured energy. The catalogue's top choice, gemma4:26b, is a good choice, but for a reason the score does not contain: it is the most accurate model.

A composite that adds locally measured speed and latency to the same context and price terms agreed far better, at τ = 0.65, and this held at both levels (item-bootstrap CI 0.60–0.67, H1b supported; model-level interval 0.29–0.90, permutation p < 0.001, exploratory). Measuring speed and latency on the deployment hardware therefore recovers much of the energy ranking; public catalogue attributes alone do not.

Listed output price was unrelated to measured energy per output token (ρ = 0.15, one-sided p = 0.30; H2 not supported). Input price against c_{p} gave ρ = 0.20 and output price against E_{correct} ρ = 0.08 (exploratory). llama3.2:3b has the highest listed output price in the pool and the lowest energy per correct answer; qwen3:32b has a similar price and spends 6.5 times as much. Prices reflect providers, hosting and market positioning, not the energy of a model on a given GPU.

CAPTION Table 6: Results of the preregistered tests at the measurement level (preregistered decision rule, items resampled) and, for the rank-correlation hypotheses, at the model level (exploratory, models resampled)
[[TABLE:hyp]]

[[FIG:fig3_ranks.png|16]]

CAPTION Figure 4: Rank by score against rank by measured energy per correct answer. Left: catalogue score from public price and context. Right: composite with locally measured speed and latency. The dotted line marks perfect agreement

## 4.5 Per-token labels and model size

Ranking models by c_{d} and by E_{correct} agreed only at τ = 0.69 (item-bootstrap CI 0.69–0.74), below the preregistered threshold of 0.8 (H3 supported for this pool). The model-level interval, 0.46–0.90, includes 0.8, so whether per-token and per-answer rankings diverge this much across models in general remains open (exploratory). Within the pool the mechanism is clear. gemma4:26b has the lowest c_{d} in the pool but ranks fifth by energy per correct answer because it writes long answers (221 tokens on average); granite4.2:8b and llama3.1:8b are close in c_{d} but 2.3-fold apart per answer. A per-token energy label can therefore misrank models for a user who pays per answer.

Smaller models often cost more per correct answer. With size measured by active parameters, 9–15 of 87 model pairs per task had the smaller model significantly more expensive per correct answer; with total parameters, 23–32 of 89 pairs per task. Such reversals occurred in all four tasks (H4b, and with H4a, H4 supported). Pooled, gemma3:4b cost more per correct answer than llama3.1:8b and mistral-nemo:12b, and qwen3.5:9b cost more than gemma3:12b in every task. "Choose the smallest model" is not an energy rule.

## 4.6 Multi-criteria selection with and without energy as an input

The preregistered multi-criteria analysis ranked the models on six measured criteria: energy per correct answer, accuracy, speed, latency, price and context. Because energy per correct answer is both an input and the quantity the selection should find, agreement among methods on an energy-efficient model in that analysis is partly circular. We therefore separate two questions (Table 7; exploratory). The first is a validation question: do the methods choose energy-efficient models when energy is not an input, and do their rankings agree with measured energy per correct answer checked afterwards? The second is a decision question: what do the methods choose when a decision-maker includes energy per correct answer as an explicit criterion? Both use the same five methods (SAW with min–max, log and rank normalisation; TOPSIS; VIKOR), the same 10,000 Dirichlet weightings for SMAA-2 and the same stability grid.

With catalogue criteria only (price and context), the methods agreed closely with each other (τ = 0.89–0.98 between their rankings) and four of five chose gemma4:26b. Their rankings were nevertheless unrelated to measured energy (τ = 0.18–0.24, model-level p = 0.13–0.20), and a model on the accuracy–energy Pareto front ranked first under only 33–68% of weightings. Catalogue-based rankings on this pool were thus stable but uninformative about energy.

With operational criteria measured on the deployment hardware but no energy measurement (accuracy, speed, latency and context), four methods chose gemma4:26b and TOPSIS chose qwen3:30b-a3b; both lie on the Pareto front, and a front model ranked first under 94–100% of weightings. Although energy was not an input, the methods' rankings agreed with measured energy per correct answer at τ = 0.41–0.69 (model-level p ≤ 0.024). Adding price as a fifth criterion produced the same winner under all five methods and weaker agreement with energy (τ = 0.25–0.57). A decomposition shows where the energy information comes from. Speed and latency alone tracked energy closely (τ = 0.69–0.74) but chose the cheapest and least accurate model, llama3.2:3b; accuracy and context alone ran against energy (τ = −0.27 to −0.22) and chose the most accurate model. Combining them led to models that are both accurate and efficient. Speed is not independent of energy, since decode energy is approximately power multiplied by decode time; it is a cheaper measurement on the same hardware that carries much of the same information, which is exactly the information a public catalogue lacks.

When energy per correct answer is included as a decision criterion, all five methods chose gemma4:26b, which ranked first under 47–84% of weightings and in the top three under 70–96%; any single weight could be changed between 0 and 0.48 from its base of 1/6 without changing the winner, and accuracy or context could be raised to 1. With energy and accuracy as the only criteria, the choice divided between gemma4:26b and qwen3:30b-a3b, the two most accurate models on the Pareto front. These results describe the consequences of a decision-maker's weighting; they are not independent evidence that measured inputs identify efficient models, which is what the validation question above provides.

The earlier catalogue had produced four different winners from five methods (Supplementary Appendix A), but it covered a different set of models and had data-quality problems, so it is not a like-for-like comparison. On the same 14 models, what measurement changed was not the stability of the ranking but its validity.

CAPTION Table 7: Multi-criteria selection with energy excluded from the inputs (validation) and included (decision analysis). τ with −E_{correct} is computed after ranking, with a one-sided model-level permutation p; all analyses exploratory
[[TABLE:mcdm]]

## 4.7 Selection policies and the cascade break-even

On the calibration half, the most accurate model, and hence always-large, was gemma4:26b; the catalogue score also chose gemma4:26b, so catalogue-GMES equals always-large. The task-aware policy chose qwen3:30b-a3b for GSM8K, SQuAD and MBPP and gemma4:26b for MMLU. DGMES sent 609 of 800 prompts to llama3.2:3b, the fastest model, and the rest to gemma4:26b. Table 8 and Figure 5 give the test-half results.

The break-even rule of Equation (3) predicted the sign of every cascade outcome (H5 supported, 4 of 4 tasks). In the preregistered cascade, the large model was itself one of the two cheapest adequate models in two tasks, so q^{*} was negative in three tasks and small (0.09) in the fourth, against observed escalation rates of 0.03–1.00. The rule predicted losses everywhere, and the cascade spent 175% more than always-large. An exploratory cascade of the two cheapest models overall also had the predicted sign in all four tasks, including the only predicted saving: on MMLU, q^{*} = 0.62 against q = 0.31, and the cascade saved 18.6% at a cost of 3 pp accuracy. Because two programs from different models almost never match exactly, the agreement check escalated 89–100% of MBPP items; agreement cascades suit tasks with short canonical answers.

H6 was not supported, for two reasons. The task-aware policy saved 12.0% of energy (CI 8.6–15.2%) but its accuracy change of −3.0 pp had a lower bound of −5.25 pp, just outside the −5 pp guard. Most of the loss came from MBPP, where qwen3:30b-a3b was within 5 pp of gemma4:26b on the calibration half but 7 pp behind on the test half. Second, DGMES saved more energy than the task policy, 48.9%, contrary to the prediction, but only by giving up 17.3 pp of accuracy: its weights contain no accuracy term, so its saving is the saving of choosing a weaker model. Always-small behaved similarly (31.5% saving, −15.0 pp). Tighter adequacy margins of 1–3 pp selected qwen3:32b for MMLU and spent about 80% more than always-large (exploratory). The oracle shows large headroom, a 56% saving with 7 pp higher accuracy, but none of the realistic policies came close to it.

CAPTION Table 8: Selection policies on the test half (400 items); savings and accuracy changes relative to always-large, with 95% CIs
[[TABLE:policies]]

[[FIG:fig5_policies.png|16]]

CAPTION Figure 5: Energy saving and accuracy change of each policy against always-large on the test half. Bars are 95% CIs; the dashed line marks the preregistered accuracy guard. The oracle (open circle) is a bound, not a policy

# 5. Discussion

## 5.1 What the results mean for model selection

The central result is negative for catalogue-based selection. The attributes that catalogues publish, price and context, and the attribute users often reach for, model size, carried little information about the energy a model spends per correct answer. Price did not track energy at all. The catalogue composite was weakly associated with energy for the models we measured, and we could not show that even this weak association holds across models in general. This is not a failure of multi-criteria methods as such. With catalogue inputs the methods were consistent with one another; they were simply consistent about information that does not reflect energy. Given operational measurements from the deployment hardware, and still no energy measurement, the same methods chose models on the accuracy–energy front. For model selection, the useful question is therefore not which weighting scheme to adopt but which quantities to measure.

The accounting model explains where the energy goes. Per-token cost follows active parameters, which is why the MoE models cost as much per token as 3–4B dense models while coming within 1 pp of, or exceeding, the accuracy of the 24–32B ones. Answer length then multiplies that cost, which is why per-token labels misrank models. Accuracy divides it, which is why the cheapest model per request is not always the cheapest per correct answer. Each term can reverse a ranking, and none of them appears in a catalogue. Energy per correct answer combines all three and is the quantity that should be reported when a model is called efficient.

## 5.2 Relation to energy-aware routing

The results complement rather than contradict energy-aware routing [@greenserv; @guide; @pearl; @measuredjoules]. Those systems show that per-query routing informed by energy can reduce consumption, and the oracle bound in our data, a 56% saving with higher accuracy, confirms that the headroom exists. Our results add three cautions. First, the baseline matters. An efficient MoE model removed most of the energy gap between large and small models: the most accurate model in our pool was also one of the cheapest, and policies that routed away from it either lost accuracy or spent more. Routers evaluated against random routing or against a large dense model can report savings that would shrink against the best single model, so we suggest that energy-aware routers report that comparison as well. Second, the inputs matter. Routing on catalogue attributes inherits their weak relation to energy, whereas measured accuracy, latency and throughput carry most of the needed information. Third, a cascade has a computable break-even point. Its inputs are energies that any operator can measure on a calibration sample, and its sign was right in every task, including the one case where a cascade did save energy. Finally, our own prompt-conditioned weighting failed in an instructive way: DGMES saved energy by trading away accuracy it does not observe. A selection rule needs an accuracy term, or an accuracy constraint, before it can be called efficient.

## 5.3 Implications for sustainable inference

The differences between models are large relative to the levers usually discussed for sustainable AI. Answering one million questions of this mix correctly would take about 33 kWh of GPU-board energy with llama3.2:3b, 41 kWh with qwen3:30b-a3b, 60 kWh with gemma4:26b and 241 kWh with gemma3:27b, so among the three models with accuracy of 0.87–0.90 model choice alone changes energy four- to six-fold, and across the pool more than seven-fold. For comparison, the best realistic routing policy saved 12%. These figures are board energy on one A100 in single-request serving. Full-system energy is higher once host, memory, networking and cooling are included, batching would lower the energy per request, and the carbon emissions depend on the electricity supplying the data centre, so the absolute values should not be read as a footprint. The relative result is the one that transfers: on a given server, choosing a model by energy per correct answer on the target task can reduce inference energy several-fold at little or no cost in accuracy, while choosing by catalogue attributes may not reduce it at all. Because energy per correct answer, accuracy and answer length can be measured in a few GPU-hours per candidate, the measurement itself has a small footprint compared with a deployment that serves millions of requests.

## 5.4 Implications for practitioners

Table 9 turns the results into a decision procedure for choosing a model on energy grounds, and Table 10 into a checklist for reporting an "efficient" model.

CAPTION Table 9: Decision procedure for choosing a language model on energy grounds
| Step | Action | Why (evidence) |
|---|---|---|
| 1 | Use catalogues only to build a candidate list (licence, context, memory fit), not to rank | Catalogue score τ = 0.21, not established across models; price unrelated to energy (Section 4.4) |
| 2 | Include mixture-of-experts candidates and compare by active, not total, parameters | Per-token cost follows active parameters (ρ = 0.94 vs 0.50) |
| 3 | Measure energy per correct answer on a sample of your own task, on your own hardware, with a validated meter and blocks of at least 3 s; if no meter is available, measure throughput and latency on that hardware | Rankings change with task and answer length; short blocks read low; measured speed and latency track energy (Sections 3.3, 4.3, 4.6) |
| 4 | Check answer length and format compliance, not only accuracy | Verbosity doubled energy at equal size; format rules moved accuracy by up to 12 pp |
| 5 | Choose the model on the accuracy–energy Pareto front that meets your accuracy target | 3 of 14 models were on the front |
| 6 | Before deploying a cascade, compute q^{*} from calibration energies; deploy only if the expected escalation rate is clearly below it | The rule predicted every cascade outcome (H5) |
| 7 | Evaluate any routing policy on held-out items against the most efficient single model, with an accuracy constraint | DGMES saved 49% by losing 17 pp; the task policy saved 12% against an efficient baseline (H6) |

CAPTION Table 10: Reporting checklist for claims that a model or policy is energy-efficient
| Item | What to report |
|---|---|
| Boundary | What the meter measures (GPU board, node, facility), how idle power is handled, and what is excluded |
| Meter validation | Agreement with an independent power measurement; minimum block length |
| Metric | Energy per correct answer, with accuracy and mean output length; not only energy per token |
| Setting | Hardware, runtime and version, quantisation, batching, decoding settings, thinking mode |
| Task | Items, grading rule and format-failure rate |
| Uncertainty | Confidence intervals, repeatability (retest), and whether inference is about the measured models or about models in general |
| Policies | Held-out evaluation, baseline choice (including the best single model) and accuracy guard |

## 5.5 Limitations and generalisation

The study used one GPU type, one serving runtime, 4-bit quantisation and single-request serving; energy coefficients will differ on other hardware, and relative rankings may change with batch serving, which we did not test. The pool of 14 models was selected from open-weight models that fit on one 40 GB GPU and appear in a public catalogue; it does not represent larger models, proprietary API models or the open-model ecosystem, and with 14 models the model-level intervals are wide. The item-level intervals of H1 and H3 therefore describe these models, and only H1b was supported at both levels. Prices come from a single public snapshot and change over time. Each task contributed 100 test items to the policy evaluation, so a single task's accuracy difference has a standard error of about 4 pp, and the MBPP gap that decided H6 is within that noise. The cascade used exact answer agreement, as preregistered; semantic or test-based agreement could escalate less. The grading rules are strict about format; this changed accuracy rankings but not the energy comparison. The boundary is the GPU board, so host, cooling and embodied energy are excluded, and no carbon estimate is made. The preregistration was hashed but not publicly registered before data collection. The multi-criteria validation, the model-level inference and the grading bound were added after the results were known. Finally, the earlier catalogue is no longer available, so its audit in Supplementary Appendix A cannot be repeated by others.

# 6. Conclusion

Catalogue attributes did not identify the language models that spend the least energy per correct answer. A composite score of public price and context was weakly associated with measured energy for the models studied, and not demonstrably so across models; price did not track energy; and smaller models were often more expensive per answer. Per-token energy followed active parameters, so the two mixture-of-experts models were among both the most accurate and the cheapest. Multi-criteria methods reached energy-efficient choices only when they were given locally measured operational data, even without an energy measurement; given catalogue data, they agreed with each other but not with energy. A closed-form break-even rule predicted when a cascade would save energy, but against an efficient single model, realistic selection policies either lost accuracy or spent more. For sustainable inference, the practical lesson is to measure energy per correct answer, or at least throughput and accuracy, on the target task and hardware, and to treat catalogue scores as a starting list, not a ranking.

@DECLARATIONS
