"""One step from new evidence to a rebuilt manuscript and a synced app.

    python scripts/ingest_and_rebuild.py              merge bundles, rebuild, sync
    python scripts/ingest_and_rebuild.py --dry-run    check the bundles, change nothing
    python scripts/ingest_and_rebuild.py --no-rebuild merge bundles into the workbook only

1. Bundles. Every alk_extracted_bundle*.json / *.txt in the project folder, and every
   .json / .txt in incoming/, is read. These come from docs/alk_pdf_extractor.html. Each
   record is checked the same way the curation app checks a dropped bundle:
     - a non-empty verbatim quote is required (no quote, no row);
     - drug names become the INN ("NVL-655" -> "Neladalkib", "TPX-0131" -> "Zotizalkib");
     - numbers are range-checked, and an HR must lie inside its own CI;
     - Log Hr and Se Log Hr are computed from the HR and its interval (respecting Ci Width),
       and a missing Fold Vs Wt is computed against the wild-type IC50 for the same drug,
       paper and assay;
     - a record that matches an existing row on study identity and every value it gives
       is a duplicate and is skipped, so running this twice adds nothing the second time.
   Accepted rows are appended to Clinical_Trials or Preclinical_Studies in
   ALK_Evidence_Database.xlsx, and any Extraction_Queue item a record names is set to Done.
   The workbook is backed up to incoming/backups/ first. A bundle whose records were all
   accepted or already present is moved to incoming/processed/; one with rejected records
   stays where it is, so it can be fixed and the script run again.

2. Rebuild. Whether or not there were bundles (you may only have saved a new workbook
   exported from the app), it then runs
     scripts/analyze_temporal_trends.py   figures, tables, regressions, results_auto.json
     scripts/build_manuscript.py          AUTO blocks + manuscript/ALK_Temporal_Metascience_Draft.docx
     scripts/sync_from_workbook.py        data/*.json and docs/data/*.json for the live app

The vendored packages in scripts/lib are put on the path automatically.
Keep the validation rules in step with the "bundle ingestion" block in docs/index.html.
"""
import argparse
import datetime
import glob
import io
import json
import math
import os
import re
import shutil
import subprocess
import sys
from statistics import NormalDist

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
LIB = os.path.join(HERE, "lib")
if LIB not in sys.path:
    sys.path.insert(0, LIB)

from openpyxl import load_workbook                       # noqa: E402  (vendored in scripts/lib)
from openpyxl.styles import Alignment, PatternFill       # noqa: E402
from copy import copy                                    # noqa: E402

WB = os.path.join(ROOT, "ALK_Evidence_Database.xlsx")
INCOMING = os.path.join(ROOT, "incoming")
PROCESSED = os.path.join(INCOMING, "processed")
BACKUPS = os.path.join(INCOMING, "backups")

SHEET = {"clinical": "Clinical_Trials", "preclinical": "Preclinical_Studies"}
VERIFICATIONS = ["Verified_Registry", "Extracted_OpenAccess", "Verified_From_Review",
                 "Needs_PDF_Verification", "User_Entered"]
FILL = {"Verified_Registry": "C6E0B4", "Extracted_OpenAccess": "DDEBF7", "Verified_From_Review": "FFE699",
        "Needs_PDF_Verification": "F8CBAD", "User_Entered": "E5D9F2"}

