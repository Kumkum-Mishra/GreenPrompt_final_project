#!/usr/bin/env python3
"""Build paper2/Cover_letter.docx (journal-neutral) with the paper's template and helpers."""
import re
import zipfile

import build_paper2 as bp

OUT = bp.ROOT / "papers" / "paper2_energy_per_correct_answer" / "Paper2_Cover_Letter.docx"

PARAS = [
    ("Dear Editor,", None),
    ("We submit the manuscript “" + bp.TITLE + "” for consideration as an original research article. It is an "
     "empirical contribution to sustainable AI: it asks whether the way organisations choose language models today "
     "leads them to the models that use the least energy for a useful answer.", None),
    ("Model selection usually relies on catalogue attributes such as price, context length and parameter count, "
     "often combined into a multi-criteria score. We evaluated whether these attributes identify energy-efficient "
     "models, introduced energy per correct answer as a task-relevant efficiency metric, and examined whether "
     "energy-aware selection and cascade policies reduce inference energy without compromising accuracy. We measured "
     "14 open models (3–32B parameters, including two mixture-of-experts models) on one GPU with a validated "
     "board-energy counter, on the same 800 items from four public benchmarks. The hypotheses, items, grading rules, "
     "decision rules and analysis code were fixed and hashed before any data were collected.", None),
    ("The main findings are:", None),
    ("– Energy per correct answer varied 7.4-fold across models while accuracy varied only from 0.71 to 0.90, so "
     "model choice is a large lever for inference energy.", "bullet"),
    ("– A catalogue score of price and context was only weakly associated with measured energy per correct answer "
     "for these models (Kendall τ = 0.21), and the evidence does not establish that the association holds across "
     "models (model-level p = 0.17); listed price was unrelated to energy per token.", "bullet"),
    ("– With energy excluded from the inputs, multi-criteria methods given locally measured accuracy, speed and "
     "latency chose models on the accuracy–energy Pareto front, whereas with catalogue inputs they agreed with each "
     "other but not with energy: what measurement adds is validity, not stability.", "bullet"),
    ("– Energy per output token followed active rather than total parameters, so the two mixture-of-experts "
     "models were among both the most accurate and the cheapest; a closed-form break-even rule predicted the sign "
     "of every cascade outcome on held-out data.", "bullet"),
    ("We position the work narrowly. Energy-aware routing systems that use measured or predicted energy already "
     "exist, and we discuss them; we do not propose another router. Our contribution is a test of the catalogue "
     "attributes that practitioners use before any measurement, a metric that charges models for wrong and verbose "
     "answers, and a break-even condition for cascades, evaluated against the most efficient single model. We report "
     "two failed preregistered hypotheses, a negative result for our own earlier scoring method, the measurement "
     "boundary (GPU board only; no carbon estimate) and the limits of generalising from one GPU and 14 models, and "
     "we label every analysis that was not preregistered.", None),
    ("The study uses the measurement protocol of a companion paper by the same authors, currently under review, "
     "which varies the prompt on two fixed models. The present manuscript varies the model with the prompt fixed, "
     "cites that work for the meter validation and does not repeat its results; one model (llama3.2:3b) is measured "
     "in both studies as a cross-check.", None),
    ("A reproducibility bundle is provided to reviewers as a supplementary file. It contains the preregistration "
     "with the hashes of every frozen file, the catalogue snapshot, items, grading and measurement code, the raw "
     "per-request energy measurements and graded outputs, and all analysis scripts and outputs; rerunning the "
     "scripts on the bundled data reproduces every table and figure. The manuscript is not under consideration "
     "elsewhere, and all authors approve its submission. The authors declare no conflicts of interest and "
     "received no specific funding.", None),
    ("Thank you for considering our work.", None),
    ("Yours sincerely,\nKapil Kumar (corresponding author), on behalf of Devesh Kumar Gola, Kumkum Mishra and "
     "Himanshu Dhaka\nDepartment of CSE, Sharda University, Greater Noida\nkapilbansal240@gmail.com", None),
]


def main():
    x = []
    for text, kind in PARAS:
        if kind == "bullet":
            x.append(f"<w:p><w:pPr><w:spacing w:before=\"60\" w:after=\"60\" w:lineRule=\"auto\"/>"
                     f"<w:ind w:left=\"360\" w:hanging=\"200\"/><w:jc w:val=\"both\"/></w:pPr>"
                     f"{bp.run(text, size=22)}</w:p>")
        else:
            x.append(bp.para(bp.run(text, size=22), before=200, size=22))
    tpl = zipfile.ZipFile(bp.TEMPLATE)
    doc_xml = tpl.read("word/document.xml").decode("utf-8")
    root_open = doc_xml[:doc_xml.index("<w:body>")]
    sect = doc_xml[doc_xml.rindex("<w:sectPr"):doc_xml.rindex("</w:body>")]
    if "w:gutter" not in sect:
        sect = sect.replace('w:footer="708"/>', 'w:footer="708" w:gutter="0"/>')
    new_doc = root_open + "<w:body>" + "".join(x) + sect + "</w:body></w:document>"
    rels = tpl.read("word/_rels/document.xml.rels").decode("utf-8")
    rels = re.sub(r'<Relationship Id="[^"]+" Type="[^"]+/(image|hyperlink)"[^>]*/>', "", rels)
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
        for item in tpl.infolist():
            n = item.filename
            if n.endswith("/") or n.startswith("word/media/"):
                continue
            z.writestr(item, new_doc if n == "word/document.xml" else
                       rels if n == "word/_rels/document.xml.rels" else tpl.read(n))
    print("wrote", OUT)


if __name__ == "__main__":
    main()
