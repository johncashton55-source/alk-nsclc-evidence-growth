"""Give every Extraction_Queue row a complete citation.

sync_from_workbook.py calls fill_workbook() before it writes the JSON. Rows whose
Citation is blank are resolved from the PMIDs, PMC ids and NCT numbers in Links, Pmid,
Nct and Item, using PubMed and ClinicalTrials.gov, and written back to the workbook.
Rows that already have a Citation are left alone: clear the cell to have it rebuilt.

A row about several papers gets one line per paper in Citation, and " | " between the
values in the other columns, in the same order. Where no paper exists, the registry
record is cited, with the sponsor as author and the start year as year.
"""
import html
import json
import re
import time
import urllib.request
from copy import copy

from openpyxl import load_workbook

COLS = ["First Author", "Year", "Journal", "Full Title", "Pmid", "Doi", "Nct", "Citation"]
WIDTHS = [22, 12, 30, 70, 14, 28, 18, 95]
SEP = " | "
EUTILS = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"


def _get(url):
    err = None
    for i in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "python"})
            return json.loads(urllib.request.urlopen(req, timeout=30).read().decode("utf-8"))
        except Exception as e:      # network trouble: retry, then let the caller report it
            err = e
            time.sleep(1 + i)
    raise RuntimeError("%s (%s)" % (url.split("?")[0], err))


def _clean(t):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", html.unescape(t or ""))).strip().rstrip(".")


def _summaries(db, ids):
    out = {}
    for i in range(0, len(ids), 100):
        out.update(_get(EUTILS + "esummary.fcgi?db=%s&retmode=json&id=%s" % (db, ",".join(ids[i:i + 100])))["result"])
        time.sleep(0.4)
    return out


def pubmed(pmids):
    res = _summaries("pubmed", pmids) if pmids else {}
    out = {}
    for p in pmids:
        r = res.get(p, {})
        if "title" not in r or not r.get("title"):
            continue
        names = [a["name"] for a in r.get("authors", []) if a.get("authtype") == "Author"]
        out[p] = {"author": names[0] if names else r.get("sortfirstauthor", ""), "many": len(names) > 1,
                  "year": r["pubdate"][:4], "journal": r.get("fulljournalname") or r["source"],
                  "abbr": r["source"], "title": _clean(r["title"]), "volume": r.get("volume", ""),
                  "pages": r.get("pages", ""), "pmid": p,
                  "doi": next((a["value"] for a in r.get("articleids", []) if a["idtype"] == "doi"), "")}
    return out


def registry(nct):
    p = _get("https://clinicaltrials.gov/api/v2/studies/" + nct)["protocolSection"]
    i = p["identificationModule"]
    return {"author": p["sponsorCollaboratorsModule"]["leadSponsor"]["name"].rstrip(".") + " [sponsor]", "many": False,
            "year": p["statusModule"].get("startDateStruct", {}).get("date", "")[:4],
            "journal": "ClinicalTrials.gov", "abbr": "ClinicalTrials.gov",
            "title": _clean(i.get("officialTitle") or i["briefTitle"]), "volume": "", "pages": "",
            "pmid": "", "doi": "", "nct": nct}


def cite(r):
    where = r["abbr"] + ((" " + r["volume"]) if r["volume"] else "") + ((":" + r["pages"]) if r["pages"] else "")
    s = "%s%s (%s). %s. %s." % (r["author"].rstrip("."), " et al." if r["many"] else "", r["year"], r["title"], where)
    for label, k in (("PMID", "pmid"), ("DOI", "doi"), ("NCT", "nct")):
        if r.get(k):
            s += " %s: %s." % (label, r[k]) if label != "NCT" else " %s." % r[k]
    return s


def _unique(x):
    return list(dict.fromkeys(x))