# INN, generation when settled, and the other names papers use (development codes)
DRUGS = [
    ("Crizotinib", "1G", r"crizotinib|pf-?02341066"), ("Ceritinib", "2G", r"ceritinib|ldk-?378"),
    ("Alectinib", "2G", r"alectinib|ch-?5424802|ro-?5424802"), ("Brigatinib", "2G", r"brigatinib|ap-?26113"),
    ("Ensartinib", "2G", r"ensartinib|x-?396"), ("Iruplinalkib", "2G", r"iruplinalkib|wx-?0593"),
    ("Envonalkib", "2G", r"envonalkib|tq-?b3139"), ("Deulorlatinib", "3G", r"deulorlatinib|tgrx-?326"),
    ("Lorlatinib", "3G", r"(?<!deu)lorlatinib|pf-?06463922"), ("Neladalkib", "4G", r"neladalkib|nvl-?655"),
    ("Zotizalkib", "4G", r"zotizalkib|tpx-?0131"), ("Entrectinib", "Multi", r"entrectinib|rxdx-?101"),
    ("Repotrectinib", "Multi", r"repotrectinib|tpx-?0005"), ("Conteltinib", "", r"conteltinib|ct-?707"),
    ("Dirozalkib", "", r"dirozalkib"), ("Ficonalkib", "", r"ficonalkib"),
    ("Gilteritinib", "", r"gilteritinib|asp-?2215"),
]
DRUGS = [(n, g, re.compile(p, re.I)) for n, g, p in DRUGS]
KEY_ALIAS = {"pc_drug": "drug", "pc_gen": "drug_generation", "pc_target": "target", "pc_assay": "assay",
             "pc_ic50": "ic50_nm", "pc_fold": "fold_vs_wt", "pc_tgi": "tgi_pct", "pc_n": "n_per_group",
             "pc_rand": "randomisation", "pc_blind": "blinding", "pc_year": "year", "fold_shift": "fold_vs_wt",
             "fold": "fold_vs_wt", "ic50": "ic50_nm", "tgi": "tgi_pct", "source_quote": "quote",
             "quotation": "quote", "nct_number": "nct", "queue": "queue_item", "type": "row_type",
             "table": "row_type"}
NUMERIC = ["N Total", "N Exp", "N Ctrl", "Orr Exp", "Orr Ctrl", "Hr Pfs", "Hr Lo", "Hr Hi", "Ic Orr Exp",
           "Ic Orr Ctrl", "Hr Os", "Hr Os Lo", "Hr Os Hi", "Ci Width", "Year Readout", "Year First Report",
           "Year Efficacy", "Year", "Ic50 Nm", "Fold Vs Wt", "Comparator Ic50 Nm", "Tgi Pct"]
NUMBER_LIKE = ["Pfs Exp", "Pfs Ctrl", "Os Exp", "Os Ctrl", "Ic Pfs Exp", "Ic Pfs Ctrl", "Kp Uu",
               "N Per Group", "Rigor Score"]
PERCENT = ["Orr Exp", "Orr Ctrl", "Ic Orr Exp", "Ic Orr Ctrl"]
YEARS = ["Year Readout", "Year First Report", "Year Efficacy", "Year"]
RESULTS = {"clinical": ["N Total", "Orr Exp", "Pfs Exp", "Hr Pfs", "Ic Orr Exp", "Os Exp", "Hr Os", "Ic Pfs Exp"],
           "preclinical": ["Ic50 Nm", "Fold Vs Wt", "Tgi Pct", "Kp Uu"]}
VALUE_COLS = {"clinical": ["Orr Exp", "Orr Ctrl", "Pfs Exp", "Pfs Ctrl", "Hr Pfs", "Hr Lo", "Hr Hi", "Ic Orr Exp",
                           "Ic Orr Ctrl", "Ic Pfs Exp", "Os Exp", "Os Ctrl", "Hr Os", "N Total"],
              "preclinical": ["Ic50 Nm", "Fold Vs Wt", "Tgi Pct", "Comparator Ic50 Nm", "Kp Uu"]}
SKIP_KEYS = {"row_type", "queue_item", "quote", "verification", "extracted_at", "pc_id", "generation", "row"}
PLAIN_NUMBER = re.compile(r"^-?\d+(\.\d+)?$")


# ------------------------------------------------------------------ helpers
def num(v):
    """Same rule as analyze_temporal_trends.num: '~4.2', '>1000', '1,200' count."""
    try:
        f = float(str(v).strip().lstrip("~<>").replace(",", ""))
        return f if math.isfinite(f) else None
    except (TypeError, ValueError):
        return None


def blank(v):
    return v is None or str(v).strip() == ""


