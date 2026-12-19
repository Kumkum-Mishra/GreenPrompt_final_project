#!/usr/bin/env python3
"""Build the Paper 2 reproducibility bundle (zip + SHA-256 manifest).

Run from the repo root:  python3 experiments/paper2_restructure/RELEASE/build_bundle.py

Excluded on purpose:
- the earlier third-party catalogue file (model_data.csv): its platform has shut down and its licence is unknown;
  only the audit code and aggregate outputs are included;
- the 245 MB compressed Ollama server log (kept by the authors, available on request);
- caches, credentials and environment files.
"""
import hashlib
import zipfile
from pathlib import Path

EXP = Path(__file__).resolve().parents[1]
ROOT = EXP.parents[1]
REL = EXP / "RELEASE"
ZIP = REL / "Paper2_reproducibility_bundle.zip"

INCLUDE = [
    "preregistration.md", "preregistration_addendum_analysis.md", "preregistration_hashes.txt",
    "p2_0_legacy_audit/audit.py", "p2_0_legacy_audit/out",
    "p2_1_catalogue", "p2_2_robustness",
    "gpu", "analysis", "outputs/p2", "outputs/p2_9", "runs_gpu/p2", "runs_gpu/status",
    "docs", "writing",
]
SKIP_PARTS = {"__pycache__", ".DS_Store", ".ipynb_checkpoints"}
SKIP_NAMES = {"ollama_serve.log.gz", "model_data.csv", ".env", ".env.example"}

README = """Reproducibility bundle for:
"Do Efficiency Scores Pick Efficient Language Models? Measured Energy per Correct Answer of 14 Open Models
and the Limits of Catalogue-Based Selection" (Gola, Mishra, Dhaka, Kumar)

Contents
  preregistration*.md, preregistration_hashes.txt   Frozen hypotheses, pool, items, rules, analysis script hashes
                                                     (deviations D1 and D2 are recorded with their reasons)
  p2_0_legacy_audit/                                Audit code and aggregate outputs for the earlier catalogue
                                                     (the catalogue file itself is not redistributed)
  p2_1_catalogue/                                   Public OpenRouter snapshot (18 Dec 2026, 06:43 UTC) with hashes,
                                                     candidate-pool construction
  p2_2_robustness/                                  MCDM toolkit (SAW variants, TOPSIS, VIKOR, SMAA-2, stability)
  gpu/                                              Item preparation, frozen items (items.csv), NVML meter, run and
                                                     grading scripts, pipeline shell scripts
  runs_gpu/p2/<model>/                              Raw measurements per model: calibration blocks, benchmark blocks
                                                     (with responses), per-request records, idle power, metadata
  runs_gpu/p2/graded.csv                            Grading of all 12,320 benchmark blocks
  runs_gpu/status/                                  Pipeline logs (server log omitted for size)
  analysis/p2_analyze.py                            Frozen analysis script (run once on the complete data)
  analysis/p2_mcdm_decomposed.py                    Exploratory (added in revision): multi-criteria analysis with
                                                     energy excluded from the inputs (Section 4.6, Appendix F)
  analysis/p2_model_level.py                        Exploratory (added in revision): model-level inference for
                                                     H1, H1b and H3 (Table 6, Table D3)
  analysis/p2_grading_sensitivity.py                Exploratory (added in revision): bound on the effect of the
                                                     format rules (Section 4.3, Table C3)
  outputs/p2/                                       All outputs of the frozen analysis
  outputs/p2_9/                                     Outputs of the three exploratory analyses added in revision
  docs/                                             Step reports written after each experiment
  writing/                                          Manuscript source, figure and document build scripts

Reproduce the analysis (Python 3.11+, numpy, pandas, scipy):
  cd experiments/paper2_restructure
  python3 analysis/p2_analyze.py --runs runs_gpu/p2 --out outputs/p2 --B 2000
  python3 analysis/p2_mcdm_decomposed.py && python3 analysis/p2_model_level.py && python3 analysis/p2_grading_sensitivity.py
Check that the analysed files are the frozen ones:
  grep -E "^[0-9a-f]{64}  " preregistration_hashes.txt | shasum -a 256 -c
  Expected: OK for every file except (a) the first gpu/p2_run.py entry, the version frozen before deviation D2,
  which is superseded by the later entry recorded with D2 (that entry is OK), and (b) the two ../paper1_round3
  meter-validation scripts, which belong to the companion study's bundle and are not included here.
Rebuild the figures and documents:
  python3 writing/make_figures.py
  python3 writing/build_paper2.py && python3 writing/build_supplement.py   (needs the template docx)

Rerunning the measurements needs one NVIDIA GPU with NVML energy counters and Ollama 0.40.22;
see gpu/p2_pipeline.sh. MBPP answers are executed code: run grading only in a disposable environment.

MANIFEST.sha256 lists the SHA-256 of every file in this bundle.
"""


def files():
    for inc in INCLUDE:
        p = EXP / inc
        items = [p] if p.is_file() else sorted(x for x in p.rglob("*") if x.is_file())
        for f in items:
            rel = f.relative_to(EXP)
            if SKIP_PARTS & set(rel.parts) or f.name in SKIP_NAMES or f.suffix == ".pyc":
                continue
            yield f, rel


def main():
    entries = list(files())
    manifest = []
    with zipfile.ZipFile(ZIP, "w", zipfile.ZIP_DEFLATED) as z:
        for f, rel in entries:
            data = f.read_bytes()
            manifest.append(f"{hashlib.sha256(data).hexdigest()}  {rel.as_posix()}")
            z.writestr(f"paper2_bundle/{rel.as_posix()}", data)
        z.writestr("paper2_bundle/README.txt", README)
        z.writestr("paper2_bundle/MANIFEST.sha256", "\n".join(manifest) + "\n")
    digest = hashlib.sha256(ZIP.read_bytes()).hexdigest()
    (REL / "Paper2_reproducibility_bundle.sha256").write_text(f"{digest}  {ZIP.name}\n")
    print(f"{len(entries)} files, {ZIP.stat().st_size / 1e6:.1f} MB, sha256 {digest}")


if __name__ == "__main__":
    main()
