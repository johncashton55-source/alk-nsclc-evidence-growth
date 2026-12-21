# -*- coding: utf-8 -*-
"""Build ALK_Evidence_Database.xlsx from the JSON data files.

Tabs
  Clinical_Trials      one row per reported trial analysis
  Preclinical_Studies  one row per drug x target x assay comparison
  Extraction_Queue     everything that still needs a PDF, ranked by priority
  Data_Dictionary      column definitions, conversion formulas, coding rules
  Search_Log           the exact queries, dates and hit counts (for PRISMA)
  Review_Conflicts     every place the review and the primary source disagree

Run:  PYTHONPATH=scripts/lib python scripts/build_workbook.py
"""
import io
import json
import os
import sys
from datetime import date

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HERE, "scripts", "lib"))

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

HEAD = PatternFill("solid", fgColor="1F3864")
HEADF = Font(color="FFFFFF", bold=True, size=10)
STATUS_FILL = {
    "Verified_Registry": PatternFill("solid", fgColor="C6E0B4"),
    "Extracted_OpenAccess": PatternFill("solid", fgColor="DDEBF7"),
    "Verified_From_Review": PatternFill("solid", fgColor="FFE699"),
    "Needs_PDF_Verification": PatternFill("solid", fgColor="F8CBAD"),
}


def load(name):
    with io.open(os.path.join(HERE, "data", name), encoding="utf-8") as fh:
        return json.load(fh)


def sheet(wb, title, rows, cols, widths=None, freeze="A2", status_col=None):
    ws = wb.create_sheet(title)
    ws.append([c.replace("_", " ").title() for c in cols])
    for i, c in enumerate(cols, 1):
        cell = ws.cell(1, i)
        cell.fill, cell.font = HEAD, HEADF
        cell.alignment = Alignment(wrap_text=True, vertical="top")
        ws.column_dimensions[get_column_letter(i)].width = (widths or {}).get(c, 16)
    for r in rows:
        ws.append([r.get(c, "") for c in cols])
    if status_col and status_col in cols:
        ci = cols.index(status_col) + 1
        for ri in range(2, ws.max_row + 1):
            f = STATUS_FILL.get(ws.cell(ri, ci).value)
            if f:
                ws.cell(ri, ci).fill = f
    for ri in range(2, ws.max_row + 1):
        for cidx in range(1, len(cols) + 1):
            ws.cell(ri, cidx).alignment = Alignment(wrap_text=True, vertical="top")
    ws.freeze_panes = freeze
    ws.auto_filter.ref = "A1:%s%d" % (get_column_letter(len(cols)), ws.max_row)
    return ws


