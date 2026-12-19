"""Reference entries, in the R2 manuscript's style. Old entries are copied verbatim from the R2 list
(only the ones still cited are used). New entries were checked against arXiv, ACL Anthology, DBLP or
the publisher record on 18 Dec 2026. Numbering follows first citation in the new text."""

OLD = {  # verbatim from the R2 reference list
    "zhao2023": "Zhao WX, Zhou K, Li J, Tang T, Wang X, Hou Y, Min Y, Zhang B, Zhang J, Dong Z, Du Y, Yang C, Chen Y, et al. (2023) A Survey of Large Language Models. arXiv:2303.18223.",
    "sahoo2024": "Sahoo P, Singh AK, Saha S, Jain V, Mondal S, Chadha A (2024) A Systematic Survey of Prompt Engineering in Large Language Models: Techniques and Applications. arXiv:2402.07927.",
    "schulhoff2024": "Schulhoff S, Ilie M, Balepur N, et al. (2024) The Prompt Report: A Systematic Survey of Prompt Engineering Techniques. arXiv:2406.06608.",
    "chen2023": "Chen B, Zhang F, Nguyen A, et al. (2023) Unleashing the Potential of Prompt Engineering in Large Language Models: A Comprehensive Review. arXiv:2310.14735.",
    "wei2022": "Wei J, Wang X, Schuurmans D, Bosma M, Ichter B, Xia F, Chi E, Le QV, Zhou D (2022) Chain-of-Thought Prompting Elicits Reasoning in Large Language Models. In: Advances in Neural Information Processing Systems (NeurIPS), vol 35.",
    "yao2023": "Yao S, Zhao J, Yu D, Du N, Shafran I, Narasimhan K, Cao Y (2023) ReAct: Synergizing Reasoning and Acting in Language Models. In: International Conference on Learning Representations (ICLR).",
    "kojima2022": "Kojima T, Gu SS, Reid M, Matsuo Y, Iwasawa Y (2022) Large Language Models are Zero-Shot Reasoners. In: Advances in Neural Information Processing Systems (NeurIPS), vol 35.",
    "schwartz2020": "Schwartz R, Dodge J, Smith NA, Etzioni O (2020) Green AI. Communications of the ACM 63(12):54–63.",
    "strubell2019": "Strubell E, Ganesh A, McCallum A (2019) Energy and Policy Considerations for Deep Learning in NLP. In: Proceedings of the 57th Annual Meeting of the Association for Computational Linguistics (ACL), pp 3645–3650.",
    "verdecchia2023": "Verdecchia R, Sallou J, Cruz L (2023) A Systematic Review of Green AI. WIREs Data Mining and Knowledge Discovery 13(4).",
    "henderson2020": "Henderson P, Hu J, Romoff J, Brunskill E, Jurafsky D, Pineau J (2020) Towards the Systematic Reporting of the Energy and Carbon Footprints of Machine Learning. Journal of Machine Learning Research 21(248):1–43.",
    "patterson2021": "Patterson D, Gonzalez J, Le QV, Liang C, Munguia LM, Rothchild D, So DR, Texier M, Dean J (2021) Carbon Emissions and Large Neural Network Training. arXiv:2104.10350.",
    "lin2024awq": "Lin J, Tang J, Tang H, Yang S, Dang X, Han S (2024) AWQ: Activation-Aware Weight Quantization for Large Language Models. In: Proceedings of the Machine Learning and Systems Conference (MLSys).",
    "codecarbon": "Schmidt V, Goyal K, Joshi A, Feld B, Conell M, Laskaris N, Blank D, Wilson J, Friedler SA, Luccioni AS (2021) CodeCarbon: Estimate and Track Carbon Emissions from Machine Learning Computing. Zenodo. https://doi.org/10.5281/zenodo.4658424.",
    "canovas2024": "Cánovas Izquierdo JL, Cabot J (2024) Green Prompt Engineering for Sustainable Generative AI. Journal of Systems and Software 215:112143. https://doi.org/10.1016/j.jss.2024.112143.",
    "sathiya2026": None,  # filled from the R2 list at build time (long DOI)
    "kumari2026": "Kumari P, Deb N (2026) Sustainability Analysis of Prompt Strategies for SLM-Based Automated Test Generation. arXiv:2604.02761.",
    "mamun2026": "Mamun MAA, Nath S, Uddin G, Deb N (2026) Evaluating the Environmental Impact of Using SLMs and Prompt Engineering for Code Generation. arXiv:2604.02776.",
    "rubei2025": None,
    "heinbach2025": "Heinbach C, Hernandez Granados JR, Wiffel P (2025) Eco-Prompt Engineering: A Design Science Approach to Sustainable Chatbot Use in Logistics Operations. In: INFORMATIK 2025 – The Wide Open, pp 1549–1561. https://doi.org/10.18420/inf2025_139.",
    "gupta2025": "Gupta A (2025) GREEN-CODE: Optimizing Energy Efficiency in Large Language Models for Code Generation. arXiv:2501.11006.",
    "caravaca2025": "Caravaca F, Cuevas Á, Cuevas R (2025) From Prompts to Power: Measuring the Energy Footprint of LLM Inference. arXiv:2511.05597.",
    "demartino2025": "De Martino V, Zadenoori MA, Franch X, Ferrari A (2025) Green Prompt Engineering: Investigating the Energy Impact of Prompt Design in Software Engineering. arXiv:2509.22320.",
    "liu2026": "Liu YY, Zheng Z, Zhang F, Feng JC, Fu YY, Zhai JD, He BS, Zhang X, Du XY (2026) A Comprehensive Taxonomy of Prompt Engineering Techniques for Large Language Models. Frontiers of Computer Science 20(3):2003601. https://doi.org/10.1007/s11704-025-50058-z.",
    "pryzant2023": None,
    "chang2024": "Chang K, Xu S, Wang C, Luo Y, Liu X, Xiao T, Zhu J (2024) Efficient Prompting Methods for Large Language Models: A Survey. arXiv:2404.01077.",
    "li2025survey": "Li W, Wang X, Li W, Jin B (2025) A Survey of Automatic Prompt Engineering: An Optimisation Perspective. arXiv:2502.11560.",
    "jiang2023llmlingua": None,
    "jiang2024long": None,
    "pan2024": None,
    "brown2020": None,
    "raffel2020": "Raffel C, Shazeer N, Roberts A, Lee K, Narang S, Matena M, Zhou Y, Li W, Liu PJ (2020) Exploring the Limits of Transfer Learning with a Unified Text-to-Text Transformer. Journal of Machine Learning Research 21(140):1–67.",
    "wolf2020": None,
    "tiktoken": "OpenAI (2023) tiktoken: Fast BPE Tokenizer for OpenAI Models. GitHub Repository. https://github.com/openai/tiktoken.",
    "reimers2019": None,
    "touvron2023": "Touvron H, Martin L, Stone K, Albert P, Almahairi A, Babaei Y, Bashlykov N, Batra S, Bhargava P, Bhosale S, et al. (2023) Llama 2: Open Foundation and Fine-Tuned Chat Models. arXiv:2307.09288.",
}
# entries whose full text is long: taken verbatim from the R2 list by their old number
OLD_BY_NUMBER = {"sathiya2026": 24, "rubei2025": 27, "pryzant2023": 33, "jiang2023llmlingua": 36,
                 "jiang2024long": 37, "pan2024": 38, "brown2020": 39, "wolf2020": 46, "reimers2019": 48}