def title(k):
    """snake_key -> workbook header, the way build_workbook.py made them: ic50_nM -> 'Ic50 Nm'."""
    return " ".join(w[:1].upper() + w[1:].lower() for w in k.split("_"))


def as_number(s):
    s = str(s).strip()
    return int(s) if re.match(r"^-?\d+$", s) else float(s)


def norm_txt(v):
    return re.sub(r"\s+", " ", "" if v is None else str(v)).strip().lower()


def norm_val(v):
    n = num(v)
    return repr(float(n)) if n is not None else norm_txt(v)


def canon_drug(name):
    if blank(name):
        return ""
    t = str(name).strip()
    for inn, _g, rx in DRUGS:
        if rx.search(t):
            return inn
    m = re.match(r"^[^(]+\(([A-Za-z]+)\)$", t)            # "CODE (inn)" for an INN not listed
    if m:
        return m.group(1)[0].upper() + m.group(1)[1:]
    return t[0].upper() + t[1:]


def is_wt(s):
    s = "" if s is None else str(s)
    return bool(re.match(r"^\s*(wt|wild[- ]?type)\b", s, re.I) or re.search(r"\bwild[- ]?type\b|\(wt\)", s, re.I))


def paper_id(r):
    if not blank(r.get("Pmid")):
        return str(r["Pmid"]).strip()
    if not blank(r.get("Paper")):
        return norm_txt(r["Paper"])
    if not blank(r.get("First Author")):
        y = r.get("Year")
        y = int(y) if isinstance(y, float) and y.is_integer() else ("" if y is None else y)
        return "%s %s" % (str(r["First Author"]).lower(), y)
    return ""


def identity(t, r):
    parts = ([r.get("Nct") or "", r.get("Trial"), canon_drug(r.get("Drug")), r.get("Line"), r.get("Year Readout")]
             if t == "clinical" else
             [paper_id(r), canon_drug(r.get("Drug")), r.get("Assay"), r.get("Model"), r.get("Target"),
              r.get("Comparator Drug")])
    return t + "|" + "|".join(norm_val(p) for p in parts)


class DupIndex:
    """A new row duplicates an existing one when the identity matches and every value it gives is equal."""

    def __init__(self):
        self.ix = {}

    def add(self, t, r):
        self.ix.setdefault(identity(t, r), []).append(r)

    def has(self, t, r):
        return any(all(blank(r.get(c)) or norm_val(r.get(c)) == norm_val(o.get(c)) for c in VALUE_COLS[t])
                   for o in self.ix.get(identity(t, r), []))


def z_for(width):
    return 1.96 if width == 95 else NormalDist().inv_cdf(0.5 + width / 200.0)


# ------------------------------------------------------------- workbook io
def header(ws):
    return [c.value for c in ws[1]]


def last_row(ws):
    for r in range(ws.max_row, 1, -1):
        if any(not blank(c.value) for c in ws[r]):
            return r
    return 1


def sheet_rows(ws):
    cols = header(ws)
    return [dict(zip(cols, row)) for row in ws.iter_rows(min_row=2, max_row=last_row(ws), values_only=True)]


def gen_for(t, drug, existing):
    col = "Generation" if t == "clinical" else "Drug Generation"
    counts = {}
    for r in existing[t]:
        if canon_drug(r.get("Drug")) == drug and not blank(r.get(col)):
            counts[r[col]] = counts.get(r[col], 0) + 1
    if counts:
        return max(counts, key=counts.get)
    g = next((g for inn, g, _ in DRUGS if inn == drug), "")
    if g == "Multi":
        return "Multi-target (ALK/ROS1/TRK)" if t == "clinical" else "Multi-target"
    return g


def resolve_queue(v, queue):
    if blank(v):
        return None
    s = str(v).strip()
    m = re.match(r"^#?(\d+)\b", s)
    if m and any(str(q.get("Rank")) == m.group(1) for q in queue):
        return m.group(1)
    low = re.sub(r"^#\d+\s*", "", s.lower())
    for q in queue:
        if str(q.get("Item") or "").lower() == low:
            return str(q["Rank"])
    if len(low) >= 8:
        for q in queue:
            it = str(q.get("Item") or "").lower()
            if it and (low in it or it in low):
                return str(q["Rank"])
    return None


