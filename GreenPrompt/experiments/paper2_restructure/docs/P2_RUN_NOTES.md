# Notes collected during the full run (for the P2-4/P2-5 reports)

- 2026-12-18 22:29 UTC, gemma4:26b: Ollama 0.40.22 reports `size` = `size_vram` = 1.37 GB for this model,
  although `ollama ps` shows "100% GPU" and nvidia-smi shows 19.5 GB of GPU memory in use (about 1.4 GB more
  than the other 24-27B models, consistent with the full Q4_K_M weights being on the GPU). The reported size is a
  reporting quirk of this model's runner; the "fully on GPU" assertion in p2_run.py passes because the two numbers
  are equal. Record nvidia-smi memory in the P2-5 report for this model instead of `size_vram`.
- ministral-3:3b: served template adds about 550 input tokens (default system prompt); seen in the smoke test.
- qwen3.5:9b and phi4:14b write long answers on MMLU and GSM8K (about 750 and 870 J per request on single items),
  even with thinking off; check output-length distributions in P2-5.
