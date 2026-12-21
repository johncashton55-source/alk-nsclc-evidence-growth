"""Pull the live workbook back into the JSON the curation app is seeded from.

Run this after you have exported ALK_Evidence_Database.xlsx out of the GitHub Pages
app and dropped it into the project folder. It refreshes:

    data/clinical_trials.json, data/preclinical_studies.json   (canonical seeds)
    docs/data/*.json                                           (what the app loads)

Queue items without a citation are first looked up in PubMed or ClinicalTrials.gov
and completed in the workbook (scripts/queue_citations.py),
so the next time the app is opened it starts from everything accumulated so far,
instead of from the original automated seed.

It does NOT run the seed scripts. seed_clinical.py / seed_preclinical.py regenerate
data/*.json from the hard-coded extraction and would discard your added rows, so
they are only for rebuilding from scratch.

    PYTHONPATH=scripts/lib python scripts/sync_from_workbook.py
"""
import io
import json
import os
import sys

from openpyxl import load_workbook

from queue_citations import fill_workbook

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WB = os.path.join(ROOT, "ALK_Evidence_Database.xlsx")

# sheet -> (canonical data/ file or None, docs/data/ file)
SHEETS = [
    ("Clinical_Trials", "clinical_trials.json", "clinical.json"),
    ("Preclinical_Studies", "preclinical_studies.json", "preclinical.json"),
    ("Extraction_Queue", None, "queue.json"),
    ("Data_Dictionary", None, "dictionary.json"),
]

# Tabs the app does not edit but must write back out, or an export saved over the
# workbook would lose them. Kept as raw rows because README has no header row.
REFERENCE_TABS = ("README", "Capability_Pairs", "Search_Log", "Review_Conflicts")


def sync_reference_tabs(wb):
    """Refresh reference_tabs.json, keeping the stored copy of any tab the workbook lacks."""
    path = os.path.join(ROOT, "docs", "data", "reference_tabs.json")
    tabs = {}
    if os.path.exists(path):
        with io.open(path, encoding="utf-8") as fh:
            tabs = json.load(fh)
    for name in REFERENCE_TABS:
        if name in wb.sheetnames:
            tabs[name] = [list(r) for r in wb[name].iter_rows(values_only=True)]
            print("  %-20s %5d lines -> docs/data/reference_tabs.json" % (name, len(tabs[name])))
        else:
            print("  %-20s missing from the workbook, stored copy kept" % name)
    write(path, tabs)


def rows_of(ws):
    cols = [c.value for c in ws[1]]
    out = []
    for r in ws.iter_rows(min_row=2, values_only=True):
        if all(v is None or v == "" for v in r):
            continue
        out.append({c: ("" if v is None else v) for c, v in zip(cols, r) if c})
    return out


def write(path, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with io.open(path, "w", encoding="utf-8") as fh:
        json.dump(rows, fh, ensure_ascii=False, default=str)


def main():
    if not os.path.exists(WB):
        sys.exit("ALK_Evidence_Database.xlsx not found in %s" % ROOT)
    try:
        fill_workbook(WB)       # complete citations for any queue item that lacks one
    except PermissionError:
        print("  Extraction_Queue     citations not saved: close the workbook in Excel and run again")
    wb = load_workbook(WB, data_only=True)
    for sheet, canon, served in SHEETS:
        if sheet not in wb.sheetnames:
            print("  %-20s missing from the workbook, skipped" % sheet)
            continue
        rows = rows_of(wb[sheet])
        write(os.path.join(ROOT, "docs", "data", served), rows)
        if canon:
            write(os.path.join(ROOT, "data", canon), rows)
        print("  %-20s %5d rows -> docs/data/%s%s"
              % (sheet, len(rows), served, " + data/" + canon if canon else ""))
        # how much of it is user-added, so the provenance stays visible
        ue = sum(1 for r in rows if str(r.get("Verification", "")) == "User_Entered")
        if ue:
            print("  %-20s   of which %d User_Entered (added through the app)" % ("", ue))
    sync_reference_tabs(wb)
    print("Synced. Commit docs/data/*.json to update the live app's starting point.")


if __name__ == "__main__":
    main()