# -------------------------------------------------------------- bundles
def find_bundles():
    found = glob.glob(os.path.join(ROOT, "alk_extracted_bundle*.json")) + \
        glob.glob(os.path.join(ROOT, "alk_extracted_bundle*.txt"))
    if os.path.isdir(INCOMING):
        found += [p for p in glob.glob(os.path.join(INCOMING, "*"))
                  if os.path.isfile(p) and p.lower().endswith((".json", ".txt"))
                  and os.path.basename(p).lower() != "readme.txt"]
    return sorted(set(found))


def parse_bundle(text):
    text = text.lstrip("\ufeff").strip()
    try:
        d = json.loads(text)
    except ValueError:
        d = []
        for i, line in enumerate(l for l in text.splitlines() if l.strip()):
            try:
                d.append(json.loads(line))
            except ValueError:
                raise ValueError("line %d is not JSON" % (i + 1))
    if isinstance(d, list):
        return d
    if isinstance(d, dict):
        if isinstance(d.get("records"), list):
            return d["records"]
        out = [dict(r, row_type=t) for t in ("clinical", "preclinical") for r in (d.get(t) or [])]
        return out or [d]
    raise ValueError("no records found")


def normalise(raw, cols, existing, batch, queue):
    """One bundle record -> (table, row, errors, warnings, queue_rank)."""
    errors, warnings, flat = [], [], {}
    if not isinstance(raw, dict):
        return None, None, ["record is not an object"], warnings, None
    for k, v in raw.items():
        key = re.sub(r"[\s-]+", "_", str(k).strip().lower())
        key = KEY_ALIAS.get(key, key)
        if blank(v):
            continue
        flat[key] = v.strip() if isinstance(v, str) else v

    t = str(flat.get("row_type", "")).lower()
    t = "preclinical" if t.startswith("pre") else "clinical" if t.startswith("clin") else ""
    if not t:
        if any(flat.get(k) for k in ("trial", "nct", "hr_pfs", "orr_exp", "pfs_exp")):
            t = "clinical"
        elif any(flat.get(k) for k in ("ic50_nm", "target", "assay", "tgi_pct")):
            t = "preclinical"
    if not t:
        return None, None, ["cannot tell whether it is clinical or preclinical (set row_type)"], warnings, None
    if t == "preclinical" and flat.get("generation") and not flat.get("drug_generation"):
        flat["drug_generation"] = flat["generation"]
    if flat.get("pc_id"):                                   # older extractor builds: one PMID-or-DOI box
        pid = str(flat["pc_id"])
        m = re.match(r"^(?:pmid:?\s*)?(\d{6,9})$", pid, re.I)
        if m:
            flat.setdefault("pmid", m.group(1))
        elif not flat.get("paper"):
            flat["paper"] = "DOI " + re.sub(r"^doi:?\s*", "", pid, flags=re.I)

    row, unknown = {}, []
    if t == "clinical" and flat.get("generation"):
        row["Generation"] = flat["generation"]
    for k, v in flat.items():
        if k in SKIP_KEYS:
            continue
        h = title(k)
        if h in cols[t]:
            row[h] = v
        else:
            unknown.append(k)
    if unknown:
        warnings.append("ignored unknown field(s): " + ", ".join(unknown))

    quote = str(flat.get("quote") or "").strip()
    if not quote:
        errors.append("no verbatim quote: provenance is required")
    if blank(row.get("Drug")):
        errors.append("no drug")
    else:
        c = canon_drug(row["Drug"])
        if c != row["Drug"]:
            rx = next((rx for inn, _g, rx in DRUGS if inn == c), None)
            rest = re.sub(c, "", str(row["Drug"]), flags=re.I)
            if rx:
                rest = rx.sub("", rest)
            if t == "clinical" and re.sub(r"[()\s,;/-]+", "", rest):   # a dose or schedule the INN drops
                row["Source"] = ((str(row["Source"]) + "; ") if not blank(row.get("Source")) else "") + \
                    "drug as entered: " + str(row["Drug"])
            row["Drug"] = c
        gcol = "Generation" if t == "clinical" else "Drug Generation"
        if blank(row.get(gcol)) or str(row[gcol]).strip().lower() == "multi":
            row[gcol] = gen_for(t, c, existing) or row.get(gcol) or ""
        if blank(row.get(gcol)):
            row.pop(gcol, None)
    # Same rule as the app: accept, name the trial after the source, and say so.
    if t == "clinical" and blank(row.get("Trial")) and blank(row.get("Nct")) and not blank(row.get("Drug")):
        row["Trial"] = str(row["Source"]) if not blank(row.get("Source")) else "%s (trial not named)" % row["Drug"]
        warnings.append('no trial name or NCT number; Trial set to "%s", so edit it in the workbook' % row["Trial"])
    if not blank(row.get("Nct")):
        row["Nct"] = re.sub(r"\s+", "", str(row["Nct"])).upper()
        if not re.match(r"^NCT\d{8}$", row["Nct"]):
            errors.append('NCT number "%s" is not NCT + 8 digits' % row["Nct"])

    for h in NUMERIC:
        if h not in row:
            continue
        n = num(row[h])
        if n is None:
            if not re.match(r"^(nr|ne|not reached)$", str(row[h]).strip(), re.I):
                errors.append('%s "%s" is not a number' % (h, row[h]))
            continue
        if PLAIN_NUMBER.match(str(row[h]).strip()):
            row[h] = as_number(row[h])
        if h in PERCENT and not 0 <= n <= 100:
            errors.append("%s %g is outside 0-100%%" % (h, n))
        if h in YEARS and not 1990 <= n <= 2035:
            errors.append("%s %g is not a plausible year" % (h, n))
        if h == "Ci Width" and not 0 < n < 100:
            errors.append("Ci Width must be between 0 and 100")
        if re.match(r"^(Hr|Ic50|Comparator Ic50|Fold)", h) and n <= 0:
            errors.append("%s must be above 0" % h)
    for h in NUMBER_LIKE:
        if h in row and PLAIN_NUMBER.match(str(row[h]).strip()):
            row[h] = as_number(row[h])
    if not any(not blank(row.get(h)) for h in RESULTS[t]):
        errors.append("no result value (e.g. %s)" % ", ".join(RESULTS[t][:3]))

    # derived fields
    if t == "clinical":
        hr, lo, hi = num(row.get("Hr Pfs")), num(row.get("Hr Lo")), num(row.get("Hr Hi"))
        w = num(row.get("Ci Width")) or 95.0
        if None not in (hr, lo, hi) and not lo <= hr <= hi:
            errors.append("HR %g is not inside its CI %g-%g" % (hr, lo, hi))
        if hr and hr > 0:
            row["Log Hr"] = round(math.log(hr), 4)
        if lo and hi and lo > 0 and hi > 0 and 0 < w < 100:
            row["Se Log Hr"] = round((math.log(hi) - math.log(lo)) / (2 * z_for(w)), 4)
    elif blank(row.get("Fold Vs Wt")) and not is_wt(row.get("Target")) and (num(row.get("Ic50 Nm")) or 0) > 0:
        pid = paper_id(row)
        for r in batch + existing["preclinical"]:
            if (is_wt(r.get("Target")) and canon_drug(r.get("Drug")) == row["Drug"]
                    and (num(r.get("Ic50 Nm")) or 0) > 0 and pid and paper_id(r) == pid
                    and (blank(row.get("Assay")) or blank(r.get("Assay"))
                         or norm_txt(r["Assay"]) == norm_txt(row["Assay"]))):
                row["Fold Vs Wt"] = round(num(row["Ic50 Nm"]) / num(r["Ic50 Nm"]), 1)
                warnings.append("fold-shift %g computed against the wild-type IC50 %s nM from the same paper"
                                % (row["Fold Vs Wt"], r["Ic50 Nm"]))
                break

    ver = str(flat.get("verification") or "User_Entered").strip()
    if ver not in VERIFICATIONS:
        warnings.append('unknown verification "%s", recorded as User_Entered' % ver)
        ver = "User_Entered"
    row["Verification"] = ver
    row["Quote"] = quote

    rank = None
    if not blank(flat.get("queue_item")):
        rank = resolve_queue(flat["queue_item"], queue)
        if not rank:
            warnings.append('queue item "%s" matched nothing in the queue' % flat["queue_item"])
    return t, row, errors, warnings, rank


