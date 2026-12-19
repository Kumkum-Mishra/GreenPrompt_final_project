# Papers

| Folder | Paper | Files |
|---|---|---|
| `paper1_prompt_compression_energy/` | *When Does Prompt Compression Save Inference Energy? A Break-Even Model and Measurement Study of Input Compression and Output Control on Locally Served Language Models* (Mishra, Gola, Dhaka, Kumar) | `Paper1_Revised_Manuscript.docx`, `Paper1_Response_to_Reviewers.docx` |
| `paper2_energy_per_correct_answer/` | *Do Efficiency Scores Pick Efficient Language Models? Measured Energy per Correct Answer of 14 Open Models and the Limits of Catalogue-Based Selection* (Gola, Mishra, Dhaka, Kumar) | `Paper2_Manuscript.docx`, `Paper2_Supplement.docx`, `Paper2_Cover_Letter.docx` |

Both are unpublished manuscripts.

## How the Word files are produced

- **Paper 1** is revised from the submitted R2 file in `experiments/paper1_round3/backup_R2_submitted/` by `experiments/paper1_round3/manuscript/build_manuscript.py` and `build_response.py`.
- **Paper 2** is generated from `experiments/paper2_restructure/writing/manuscript.md` and `supplement.md`, run from `experiments/paper2_restructure`:

```bash
python writing/build_paper2.py        # manuscript
python writing/build_supplement.py    # supplement (embeds the reproducibility bundle checksum)
python writing/build_cover_letter.py  # cover letter
```

If the Paper 2 bundle is rebuilt (`experiments/paper2_restructure/RELEASE/build_bundle.py`), rebuild the supplement afterwards so its checksum matches.