def main():
    clin = load("clinical_trials.json")
    pre = load("preclinical_studies.json")
    wb = Workbook()
    wb.remove(wb.active)

    # ---------------------------------------------------------------- README
    ws = wb.create_sheet("README")
    for i, line in enumerate([
        ["ALK+ NSCLC Evidence Growth database"],
        ["Built", str(date.today())],
        ["Owner", "J. C. Ashton, Department of Pharmacology and Toxicology, University of Otago"],
        [""],
        ["This workbook is the live database. Add rows through the web app in docs/, or edit it directly, and save it here."],
        ["Then run scripts/build_manuscript.py (analysis and manuscript) and scripts/sync_from_workbook.py (web app data)."],
        ["Do not run build_workbook.py or the seed scripts: they rebuild from the original extraction and discard later rows and corrections."],
        [""],
        ["Verification_Status colour key"],
        ["Verified_Registry", "value read from posted ClinicalTrials.gov results (green)"],
        ["Extracted_OpenAccess", "value read from the abstract or open-access full text (blue)"],
        ["Verified_From_Review", "value from the 2025 review only, not yet checked (amber)"],
        ["Needs_PDF_Verification", "value not obtainable from any source we can read (orange)"],
        [""],
        ["Clinical rows", len(clin)],
        ["Preclinical comparison rows", len(pre)],
        ["Search date for all queries", "21 December 2026"],
    ], 1):
        ws.append(line)
    ws["A1"].font = Font(bold=True, size=14)
    ws.column_dimensions["A"].width = 30
    ws.column_dimensions["B"].width = 75

    # ------------------------------------------------------- Clinical_Trials
    ccols = ("row trial nct drug comparator generation line setting phase randomised masking assessor "
             "n_total n_exp n_ctrl orr_exp orr_ctrl pfs_exp pfs_ctrl hr_pfs hr_lo hr_hi log_hr se_log_hr "
             "ic_orr_exp ic_orr_ctrl ic_pfs_exp ic_pfs_ctrl os_exp os_ctrl hr_os hr_os_lo hr_os_hi "
             "year_readout year_first_report pmid doi source verification quote review_value conflict").split()
    import math
    for r in clin:
        try:
            hr = float(r["hr_pfs"])
            r["log_hr"] = round(math.log(hr), 4)
            if r["hr_lo"] and r["hr_hi"]:
                r["se_log_hr"] = round((math.log(float(r["hr_hi"])) - math.log(float(r["hr_lo"]))) / 3.92, 4)
        except (ValueError, TypeError):
            pass
    cw = {"trial": 34, "quote": 70, "conflict": 60, "review_value": 40, "source": 38,
          "comparator": 24, "line": 22, "setting": 24, "masking": 18, "drug": 20}
    ws = sheet(wb, "Clinical_Trials", clin, ccols, cw, status_col="verification")
    dv = DataValidation(type="list", allow_blank=True,
                        formula1='"Verified_Registry,Extracted_OpenAccess,Verified_From_Review,Needs_PDF_Verification"')
    ws.add_data_validation(dv)
    dv.add("%s2:%s%d" % (get_column_letter(ccols.index("verification") + 1),
                         get_column_letter(ccols.index("verification") + 1), ws.max_row))

    # --------------------------------------------------- Preclinical_Studies
    pcols = ("row paper first_author year pmid pmc drug drug_generation assay model target "
             "ic50_nM fold_vs_wt comparator_drug comparator_ic50_nM tgi_pct in_vivo_model "
             "kp_uu trk_selectivity randomisation blinding n_per_group sample_size_calc "
             "replicates rigor_score verification quote").split()
    pw = {"paper": 48, "quote": 60, "model": 30, "assay": 28, "target": 22, "drug": 22,
          "randomisation": 24, "kp_uu": 30, "trk_selectivity": 34, "in_vivo_model": 26}
    sheet(wb, "Preclinical_Studies", pre, pcols, pw, status_col="verification")

    # ------------------------------------------------------ Extraction_Queue
    q = []

    def enqueue(priority, kind, item, why, need, links):
        q.append({"priority": priority, "type": kind, "item": item, "why_it_matters": why,
                  "exact_fields_missing": need, "links": links, "status": "Not started",
                  "assigned_pdf": "", "date_done": ""})

    for r in clin:
        if r["verification"] in ("Needs_PDF_Verification", "Verified_From_Review"):
            enqueue(1, "Clinical", "%s (%s)" % (r["trial"], r["nct"]),
                    "Efficacy values are unverified; they anchor the %s generation step." % r["generation"],
                    "ORR, PFS, HR with CI, intracranial ORR, N per arm",
                    pubmed_link(r["pmid"]) + ct_link(r["nct"]))
        if r["conflict"]:
            enqueue(2, "Clinical conflict", "%s (%s)" % (r["trial"], r["nct"]),
                    r["conflict"][:300], "Confirm which value the review intended",
                    pubmed_link(r["pmid"]) + ct_link(r["nct"]))
    for r in pre:
        if r["verification"] == "Needs_PDF_Verification":
            enqueue(1, "Preclinical", "%s %s - %s" % (r["first_author"], r["year"], r["paper"][:70]),
                    r["quote"],
                    "IC50 per mutation, fold-shift vs WT, TGI %, n per group, randomisation, blinding",
                    pubmed_link(r["pmid"]))
    enqueue(1, "Preclinical", "ALKOVE-1 and ALKAZAR neladalkib clinical data",
            "The 4G step of the generation series rests on conference data only.",
            "ORR overall and by mutation, DOR, intracranial ORR, N",
            "https://clinicaltrials.gov/study/NCT05384626")
    enqueue(2, "Preclinical", "Supplementary tables of Lin 2024 (NVL-655)",
            "Full 285-comparison IC50 matrix is in supplementary files, not the main text.",
            "IC50 for every drug x mutation pair; TRK IC50 values",
            pubmed_link("39269178"))
    enqueue(2, "Clinical", "FORGE-1 (NCT04632758 family) and TRIDENT-1 ALK cohort",
            "Terminated / basket trials with little published ALK-specific efficacy.",
            "ALK-subset ORR, PFS, N", "https://clinicaltrials.gov/study/NCT03093116")
    enqueue(3, "Methods", "Review Table 1 source list",
            "Several Table 1 values could not be traced to a primary source.",
            "The citation behind each Table 1 cell", "")
    for i, r in enumerate(sorted(q, key=lambda x: x["priority"]), 1):
        r["rank"] = i
    qcols = ["rank", "priority", "type", "item", "why_it_matters", "exact_fields_missing",
             "links", "status", "assigned_pdf", "date_done"]
    sheet(wb, "Extraction_Queue", sorted(q, key=lambda x: x["priority"]), qcols,
          {"item": 46, "why_it_matters": 60, "exact_fields_missing": 42, "links": 58})

    # -------------------------------------------------------- Data_Dictionary
    dd = [
        ("Clinical_Trials", "row", "Integer", "Stable row id inside the tab."),
        ("Clinical_Trials", "trial", "Text", "Trial name plus the data cut or population, so repeat readouts of one trial stay distinguishable."),
        ("Clinical_Trials", "generation", "1G / 2G / 3G / 4G", "Drug generation; the main predictor in the generational step-up analysis."),
        ("Clinical_Trials", "line", "1L / 2L / >=3L / Adjuvant", "Treatment line. Mixed-line single-arm studies are labelled Mixed."),
        ("Clinical_Trials", "randomised", "Yes / No", "Randomised allocation between arms."),
        ("Clinical_Trials", "masking", "Open-label / Single / Quadruple", "From the registry Masking field; almost every ALK trial is open-label, so this has very little variance."),
        ("Clinical_Trials", "assessor", "BICR / BIRC / IRC / IRR / Investigator", "Who read the scans. Blinded central review vs investigator assessment is the usable rigor contrast in this literature."),
        ("Clinical_Trials", "hr_pfs / hr_lo / hr_hi", "Number", "PFS hazard ratio and its confidence limits, experimental vs comparator."),
        ("Clinical_Trials", "log_hr", "Number", "ln(HR). Computed by build_workbook.py."),
        ("Clinical_Trials", "se_log_hr", "Number", "(ln(upper) - ln(lower)) / 3.92. Assumes a 95% CI; INSPIRE reports a 98.02% CI, so its SE is flagged in the conflict column."),
        ("Clinical_Trials", "pfs_exp / pfs_ctrl", "Months or NR", "Median PFS. NR = not reached; keep as text, never as a number."),
        ("Clinical_Trials", "ic_orr_exp / ic_orr_ctrl", "Percent", "Intracranial objective response rate. Note whether the denominator is measurable lesions only - this is the single most common source of discrepant CNS figures."),
        ("Clinical_Trials", "verification", "Enum", "See the README colour key."),
        ("Clinical_Trials", "quote", "Text", "The sentence or registry field the numbers were read from. Never record a value without one."),
        ("Clinical_Trials", "conflict", "Text", "Where this row disagrees with the review, or with another source."),
        ("Preclinical_Studies", "target", "Text", "WT or the named ALK substitution; compound mutations use a slash."),
        ("Preclinical_Studies", "ic50_nM", "Number or range", "Potency in nanomolar. Values published in micromolar are converted here and the conversion is stated in the quote."),
        ("Preclinical_Studies", "fold_vs_wt", "Number", "ic50(mutant) / ic50(wild-type) for the same drug, assay and paper. Computed, not transcribed."),
        ("Preclinical_Studies", "tgi_pct", "Percent", "Tumour growth inhibition. Note that Murray 2021 uses a scale where >100% is regression and 200% is complete regression; other papers cap at 100%. Do not pool the two definitions without rescaling."),
        ("Preclinical_Studies", "kp_uu", "Number or text", "Unbound brain-to-plasma partition coefficient, or the efflux-knockout fold change where Kp,uu was not reported."),
        ("Preclinical_Studies", "rigor_score", "0-4", "One point each for: randomisation of animals, blinded outcome assessment, a stated sample-size calculation, and a reported group size. In vitro-only rows score 0 and should be excluded from rigor analyses, not treated as low rigor."),
        ("Preclinical_Studies", "randomisation / blinding", "Text", "Verbatim status, including 'Not reported', which is distinct from 'No'."),
        ("Conversions", "SD from SEM", "SD = SEM x sqrt(N)", "Use the N of the group the SEM belongs to."),
        ("Conversions", "Hedges' g", "g = J x (m1 - m2) / s_pooled, J = 1 - 3/(4(N1+N2) - 1)", "Small-sample corrected standardised mean difference, as in the CB2 blueprint."),
        ("Conversions", "log hazard ratio", "logHR = ln(HR); SE = (ln(U) - ln(L)) / 3.92", "3.92 = 2 x 1.96, for a 95% CI."),
        ("Conversions", "IC50 fold-shift", "fold = IC50(mutant) / IC50(wild-type)", "Same drug, same assay, same paper. Never across papers."),
        ("Conversions", "Potency ratio between drugs", "ratio = IC50(comparator) / IC50(index)", "Only within one paper and assay."),
        ("Coding rules", "One value per paper per category", "Poulin two-tier aggregation", "Comparison-level rows are kept here; the analysis scripts aggregate to paper-by-category and then to one value per paper."),
        ("Coding rules", "Not reported vs No", "Distinct", "'Not reported' means the paper is silent; 'No' means the paper states the step was not taken. Collapsing them inflates apparent rigor."),
        ("Coding rules", "Repeat readouts", "Separate rows", "A trial's 2017, 2020 and 2026 analyses are separate rows and must not be treated as independent studies in a meta-analysis."),
    ]
    sheet(wb, "Data_Dictionary",
          [{"tab": a, "field": b, "type_or_formula": c, "definition": d} for a, b, c, d in dd],
          ["tab", "field", "type_or_formula", "definition"],
          {"tab": 20, "field": 28, "type_or_formula": 44, "definition": 95})

    # ------------------------------------------------------------ Search_Log
    log = []
    for fn, kind in (("broad.json", "PubMed broad"), ("targ_clin.json", "PubMed targeted clinical"),
                     ("targ_pre.json", "PubMed targeted preclinical")):
        p = os.path.join(HERE, "extraction_logs", fn)
        if not os.path.exists(p):
            continue
        with io.open(p, encoding="utf-8") as fh:
            d = json.load(fh)
        items = d.items() if isinstance(d, dict) else enumerate(d)
        for k, v in items:
            if isinstance(v, dict):
                res = v.get("r", v)
                qs = v.get("q", "") or v.get("query", "") or v.get("term", "")
                label = v.get("label", v.get("name", k))
            else:
                res, qs, label = v, "", k
            cnt = res.get("count", "") if isinstance(res, dict) else ""
            got = len(res.get("idlist", [])) if isinstance(res, dict) else ""
            log.append({"source": kind, "label": str(label), "query": qs or str(res)[:200],
                        "total_hits": cnt, "records_retrieved": got, "date": "2026-12-21"})
    ctp = os.path.join(HERE, "extraction_logs", "ct.json")
    if os.path.exists(ctp):
        with io.open(ctp, encoding="utf-8") as fh:
            d = json.load(fh)
        n = len(d) if isinstance(d, (list, dict)) else ""
        log.append({"source": "ClinicalTrials.gov API v2", "label": "ALK NSCLC interventional studies",
                    "query": "query.cond=non-small cell lung cancer AND ALK; full records pulled for named NCTs",
                    "total_hits": 293, "records_retrieved": n, "date": "2026-12-21"})
    sheet(wb, "Search_Log", log, ["source", "label", "query", "total_hits", "records_retrieved", "date"],
          {"query": 95, "label": 26, "source": 26})

    # ------------------------------------------------------ Review_Conflicts
    conf = [{"tab": "Clinical_Trials", "trial": r["trial"], "nct": r["nct"],
             "review_says": r["review_value"], "primary_source_says": r["quote"],
             "source": r["source"], "issue": r["conflict"]}
            for r in clin if r["conflict"]]
    sheet(wb, "Review_Conflicts", conf,
          ["tab", "trial", "nct", "review_says", "primary_source_says", "source", "issue"],
          {"trial": 32, "review_says": 44, "primary_source_says": 70, "issue": 70, "source": 34})

    out = os.path.join(HERE, "ALK_Evidence_Database.xlsx")
    wb.save(out)
    print("wrote", out)
    print("  Clinical_Trials      %4d rows" % len(clin))
    print("  Preclinical_Studies  %4d rows" % len(pre))
    print("  Extraction_Queue     %4d rows" % len(q))
    print("  Data_Dictionary      %4d rows" % len(dd))
    print("  Search_Log           %4d rows" % len(log))
    print("  Review_Conflicts     %4d rows" % len(conf))


def pubmed_link(pmid):
    return ("https://pubmed.ncbi.nlm.nih.gov/%s/ " % pmid) if pmid else ""


def ct_link(nct):
    if not nct or not nct.startswith("NCT"):
        return ""
    return " ".join("https://clinicaltrials.gov/study/%s" % n for n in nct.split(";"))


if __name__ == "__main__":
    main()