# --------------------------------------------------------------- writing
def append_rows(ws, rows):
    cols = header(ws)
    base = last_row(ws)
    rid = max([int(n) for n in (num(r.get("Row")) for r in sheet_rows(ws)) if n is not None] or [0])
    vcol = cols.index("Verification") + 1 if "Verification" in cols else None
    qcol = cols.index("Quote") + 1 if "Quote" in cols else None
    for i, row in enumerate(rows, start=1):
        rid += 1
        row = dict(row, Row=rid)
        r = base + i
        for ci, name in enumerate(cols, start=1):
            cell = ws.cell(r, ci)
            tmpl = ws.cell(base, ci) if base > 1 else None
            if tmpl is not None and tmpl.has_style:
                cell.font, cell.border = copy(tmpl.font), copy(tmpl.border)
                cell.alignment, cell.number_format = copy(tmpl.alignment), tmpl.number_format
            v = row.get(name)
            cell.value = None if blank(v) else v
        if vcol:
            ws.cell(r, vcol).fill = PatternFill("solid", fgColor=FILL.get(row["Verification"], "FFFFFF"))
        if qcol:
            ws.cell(r, qcol).alignment = Alignment(wrap_text=True, vertical="top")
    end = base + len(rows)
    if ws.auto_filter.ref:
        ws.auto_filter.ref = re.sub(r"\d+$", str(end), ws.auto_filter.ref)
    # keep the Verification drop-down covering the new rows, and allow User_Entered in it
    for dv in ws.data_validations.dataValidation:
        if dv.formula1 and "Verified_Registry" in dv.formula1:
            if "User_Entered" not in dv.formula1:
                dv.formula1 = dv.formula1.rstrip('"') + ',User_Entered"'
            letter = re.match(r"[A-Z]+", str(dv.sqref).split()[0]).group(0)
            dv.sqref = "%s2:%s%d" % (letter, letter, end)


