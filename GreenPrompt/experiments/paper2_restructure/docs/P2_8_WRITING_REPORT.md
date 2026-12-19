# P2-8 report: manuscript, supplement, bundle and cover letter

Date: 19 Dec 2026.

## Deliverables

| File | What |
|---|---|
| `paper2/Paper_2_R.docx` | Manuscript, 18 pages, Paper_2.docx layout; 10 tables, 5 figures, 3 equations, 45 references (original Paper_2.docx untouched) |
| `paper2/Paper_2_supplement.docx` | Appendices A–E, 11 pages |
| `paper2/Cover_letter.docx` | Journal-neutral cover letter |
| `experiments/paper2_restructure/RELEASE/Paper2_reproducibility_bundle.zip` | 283 files, 17.2 MB; SHA-256 in `Paper2_reproducibility_bundle.sha256` |

Build (from `experiments/paper2_restructure`): `python3 writing/make_figures.py`, `python3 writing/build_paper2.py`,
`python3 writing/build_supplement.py`, `python3 writing/build_cover_letter.py`, then from the repo root
`python3 experiments/paper2_restructure/RELEASE/build_bundle.py`.

## Checks

- All three docx files pass the OOXML validator; all were rendered page by page (Pages export) and inspected.
- Tables 3–6 and 8 and all supplement data tables are generated from `outputs/p2` and `runs_gpu/p2/graded.csv`;
  assertions in the build scripts stop the build if key counts change.
- Re-running the frozen analysis from inside the extracted bundle reproduces `summary.json`, the policy,
  coefficient and attribute tables byte for byte; the bundle manifest verifies.
- Number check against reports and CSVs. Corrections made during writing:
  - c_d range for 3B dense models (0.78–0.81 J); MoE vs 24–32B ratio "four to seven times";
  - interaction term: −4% to +22% at 4,096 tokens (below 10% for ten models), not "4–21%, positive";
  - legacy SMAA b¹ cell: 0.04 (VIKOR) to 0.42 (GMES);
  - only gemma4:26b is the most accurate model; both MoE models are "among the most accurate and the cheapest";
  - meter cross-card comparison: within 3% and 6% of the companion study's cards.

## Excluded from the bundle

- The earlier third-party catalogue file (unknown licence, platform shut down): audit code and aggregates only.
- The 245 MB Ollama server log.

## Open items for the authors

1. Confirm the author-contribution roles (Devesh first).
2. Verify two references written from memory: Samsi et al. 2023 (HPEC, "From Words to Watts") and Chung et al. 2025
   (ML.ENERGY Benchmark, arXiv:2505.06371); spot-check page numbers of the others.
3. Open in Word and check the three equations (OMML) and table breaks; Word paginates differently from Pages.
4. Choose the journal; then adapt reference style, abstract format and word limits.
5. Deposit the bundle in a public repository on acceptance and add the DOI to the Data Availability Statement.