NEW = {
    "poddar2025": "Poddar S, Koley P, Misra J, Podder S, Balani N, Ganguly N, Ghosh S (2025) Brevity is the Soul of Sustainability: Characterizing LLM Response Lengths. arXiv:2506.08686.",
    "johnson2026a": "Johnson W (2026) Compression Method Matters: Benchmark-Dependent Output Dynamics in LLM Prompt Compression. arXiv:2603.23527.",
    "johnson2026b": "Johnson W (2026) The Compression Paradox in LLM Inference: Provider-Dependent Energy Effects of Prompt Compression. arXiv:2603.23528.",
    "niu2025": "Niu C, Zhang W, Li J, Zhao Y, Wang T, Wang X, Chen Y (2025) TokenPowerBench: Benchmarking the Power Consumption of LLM Inference. arXiv:2512.03024.",
    "nayab2024": "Nayab S, Rossolini G, Simoni M, Saracino A, Buttazzo G, Manes N, Giacomelli F (2024) Concise Thoughts: Impact of Output Length on LLM Reasoning and Cost. arXiv:2407.19825.",
    "wilkins2024": "Wilkins G, Keshav S, Mortier R (2024) Offline Energy-Optimal LLM Serving: Workload-Based Energy Models for LLM Inference on Heterogeneous Systems. arXiv:2407.04014.",
    "xu2023recomp": "Xu F, Shi W, Choi E (2023) RECOMP: Improving Retrieval-Augmented LMs with Compression and Selective Augmentation. arXiv:2310.04408.",
    "patel2024": "Patel P, Choukse E, Zhang C, Shah A, Goiri Í, Maleki S, Bianchini R (2024) Splitwise: Efficient Generative LLM Inference Using Phase Splitting. In: Proceedings of the 51st Annual International Symposium on Computer Architecture (ISCA). arXiv:2311.18677.",
    "samsi2023": "Samsi S, Zhao D, McDonald J, Li B, Michaleas A, Jones M, Bergeron W, Kepner J, Tiwari D, Gadepally V (2023) From Words to Watts: Benchmarking the Energy Costs of Large Language Model Inference. In: 2023 IEEE High Performance Extreme Computing Conference (HPEC). arXiv:2310.03003.",
    "luccioni2024": "Luccioni AS, Jernite Y, Strubell E (2024) Power Hungry Processing: Watts Driving the Cost of AI Deployment? In: Proceedings of the 2024 ACM Conference on Fairness, Accountability, and Transparency (FAccT), pp 85–99. https://doi.org/10.1145/3630106.3658542.",
    "dodge2022": "Dodge J, Prewitt T, Tachet des Combes R, Odmark E, Schwartz R, Strubell E, Luccioni AS, Smith NA, DeCario N, Buchanan W (2022) Measuring the Carbon Intensity of AI in Cloud Instances. In: Proceedings of the 2022 ACM Conference on Fairness, Accountability, and Transparency (FAccT), pp 1877–1894. https://doi.org/10.1145/3531146.3533234.",
    "radovanovic2023": "Radovanović A, Koningstein R, Schneider I, Chen B, Duarte A, Roy B, Xiao D, Haridasan M, Hung P, Care N, Talukdar S, Mullen E, Smith K, Cottman M, Cirne W (2023) Carbon-Aware Computing for Datacenters. IEEE Transactions on Power Systems 38(2):1270–1280.",
    "li2023selective": "Li Y, Dong B, Guerin F, Lin C (2023) Compressing Context to Enhance Inference Efficiency of Large Language Models. In: Proceedings of the 2023 Conference on Empirical Methods in Natural Language Processing (EMNLP), Singapore, pp 6342–6353. https://doi.org/10.18653/v1/2023.emnlp-main.391.",
    "greening2000": "Greening LA, Greene DL, Difiglio C (2000) Energy Efficiency and Consumption — the Rebound Effect — a Survey. Energy Policy 28(6–7):389–401. https://doi.org/10.1016/S0301-4215(00)00021-5.",
    "khazzoom1980": "Khazzoom JD (1980) Economic Implications of Mandated Efficiency in Standards for Household Appliances. The Energy Journal 1(4):21–40.",
    "sullivan2019": "Sullivan WG, Wicks EM, Koelling CP (2019) Engineering Economy, 17th edn. Pearson, Hoboken, NJ.",
    "watson2010": "Watson RT, Boudreau MC, Chen AJ (2010) Information Systems and Environmentally Sustainable Development: Energy Informatics and New Directions for the IS Community. MIS Quarterly 34(1):23–38.",
    "shrout1979": "Shrout PE, Fleiss JL (1979) Intraclass Correlations: Uses in Assessing Rater Reliability. Psychological Bulletin 86(2):420–428.",
    "holm1979": "Holm S (1979) A Simple Sequentially Rejective Multiple Test Procedure. Scandinavian Journal of Statistics 6(2):65–70.",
    "mcnemar1947": "McNemar Q (1947) Note on the Sampling Error of the Difference Between Correlated Proportions or Percentages. Psychometrika 12(2):153–157.",
    "wilcoxon1945": "Wilcoxon F (1945) Individual Comparisons by Ranking Methods. Biometrics Bulletin 1(6):80–83.",
    "efron1993": "Efron B, Tibshirani RJ (1993) An Introduction to the Bootstrap. Chapman & Hall, New York.",
    "rajpurkar2016": "Rajpurkar P, Zhang J, Lopyrev K, Liang P (2016) SQuAD: 100,000+ Questions for Machine Comprehension of Text. In: Proceedings of the 2016 Conference on Empirical Methods in Natural Language Processing (EMNLP), pp 2383–2392.",
    "cobbe2021": "Cobbe K, Kosaraju V, Bavarian M, Chen M, Jun H, Kaiser L, Plappert M, Tworek J, Hilton J, Nakano R, Hesse C, Schulman J (2021) Training Verifiers to Solve Math Word Problems. arXiv:2110.14168.",
    "steiger1980": "Steiger JH (1980) Tests for Comparing Elements of a Correlation Matrix. Psychological Bulletin 87(2):245–251.",
    "williams1959": "Williams EJ (1959) The Comparison of Regression Variables. Journal of the Royal Statistical Society: Series B 21(2):396–399.",
    "meng1992": "Meng XL, Rosenthal R, Rubin DB (1992) Comparing Correlated Correlation Coefficients. Psychological Bulletin 111(1):172–175.",
    "kopf2023": "Köpf A, Kilcher Y, von Rütte D, Anagnostidis S, Tam ZR, Stevens K, Barhoum A, et al. (2023) OpenAssistant Conversations – Democratizing Large Language Model Alignment. In: Advances in Neural Information Processing Systems (NeurIPS), vol 36, Datasets and Benchmarks Track.",
    "conover2023": "Conover M, Hayes M, Mathur A, Xie J, Wan J, Shah S, Ghodsi A, Wendell P, Zaharia M, Xin R (2023) Free Dolly: Introducing the World's First Truly Open Instruction-Tuned LLM. Databricks Blog.",
    "qwen2024": "Qwen Team: Yang A, Yang B, Zhang B, Hui B, Zheng B, Yu B, Li C, et al. (2024) Qwen2.5 Technical Report. arXiv:2412.15115.",
    "chung2024": "Chung HW, Hou L, Longpre S, Zoph B, Tay Y, Fedus W, Li Y, Wang X, Dehghani M, Brahma S, et al. (2024) Scaling Instruction-Finetuned Language Models. Journal of Machine Learning Research 25(70):1–53.",
    "kim2016": "Kim Y, Rush AM (2016) Sequence-Level Knowledge Distillation. In: Proceedings of the 2016 Conference on Empirical Methods in Natural Language Processing (EMNLP), pp 1317–1327.",
    "jiang2023mistral": "Jiang AQ, Sablayrolles A, Mensch A, Bamford C, Chaplot DS, de las Casas D, Bressand F, Lengyel G, Lample G, Saulnier L, et al. (2023) Mistral 7B. arXiv:2310.06825.",
    "grattafiori2024": "Grattafiori A, Dubey A, Jauhri A, Pandey A, Kadian A, et al. (2024) The Llama 3 Herd of Models. arXiv:2407.21783.",
    "cohen1960": "Cohen J (1960) A Coefficient of Agreement for Nominal Scales. Educational and Psychological Measurement 20(1):37–46.",
    "kwon2023": "Kwon W, Li Z, Zhuang S, Sheng Y, Zheng L, Yu CH, Gonzalez JE, Zhang H, Stoica I (2023) Efficient Memory Management for Large Language Model Serving with PagedAttention. In: Proceedings of the 29th ACM Symposium on Operating Systems Principles (SOSP), pp 611–626.",
    "nvml": "NVIDIA Corporation (2024) NVIDIA Management Library (NVML) API Reference Guide. https://docs.nvidia.com/deploy/nvml-api/.",
    "ollama": "Ollama (2024) Ollama: Run Large Language Models Locally. GitHub Repository. https://github.com/ollama/ollama.",
}


def build_entries(old_list_texts: list[str]) -> dict[str, str]:
    """old_list_texts: the 49 R2 reference strings, each starting with '[n] '."""
    import re
    by_num = {int(re.match(r"\[(\d+)\]", t).group(1)): re.sub(r"^\[\d+\]\s*", "", t) for t in old_list_texts}
    out = {}
    for k, v in OLD.items():
        out[k] = v if v is not None else by_num[OLD_BY_NUMBER[k]]
    out.update(NEW)
    return out