def fill_workbook(path):
    """Fill blank citations. Returns the number of rows filled; saves only if something changed."""
    wb = load_workbook(path)
    ws = wb["Extraction_Queue"]
    head = [c.value for c in ws[1]]
    changed = False
    for name, w in zip(COLS, WIDTHS):
        if name not in head:
            c = ws.cell(1, len(head) + 1, name)
            c._style = copy(ws.cell(1, 1)._style)
            ws.column_dimensions[c.column_letter].width = w
            head.append(name)
            changed = True
    col = {h: i + 1 for i, h in enumerate(head) if h}
    val = lambda r, h: str(ws.cell(r, col[h]).value or "")

    todo = []
    for r in range(2, ws.max_row + 1):
        if not val(r, "Item") or val(r, "Citation"):
            continue
        links = val(r, "Links")
        todo.append({"r": r, "pmids": _unique(re.findall(r"pubmed\.ncbi\.nlm\.nih\.gov/(\d+)", links) + re.findall(r"\d{6,9}", val(r, "Pmid"))),
                     "pmcs": _unique(re.findall(r"PMC(\d+)", links)),
                     "ncts": _unique(re.findall(r"NCT\d{8}(?!\d)", links + " " + val(r, "Nct") + " " + val(r, "Item")))})
    if todo:
        try:
            pmcs = _unique(p for t in todo for p in t["pmcs"])
            conv = {}
            for k, v in (_summaries("pmc", pmcs) if pmcs else {}).items():
                if k != "uids":
                    conv[k] = next((a["value"] for a in v.get("articleids", []) if a["idtype"] == "pmid"), "")
            for t in todo:
                t["pmids"] = _unique(t["pmids"] + [conv[p] for p in t["pmcs"] if conv.get(p) not in (None, "", "0")])
            papers = pubmed(_unique(p for t in todo for p in t["pmids"]))
            regs = {n: registry(n) for n in _unique(n for t in todo if not t["pmids"] for n in t["ncts"])}
        except RuntimeError as e:
            print("  Extraction_Queue     citations NOT filled, lookup failed: %s" % e)
            todo = []
    # which registration a paper belongs to, for rows that cover more than one trial
    trial = {}
    ct = wb["Clinical_Trials"]
    ch = [c.value for c in ct[1]]
    for row in ct.iter_rows(min_row=2, values_only=True):
        d = dict(zip(ch, row))
        for n in re.findall(r"NCT\d{8}(?!\d)", str(d.get("Nct") or "")):
            trial.setdefault(str(d.get("Pmid") or ""), []).append(n)

    filled = 0
    for t in todo:
        r, recs = t["r"], []
        for p in t["pmids"]:
            if p not in papers:
                print("  Extraction_Queue     item %s: PMID %s not found" % (val(r, "Rank"), p))
                continue
            n = t["ncts"] if len(t["ncts"]) == 1 else _unique(trial.get(p, []))
            recs.append(dict(papers[p], nct=", ".join(n)))
        if not t["pmids"]:
            recs = [regs[n] for n in t["ncts"]]
        if not recs:
            print("  Extraction_Queue     item %s has no citation: add a PMID or NCT link" % val(r, "Rank"))
            continue
        for h, k in zip(COLS[:7], ("author", "year", "journal", "title", "pmid", "doi", "nct")):
            ws.cell(r, col[h]).value = SEP.join(x.get(k, "") or "-" for x in recs) if len(recs) > 1 else recs[0].get(k, "")
        ws.cell(r, col["Citation"]).value = "\n".join(cite(x) for x in recs)
        urls = ["https://pubmed.ncbi.nlm.nih.gov/%s/" % x["pmid"] for x in recs if x["pmid"]]
        urls += ["https://doi.org/" + x["doi"] for x in recs if x["doi"]]
        urls += ["https://pmc.ncbi.nlm.nih.gov/articles/PMC%s/" % p for p in t["pmcs"]]
        urls += ["https://clinicaltrials.gov/study/" + n for n in _unique(t["ncts"] + [n for x in recs for n in (x.get("nct") or "").split(", ") if n])]
        ws.cell(r, col["Links"]).value = " ".join(_unique(urls))
        for h in COLS:
            ws.cell(r, col[h])._style = copy(ws.cell(r, col["Why It Matters"])._style)
        filled += 1
    if filled or changed:
        ws.auto_filter.ref = ws.dimensions
        wb.save(path)
    print("  Extraction_Queue     %d citation(s) filled" % filled)
    return filled