def mark_queue_done(ws, ranks):
    cols = header(ws)
    if "Rank" not in cols or "Status" not in cols:
        return []
    done = []
    rc, sc = cols.index("Rank") + 1, cols.index("Status") + 1
    dc = cols.index("Date Done") + 1 if "Date Done" in cols else None
    for r in range(2, last_row(ws) + 1):
        if str(ws.cell(r, rc).value) in ranks and ws.cell(r, sc).value != "Done":
            ws.cell(r, sc).value = "Done"
            if dc:
                ws.cell(r, dc).value = datetime.date.today().isoformat()
            done.append(str(ws.cell(r, rc).value))
    return done


# ------------------------------------------------------------- pipeline
def ingest(dry_run):
    bundles = find_bundles()
    if not bundles:
        print("No bundles found (alk_extracted_bundle*.json/.txt in the project folder, or files in incoming/).")
        return True
    if not os.path.exists(WB):
        sys.exit("ALK_Evidence_Database.xlsx not found in %s" % ROOT)
    wb = load_workbook(WB)
    cols = {t: header(wb[s]) for t, s in SHEET.items()}
    existing = {t: sheet_rows(wb[s]) for t, s in SHEET.items()}
    queue = sheet_rows(wb["Extraction_Queue"]) if "Extraction_Queue" in wb.sheetnames else []
    dups = DupIndex()
    for t in SHEET:
        for r in existing[t]:
            dups.add(t, r)

    new = {"clinical": [], "preclinical": []}
    ranks, clean_files = set(), []
    for path in bundles:
        name = os.path.relpath(path, ROOT)
        try:
            with io.open(path, encoding="utf-8-sig") as fh:
                recs = parse_bundle(fh.read())
        except (ValueError, UnicodeDecodeError) as e:
            print("  %s: not a bundle (%s), left in place" % (name, e))
            continue
        added = dup = bad = 0
        batch = []
        for i, raw in enumerate(recs, start=1):
            t, row, errors, warnings, rank = normalise(raw, cols, existing, batch, queue)
            if errors:
                bad += 1
                print("    record %d REJECTED: %s" % (i, "; ".join(errors)))
                continue
            if dups.has(t, row):
                dup += 1
                if rank:
                    ranks.add(rank)
                continue
            dups.add(t, row)
            batch.append(row)
            new[t].append(row)
            added += 1
            if rank:
                ranks.add(rank)
            for w in warnings:
                print("    record %d: %s" % (i, w))
        print("  %s: %d added, %d duplicate(s) skipped, %d rejected" % (name, added, dup, bad))
        if not bad:
            clean_files.append(path)

    n_new = len(new["clinical"]) + len(new["preclinical"])
    queued = sorted(r for r in ranks if any(str(q.get("Rank")) == r and q.get("Status") != "Done" for q in queue))
    print("Rows to add: %d clinical, %d preclinical. Queue items to mark Done: %s"
          % (len(new["clinical"]), len(new["preclinical"]), ", ".join("#" + r for r in queued) or "none"))
    if dry_run:
        print("Dry run: nothing written.")
        return False

    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    if n_new or queued:
        os.makedirs(BACKUPS, exist_ok=True)
        backup = os.path.join(BACKUPS, "ALK_Evidence_Database_%s.xlsx" % stamp)
        shutil.copy2(WB, backup)
        for t, s in SHEET.items():
            if new[t]:
                append_rows(wb[s], new[t])
        if "Extraction_Queue" in wb.sheetnames:
            mark_queue_done(wb["Extraction_Queue"], set(queued))
        try:
            wb.save(WB)
        except PermissionError:
            sys.exit("Could not save ALK_Evidence_Database.xlsx: close it in Excel and run again. Nothing was changed.")
        print("Workbook updated (backup: %s)." % os.path.relpath(backup, ROOT))
    os.makedirs(PROCESSED, exist_ok=True)
    for path in clean_files:
        shutil.move(path, os.path.join(PROCESSED, "%s_%s" % (stamp, os.path.basename(path))))
    if clean_files:
        print("Moved %d finished bundle(s) to incoming/processed/." % len(clean_files))
    return True


def run(script, *args):
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    env["PYTHONPATH"] = LIB + os.pathsep + env.get("PYTHONPATH", "")
    print("\n=== %s %s" % (script, " ".join(args)))
    r = subprocess.run([sys.executable, os.path.join(HERE, script)] + list(args), cwd=ROOT, env=env)
    if r.returncode:
        sys.exit("%s failed (exit %d); later steps were not run." % (script, r.returncode))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--dry-run", action="store_true", help="check bundles and report; change nothing")
    ap.add_argument("--no-rebuild", action="store_true", help="merge bundles only; skip analysis, manuscript, sync")
    a = ap.parse_args()
    try:
        # line-buffered, so these lines stay in order with the sub-steps' output when piped
        sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
    except AttributeError:
        pass
    print("=== merging bundles")
    proceed = ingest(a.dry_run)
    if a.dry_run or a.no_rebuild or not proceed:
        return
    run("analyze_temporal_trends.py")
    run("build_manuscript.py", "--no-analysis")
    run("sync_from_workbook.py")
    print("\nDone. Review the changes, then commit docs/data/ (and the workbook, manuscript) to publish them.")


if __name__ == "__main__":
    main()
