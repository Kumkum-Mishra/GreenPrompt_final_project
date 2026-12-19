"""Build the revised manuscript inside the existing R2 .docx (same page setup, fonts and front matter).

Reads   experiments/paper1_round3/backup_R2_submitted/CAPEF_REVISED_PAPER.R1.docx  (the submitted R2 file)
Writes  paper2/CAPEF_REVISED_PAPER.R1.docx  (the same file name the authors use)

All new or changed text is blue, as the journal asks ("bold or coloured text"). Unchanged front matter stays black.
"""
from __future__ import annotations

import copy
import sys
from pathlib import Path

import docx

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import content  # noqa: E402
import mtools  # noqa: E402
from references import build_entries  # noqa: E402

ROOT = HERE.parents[2]
SRC = HERE.parent / "backup_R2_submitted" / "CAPEF_REVISED_PAPER.R1.docx"
DST = ROOT / "papers" / "paper1_prompt_compression_energy" / "Paper1_Revised_Manuscript.docx"


def set_text_keep_format(par, text, color=mtools.BLUE):
    """Replace a paragraph's text, keeping the first run's formatting, and colour it."""
    runs = par.runs
    first = runs[0]
    for r in runs[1:]:
        r._r.getparent().remove(r._r)
    first.text = text
    first.font.color.rgb = docx.shared.RGBColor.from_string(color)


def write_all(D, refs):
    content.write(D)
    D.h1("References")
    return D


def build(out_path: Path, collect_only=False, order=None):
    d = docx.Document(str(SRC))
    paras = d.paragraphs
    old_refs = [p.text for p in paras[312:361]]
    assert old_refs[0].startswith("[1] ") and old_refs[-1].startswith("[49] ")
    refs = build_entries(old_refs)

    # front matter edits
    assert paras[0].text.startswith("A Carbon-Aware Prompt Engineering Framework")
    set_text_keep_format(paras[0], content.TITLE)
    assert paras[13].text.startswith("Data Availability")
    set_text_keep_format(paras[14], content.DATA_AVAILABILITY)

    # remove the old body: from the 'Abstract:' paragraph to the end (tables and references included)
    abstract_p = paras[21]
    assert abstract_p.text.strip() == "Abstract:"
    body = d.element.body
    start = list(body).index(abstract_p._p)
    for el in list(body)[start:]:
        if el.tag.endswith("}sectPr"):
            continue
        body.remove(el)

    D = mtools.Doc(d)
    if order:
        D.cite_order = list(order)
    content.write(D)
    D.h1("References")
    # appendices may cite new sources; numbering was fixed by a first pass over the whole text
    ref_anchor = len(list(body)) - 1  # index of sectPr after the heading
    tmp_after = []
    content.appendices(D)
    for el in list(body)[ref_anchor:]:
        if not el.tag.endswith("}sectPr"):
            tmp_after.append(el)
            body.remove(el)
    for i, key in enumerate(D.cite_order, 1):
        if key not in refs:
            raise KeyError(f"no reference entry for {key}")
        D.p(f"[{i}] " + refs[key].replace("*", ""))
    for el in tmp_after:
        D.sectPr.addprevious(el)
    if collect_only:
        return D.cite_order
    mtools.drop_unused_images(d)
    d.core_properties.title = content.TITLE
    d.save(str(out_path))
    unused = sorted(set(refs) - set(D.cite_order))
    return D.cite_order, unused


if __name__ == "__main__":
    order = build(Path("/dev/null"), collect_only=True)
    cited, unused = build(DST, order=order)
    print(f"wrote {DST}")
    print(f"{len(cited)} references cited; not cited: {unused}")
