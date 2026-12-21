# -*- coding: utf-8 -*-
"""Temporal and translational analysis of the ALK evidence database.

Reads ALK_Evidence_Database.xlsx (the live database) and runs, in the spirit of
the CB2 temporal meta-analysis blueprint:

  A  Clinical temporal trends   readout year vs log hazard ratio, ORR, median PFS
  B  Generational step-up       log HR by drug generation, and the decline-effect
                                test of first vs later readouts of the same trial
  C  Rigor trajectories         blinded central review vs investigator assessment,
                                randomisation, trial size over time, and
                                meta-regression of effect size on rigor
  D  Small-study effects        Egger-type regression of log HR on its standard error
  E  Preclinical potency        log10 IC50 against wild-type and against G1202R over
                                time, mutation fold-shifts, and reporting of rigor items
  F  Signal emergence           lag between the first preclinical demonstration of a
                                capability and the clinical readout that shows it

Writes  manuscript/figures/*.png   (300 dpi)
        manuscript/tables/*.md
        manuscript/results_auto.json   (every number the manuscript quotes)

Run:  PYTHONPATH=scripts/lib python scripts/analyze_temporal_trends.py
"""
import io
import json
import math
import os
import sys
from datetime import date

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HERE, "scripts", "lib"))

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy import stats
from openpyxl import load_workbook

FIG = os.path.join(HERE, "manuscript", "figures")
TAB = os.path.join(HERE, "manuscript", "tables")
for d in (FIG, TAB):
    os.makedirs(d, exist_ok=True)

plt.rcParams.update({"figure.dpi": 110, "savefig.dpi": 300, "font.size": 9,
                     "axes.spines.top": False, "axes.spines.right": False,
                     "axes.titlesize": 10, "axes.labelsize": 9, "legend.frameon": False})
GEN_COLOUR = {"1G": "#4C72B0", "2G": "#DD8452", "3G": "#55A868", "4G": "#C44E52"}
RES = {"generated": str(date.today())}


# --------------------------------------------------------------------- utils
def read_sheet(wb, name):
    ws = wb[name]
    cols = [c.value for c in ws[1]]
    out = []
    for row in ws.iter_rows(min_row=2, values_only=True):
        out.append(dict(zip(cols, row)))
    return out


def num(v):
    try:
        f = float(str(v).strip().lstrip("~<>").replace(",", ""))
        return f if math.isfinite(f) else None
    except (TypeError, ValueError):
        return None


def ols(x, y, w=None):
    """Weighted least squares with t-test on the slope. Returns a dict."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    n = len(x)
    if n < 3:
        return {"n": n, "slope": None, "p": None}
    w = np.ones(n) if w is None else np.asarray(w, float)
    X = np.column_stack([np.ones(n), x])
    W = np.diag(w)
    beta = np.linalg.lstsq(X.T @ W @ X, X.T @ W @ y, rcond=None)[0]
    resid = y - X @ beta
    dof = n - 2
    s2 = float(resid.T @ W @ resid) / dof
    cov = s2 * np.linalg.inv(X.T @ W @ X)
    se = math.sqrt(cov[1, 1])
    t = beta[1] / se if se else float("nan")
    p = 2 * stats.t.sf(abs(t), dof)
    ss_tot = float(((y - np.average(y, weights=w)) ** 2 * w).sum())
    r2 = 1 - float((resid ** 2 * w).sum()) / ss_tot if ss_tot else float("nan")
    return {"n": n, "slope": round(beta[1], 5), "intercept": round(beta[0], 4),
            "se": round(se, 5), "t": round(t, 3), "p": round(p, 5),
            "r2": round(r2, 3), "ci_lo": round(beta[1] - 1.96 * se, 5),
            "ci_hi": round(beta[1] + 1.96 * se, 5)}


def spearman(x, y):
    if len(x) < 4:
        return {"n": len(x), "rho": None, "p": None}
    rho, p = stats.spearmanr(x, y)
    n = len(x)
    z = 0.5 * math.log((1 + rho) / (1 - rho)) if abs(rho) < 1 else float("nan")
    sez = 1 / math.sqrt(n - 3) if n > 3 else float("nan")
    lo, hi = math.tanh(z - 1.96 * sez), math.tanh(z + 1.96 * sez)
    return {"n": n, "rho": round(float(rho), 3), "p": round(float(p), 5),
            "ci_lo": round(lo, 3), "ci_hi": round(hi, 3)}


def table(name, header, rows, note=""):
    lines = ["| " + " | ".join(header) + " |",
             "|" + "|".join(["---"] * len(header)) + "|"]
    for r in rows:
        lines.append("| " + " | ".join("" if c is None else str(c) for c in r) + " |")
    if note:
        lines += ["", note]
    with io.open(os.path.join(TAB, name + ".md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    return rows


def hr_ci(r):
    """HR with its interval; missing bounds print as NR rather than None-None."""
    h, lo, hi = r.get("Hr Pfs"), r.get("Hr Lo"), r.get("Hr Hi")
    if h in (None, ""):
        return "NR"
    if lo in (None, "") or hi in (None, ""):
        return "%s (NR)" % h
    w = num(r.get("Ci Width")) or 95.0
    return "%s (%s-%s)%s" % (h, lo, hi, "" if abs(w - 95.0) < 0.01 else " [%g%% CI]" % w)


def fmt_p(p):
    if p is None:
        return "n/a"
    return "< 0.001" if p < 0.001 else "= %.3f" % p


# ---------------------------------------------------------------------- load
wb = load_workbook(os.path.join(HERE, "ALK_Evidence_Database.xlsx"), data_only=True)
CLIN = read_sheet(wb, "Clinical_Trials")
PRE = read_sheet(wb, "Preclinical_Studies")
for r in CLIN:
    # Year Efficacy is filled where the recorded efficacy result was published before the row's
    # latest report (PROFILE 1014, J-ALEX: the later paper is the final OS analysis).
    r["_year"] = num(r.get("Year Efficacy")) or num(r.get("Year Readout"))
    # Log Hr / Se Log Hr are added by build_workbook.py. Rows that arrive by any other
    # route - notably an export from the curation app - carry only the raw HR and its
    # interval, so derive the transform here rather than silently dropping the row from
    # every hazard-ratio model. Ci Width is respected where given (INSPIRE reports 98.02%).
    r["_loghr"] = num(r.get("Log Hr"))
    r["_se"] = num(r.get("Se Log Hr"))
    if r["_loghr"] is None:
        _hr = num(r.get("Hr Pfs"))
        if _hr is not None and _hr > 0:
            r["_loghr"] = math.log(_hr)
            r["_loghr_derived"] = True
    if r["_se"] is None:
        _lo, _hi = num(r.get("Hr Lo")), num(r.get("Hr Hi"))
        _w = num(r.get("Ci Width")) or 95.0
        _z = 1.96 if _w == 95.0 else float(stats.norm.ppf(0.5 + _w / 200))
        if _lo is not None and _hi is not None and _lo > 0 and _hi > 0:
            r["_se"] = (math.log(_hi) - math.log(_lo)) / (2 * _z)
    r["_gen"] = (r.get("Generation") or "").strip()
    r["_rand"] = (r.get("Randomised") or "").strip() == "Yes"
    # Trials name independent central review differently. A mixed label such as
    # "Investigator/BICR" counts as investigator until the recorded value is traced.
    r["_blindread"] = (r.get("Assessor") or "").upper().startswith(
        ("BICR", "BIRC", "IRC", "IRR", "ICR", "IRF"))
    r["_n"] = num(r.get("N Total"))
    r["_orr"] = num(r.get("Orr Exp"))
    r["_pfs"] = num(r.get("Pfs Exp"))
    r["_icorr"] = num(r.get("Ic Orr Exp"))
# Preclinical sources name the same compound by development code or by INN, so
# "AP26113 (brigatinib)" and "Brigatinib" were being counted and plotted as two drugs.
# Collapse to the INN. Codes with no INN (TAE684, X-376) are left alone.
DRUG_ALIAS = {
    "ap26113": "Brigatinib",
    "pf-06463922": "Lorlatinib",
    "nvl-655": "Neladalkib",
    "tpx-0131": "Zotizalkib",
    "x-396": "Ensartinib",
}


def canon_drug(name):
    """AP26113 (brigatinib) -> Brigatinib; Brigatinib -> Brigatinib."""
    if not name:
        return name
    t = str(name).strip()
    code = t.split("(")[0].strip().lower()
    if code in DRUG_ALIAS:
        return DRUG_ALIAS[code]
    if t.lower() in DRUG_ALIAS:
        return DRUG_ALIAS[t.lower()]
    # "CODE (inn)" with an INN we do not have in the map: prefer the INN
    if "(" in t and t.endswith(")"):
        inn = t[t.index("(") + 1:-1].strip()
        if inn and " " not in inn and not any(ch.isdigit() for ch in inn):
            return inn[0].upper() + inn[1:]
    return t


_alias_merged = {}
for r in PRE:
    _orig = r.get("Drug")
    _c = canon_drug(_orig)
    if _c != _orig:
        _alias_merged.setdefault(_c, set()).add(str(_orig))
    r["Drug"] = _c
RES["drug_name_canonicalisation"] = {k: sorted(v) for k, v in sorted(_alias_merged.items())}

for r in PRE:
    r["_year"] = num(r.get("Year"))
    r["_ic50"] = num(r.get("Ic50 Nm"))
    r["_fold"] = num(r.get("Fold Vs Wt"))
    r["_rig"] = num(r.get("Rigor Score"))

RES["counts"] = {
    "clinical_rows": len(CLIN),
    "clinical_trials_unique": len({r.get("Nct") for r in CLIN if r.get("Nct")}),
    "clinical_randomised_rows": sum(1 for r in CLIN if r["_rand"]),
    "clinical_patients_randomised": int(sum(r["_n"] for r in CLIN if r["_rand"] and r["_n"]
                                            and r.get("Year Readout"))),
    "clinical_with_loghr": sum(1 for r in CLIN if r["_loghr"] is not None),
    "clinical_with_loghr_ci": sum(1 for r in CLIN if r["_loghr"] is not None and r["_se"]),
    "preclinical_rows": len(PRE),
    "preclinical_papers": len({r.get("Paper") for r in PRE}),
    "preclinical_with_ic50": sum(1 for r in PRE if r["_ic50"] is not None),
    "preclinical_drugs": len({r.get("Drug") for r in PRE}),
    "preclinical_targets": len({r.get("Target") for r in PRE if r.get("Target")}),
}
vc = {}
for r in CLIN + PRE:
    k = r.get("Verification") or "Unspecified"
    vc[k] = vc.get(k, 0) + 1
RES["verification"] = vc

# ================================================= A. clinical temporal trend
# Adjuvant trials report disease-free survival, not PFS in advanced disease. They are
# kept in the database but excluded from every time-to-event trend, because a DFS of
# 74.6 months in resected disease is not on the same scale as PFS in stage IV.
ADJ = [r for r in CLIN if str(r.get("Line", "")).strip() == "Adjuvant"]
ADV = [r for r in CLIN if str(r.get("Line", "")).strip() != "Adjuvant"]
RES["A_adjuvant_rows_excluded"] = {
    "k": len(ADJ), "trials": sorted({str(r.get("Trial") or "") for r in ADJ}),
    "reason": "endpoint is disease-free survival in resected disease, not PFS in advanced disease"}
# Several trials contribute both a subgroup readout (intracranial, CNS) and successive
# data cuts of the same overall population. Pooling them treats one trial as several
# independent studies and double-counts the largest trials, so trial-level regressions
# use one row per registration: the latest readout of the overall population.
SUBGROUP_MARKERS = ("intracranial", "cns subgroup", "cns-only", "(cns", "brain met")


def is_subgroup(r):
    t = str(r.get("Trial") or "").lower()
    return any(m in t for m in SUBGROUP_MARKERS)


def one_per_trial(rows):
    """Keep the latest overall-population readout per registration."""
    best = {}
    for r in rows:
        if is_subgroup(r):
            continue
        key = r.get("Nct") or str(r.get("Trial") or "").split("(")[0].strip()
        cur = best.get(key)
        if cur is None or (r["_year"] or 0) > (cur["_year"] or 0):
            best[key] = r
    return sorted(best.values(), key=lambda r: (r["_year"] or 0, str(r.get("Trial") or "")))


hr_all = [r for r in ADV if r["_loghr"] is not None and r["_year"]]
hr_overall = [r for r in hr_all if not is_subgroup(r)]   # all cuts, overall population
hr = one_per_trial(hr_all)                               # one row per registration
RES["A_deduplication"] = {
    "rows_with_loghr": len(hr_all),
    "subgroup_rows_excluded": sorted(str(r.get("Trial")) for r in hr_all if is_subgroup(r)),
    "superseded_cuts_excluded": sorted(
        str(r.get("Trial")) for r in hr_overall
        if not any(x is r for x in hr)),
    "registrations_analysed": len(hr),
    "note": "Fig. 1A, Fig. 2C, Fig. 4G and the meta-regression use one latest "
            "overall-population readout per registration. Table 1 lists every row, and "
            "Fig. 2D links successive cuts of one population.",
}
RES["A_loghr_vs_year"] = ols([r["_year"] for r in hr], [r["_loghr"] for r in hr])
wvals = [1 / (r["_se"] ** 2) if r["_se"] else 1.0 for r in hr]
RES["A_loghr_vs_year_weighted"] = ols([r["_year"] for r in hr], [r["_loghr"] for r in hr], wvals)
RES["A_loghr_vs_year_spearman"] = spearman([r["_year"] for r in hr], [r["_loghr"] for r in hr])

# TO CHECK (Extraction_Queue #52): the PFS and response-rate trends below still count
# repeat cuts and cohorts of one trial separately; only the HR analyses use one_per_trial.
# control-arm drift: is the comparator improving too?
ctrl = [r for r in ADV if r["_rand"] and num(r.get("Pfs Ctrl")) and r["_year"]]
RES["A_control_pfs_vs_year"] = ols([r["_year"] for r in ctrl], [num(r.get("Pfs Ctrl")) for r in ctrl])
exp1 = [r for r in ADV if r["_pfs"] is not None and r["_year"]]
RES["A_exp_pfs_vs_year"] = ols([r["_year"] for r in exp1], [r["_pfs"] for r in exp1])
orr = [r for r in ADV if r["_orr"] is not None and r["_year"]]
RES["A_orr_vs_year"] = ols([r["_year"] for r in orr], [r["_orr"] for r in orr])
ico = [r for r in ADV if r["_icorr"] is not None and r["_year"]]
RES["A_icorr_vs_year"] = ols([r["_year"] for r in ico], [r["_icorr"] for r in ico])

fig, ax = plt.subplots(1, 2, figsize=(9.2, 3.6))
for g in ("1G", "2G", "3G", "4G"):
    s = [r for r in hr if r["_gen"] == g]
    if s:
        ax[0].errorbar([r["_year"] for r in s], [r["_loghr"] for r in s],
                       yerr=[1.96 * (r["_se"] or 0) for r in s], fmt="o", ms=5,
                       color=GEN_COLOUR[g], label=g, capsize=2, lw=0.8, alpha=.85)
xs = np.array([r["_year"] for r in hr], float)
b = RES["A_loghr_vs_year"]
gx = np.linspace(xs.min(), xs.max(), 50)
ax[0].plot(gx, b["intercept"] + b["slope"] * gx, "k--", lw=1.2,
           label="slope %.3f/yr, p %s" % (b["slope"], fmt_p(b["p"])))
ax[0].axhline(0, color="grey", lw=.6)
ax[0].set_xlabel("Year of readout")
ax[0].set_ylabel("log hazard ratio for PFS")
ax[0].set_title("A. Clinical effect size over time")
ax[0].legend(fontsize=7)
for g in ("1G", "2G", "3G", "4G"):
    s = [r for r in exp1 if r["_gen"] == g]
    if s:
        ax[1].scatter([r["_year"] for r in s], [r["_pfs"] for r in s], s=26,
                      color=GEN_COLOUR[g], label=g, alpha=.85)
be = RES["A_exp_pfs_vs_year"]
gx = np.linspace(min(r["_year"] for r in exp1), max(r["_year"] for r in exp1), 50)
ax[1].plot(gx, be["intercept"] + be["slope"] * gx, "k--", lw=1.2,
           label="slope %.2f mo/yr, p %s" % (be["slope"], fmt_p(be["p"])))
bc = RES["A_control_pfs_vs_year"]
gx2 = np.linspace(min(r["_year"] for r in ctrl), max(r["_year"] for r in ctrl), 50)
ax[1].plot(gx2, bc["intercept"] + bc["slope"] * gx2, ":", color="grey", lw=1.4,
           label="comparator arm, p %s" % fmt_p(bc["p"]))
ax[1].scatter([r["_year"] for r in ctrl], [num(r.get("Pfs Ctrl")) for r in ctrl], s=16,
              facecolors="none", edgecolors="grey", label="comparator arm")
ax[1].set_xlabel("Year of readout")
ax[1].set_ylabel("Median PFS (months)")
ax[1].set_title("B. Median PFS, experimental and comparator arms")
ax[1].legend(fontsize=7)
fig.tight_layout()
fig.savefig(os.path.join(FIG, "fig1_clinical_temporal.png"))
plt.close(fig)

# ======================================= B. generational step-up and decline
bygen = {}
for r in hr:
    bygen.setdefault(r["_gen"], []).append(r["_loghr"])
RES["B_loghr_by_generation"] = {g: {"k": len(v), "mean_logHR": round(float(np.mean(v)), 4),
                                    "mean_HR": round(float(np.exp(np.mean(v))), 3),
                                    "min_HR": round(float(np.exp(min(v))), 3),
                                    "max_HR": round(float(np.exp(max(v))), 3)}
                                for g, v in sorted(bygen.items())}
groups = [v for g, v in sorted(bygen.items()) if len(v) >= 2]
if len(groups) >= 2:
    H, p = stats.kruskal(*groups)
    RES["B_kruskal_generation"] = {"H": round(float(H), 3), "p": round(float(p), 5),
                                   "groups": len(groups)}

# decline effect: within a trial, does the effect attenuate at later data cuts?
# Successive cuts of the SAME population only: linking PROFILE 1014 (intracranial)
# to PROFILE 1014 (ITT) drew a line between two different populations.
bytrial = {}
for r in hr_overall:
    bytrial.setdefault(r.get("Nct") or r.get("Trial"), []).append(r)
deltas = []
for k, v in bytrial.items():
    if len(v) < 2:
        continue
    v = sorted(v, key=lambda r: r["_year"])
    deltas.append({"trial": v[0].get("Trial"), "first_year": v[0]["_year"],
                   "last_year": v[-1]["_year"],
                   "first_HR": round(math.exp(v[0]["_loghr"]), 3),
                   "last_HR": round(math.exp(v[-1]["_loghr"]), 3),
                   "delta_logHR": round(v[-1]["_loghr"] - v[0]["_loghr"], 4)})
RES["B_within_trial_drift"] = deltas
if len(deltas) >= 3:
    d = [x["delta_logHR"] for x in deltas]
    w = stats.wilcoxon(d) if any(abs(z) > 1e-9 for z in d) else None
    RES["B_within_trial_drift_test"] = {
        "k_trials": len(d), "median_delta_logHR": round(float(np.median(d)), 4),
        "mean_delta_logHR": round(float(np.mean(d)), 4),
        "wilcoxon_p": round(float(w.pvalue), 4) if w else None,
        "interpretation": "positive delta = effect looks weaker at the later data cut"}

fig, ax = plt.subplots(1, 2, figsize=(9.2, 3.6))
gs = sorted(bygen)
ax[0].boxplot([np.exp(bygen[g]) for g in gs],
              tick_labels=["%s\n(k=%d)" % (g, len(bygen[g])) for g in gs], widths=.55,
              medianprops={"color": "k"}, showfliers=False)
for i, g in enumerate(gs, 1):
    y = np.exp(bygen[g])
    ax[0].scatter(np.random.normal(i, .055, len(y)), y, s=26, color=GEN_COLOUR.get(g, "grey"),
                  alpha=.85, zorder=3)
ax[0].axhline(1, color="grey", lw=.6)
ax[0].set_ylabel("Hazard ratio for PFS (vs comparator)")
ax[0].set_xlabel("Drug generation")
ax[0].set_title("C. Generational step-up in hazard ratio")
ax[0].invert_yaxis()
for d in deltas:
    ax[1].plot([d["first_year"], d["last_year"]], [d["first_HR"], d["last_HR"]],
               "-o", ms=4, lw=1, alpha=.8)
    ax[1].annotate(d["trial"].split("(")[0].strip()[:18], (d["last_year"], d["last_HR"]),
                   fontsize=6, xytext=(3, 0), textcoords="offset points", va="center")
ax[1].set_xlabel("Year of data cut")
ax[1].set_ylabel("Hazard ratio for PFS")
ax[1].set_title("D. Same trial, successive data cuts")
ax[1].invert_yaxis()
if deltas:   # headroom for the trial labels drawn to the right of the last point
    _x0 = min(d["first_year"] for d in deltas)
    _x1 = max(d["last_year"] for d in deltas)
    ax[1].set_xlim(_x0 - 0.6, _x1 + 3.4)
fig.tight_layout()
fig.savefig(os.path.join(FIG, "fig2_generation_decline.png"))
plt.close(fig)

# ================================================== C. rigor over time + RoB
rig = [r for r in CLIN if r["_year"]]
RES["C_randomised_fraction_by_era"] = {}
for lo, hi in ((2010, 2014), (2015, 2018), (2019, 2022), (2023, 2027)):
    s = [r for r in rig if lo <= r["_year"] <= hi]
    if s:
        RES["C_randomised_fraction_by_era"]["%d-%d" % (lo, hi)] = {
            "k": len(s),
            "randomised_pct": round(100 * sum(1 for r in s if r["_rand"]) / len(s), 1),
            "central_review_pct": round(100 * sum(1 for r in s if r["_blindread"]) / len(s), 1),
            "median_N": int(np.median([r["_n"] for r in s if r["_n"]])) if any(r["_n"] for r in s) else None}
RES["C_trial_size_vs_year"] = ols([r["_year"] for r in rig if r["_n"]],
                                  [r["_n"] for r in rig if r["_n"]])
# does rigor moderate the reported effect?
mod = [r for r in hr if r["_n"]]
if len(mod) >= 6:
    X = np.column_stack([np.ones(len(mod)),
                         [r["_year"] - 2010 for r in mod],
                         [1.0 if r["_blindread"] else 0.0 for r in mod],
                         [math.log(r["_n"]) for r in mod]])
    y = np.array([r["_loghr"] for r in mod])
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    resid = y - X @ beta
    dof = len(mod) - X.shape[1]
    s2 = float(resid @ resid) / dof
    cov = s2 * np.linalg.inv(X.T @ X)
    names = ["intercept", "year_since_2010", "central_review", "log_N"]
    RES["C_meta_regression_logHR"] = {
        n: {"beta": round(float(b), 4), "se": round(float(math.sqrt(cov[i, i])), 4),
            "p": round(float(2 * stats.t.sf(abs(b / math.sqrt(cov[i, i])), dof)), 4)}
        for i, (n, b) in enumerate(zip(names, beta))}
    RES["C_meta_regression_logHR"]["k"] = len(mod)

# preclinical rigor reporting over time
prig = [r for r in PRE if r["_year"] and r["_rig"] is not None and r.get("Assay") != "To be extracted"]
seen, prows = set(), []
for r in prig:
    key = (r.get("Paper"), r.get("First Author"))
    if key in seen:
        continue
    seen.add(key)
    prows.append(r)
RES["E_rigor_vs_year_paper_level"] = ols([r["_year"] for r in prows], [r["_rig"] for r in prows])
RES["E_rigor_paper_level"] = {
    "k_papers": len(prows),
    "reporting_randomisation_pct": round(100 * sum(1 for r in prows
                                                   if str(r.get("Randomisation", "")).startswith("Yes")) / len(prows), 1),
    "reporting_blinding_pct": round(100 * sum(1 for r in prows
                                              if "not reported" not in str(r.get("Blinding", "")).lower()
                                              and r.get("Blinding")) / len(prows), 1),
    "sample_size_calc_pct": round(100 * sum(1 for r in prows
                                            if str(r.get("Sample Size Calc", "")).startswith("Yes")) / len(prows), 1)}

fig, ax = plt.subplots(1, 2, figsize=(9.2, 3.6))
eras = list(RES["C_randomised_fraction_by_era"])
xr = np.arange(len(eras))
ax[0].bar(xr - .2, [RES["C_randomised_fraction_by_era"][e]["randomised_pct"] for e in eras],
          .38, label="Randomised", color="#4C72B0")
ax[0].bar(xr + .2, [RES["C_randomised_fraction_by_era"][e]["central_review_pct"] for e in eras],
          .38, label="Blinded central review", color="#DD8452")
ax[0].set_xticks(xr)
ax[0].set_xticklabels(eras, fontsize=8)
ax[0].set_ylabel("Percent of readouts")
ax[0].set_xlabel("Era of readout")
ax[0].set_title("E. Clinical design rigor by era")
ax[0].legend(fontsize=7)
ax[1].scatter([r["_year"] for r in prows], [r["_rig"] for r in prows], s=34, color="#55A868")
pr = RES["E_rigor_vs_year_paper_level"]
if pr.get("slope") is not None:
    gx = np.linspace(min(r["_year"] for r in prows), max(r["_year"] for r in prows), 40)
    ax[1].plot(gx, pr["intercept"] + pr["slope"] * gx, "k--", lw=1.2,
               label="slope %.3f/yr, p %s" % (pr["slope"], fmt_p(pr["p"])))
    ax[1].legend(fontsize=7)
ax[1].set_ylim(-0.3, 4.3)
ax[1].set_xlabel("Year of publication")
ax[1].set_ylabel("Rigor score (0-4)")
ax[1].set_title("F. Preclinical rigor reporting over time")
fig.tight_layout()
fig.savefig(os.path.join(FIG, "fig3_rigor.png"))
plt.close(fig)

# ======================================================= D. small-study effect
eg = [r for r in hr if r["_se"]]
if len(eg) >= 5:
    se = np.array([r["_se"] for r in eg])
    y = np.array([r["_loghr"] for r in eg])
    prec = 1 / se
    # Egger: standard normal deviate on precision
    e = ols(prec, y / se)
    RES["D_egger"] = {"k": len(eg), "intercept_bias": e["intercept"],
                      "slope": e["slope"], "p_slope": e["p"],
                      "note": "regression of logHR/SE on 1/SE; a non-zero intercept indicates asymmetry"}
    eb = ols(se, y)
    RES["D_loghr_vs_se"] = eb
    fig, ax = plt.subplots(figsize=(4.6, 4.0))
    for g in ("1G", "2G", "3G", "4G"):
        s = [r for r in eg if r["_gen"] == g]
        if s:
            ax.scatter([r["_loghr"] for r in s], [r["_se"] for r in s], s=30,
                       color=GEN_COLOUR[g], label=g, alpha=.85)
    ax.invert_yaxis()
    ax.set_xlabel("log hazard ratio")
    ax.set_ylabel("Standard error of log HR")
    ax.set_title("G. Funnel plot, randomised ALK trials\nEgger slope p %s" % fmt_p(eb["p"]))
    ax.legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "fig4_funnel.png"))
    plt.close(fig)

# ============================================== E. preclinical potency trends
wt = [r for r in PRE if r["_ic50"] and r["_year"] and str(r.get("Target", "")).startswith("WT")
      and "viabilit" in str(r.get("Assay", "")).lower() + str(r.get("Assay", "")).lower()]
wt = [r for r in PRE if r["_ic50"] and r["_year"] and str(r.get("Target", "")).upper().startswith("WT")]
g1202 = [r for r in PRE if r["_ic50"] and r["_year"] and str(r.get("Target", "")).strip() == "G1202R"]
for key, s in (("E_wt_potency_vs_year", wt), ("E_g1202r_potency_vs_year", g1202)):
    if len(s) >= 4:
        RES[key] = ols([r["_year"] for r in s], [math.log10(r["_ic50"]) for r in s])
        RES[key]["median_IC50_nM"] = round(float(np.median([r["_ic50"] for r in s])), 2)
        RES[key]["k"] = len(s)

# per-drug summary against the two bottleneck targets
drug_rows = []
for d in sorted({r.get("Drug") for r in PRE if r.get("Drug")}):
    s = [r for r in PRE if r.get("Drug") == d and r["_ic50"]]
    if not s:
        continue
    w = [r["_ic50"] for r in s if str(r.get("Target", "")).upper().startswith("WT")]
    g = [r["_ic50"] for r in s if str(r.get("Target", "")).strip() == "G1202R"]
    c = [r["_ic50"] for r in s if "/" in str(r.get("Target", "")) and "G1202R" in str(r.get("Target", ""))]
    drug_rows.append([d, str(s[0].get("Drug Generation") or ""), len(s),
                      round(float(np.median(w)), 2) if w else None,
                      round(float(np.median(g)), 2) if g else None,
                      round(float(np.median(g)) / float(np.median(w)), 1) if w and g else None,
                      round(float(np.median(c)), 2) if c else None])
drug_rows.sort(key=lambda r: (str(r[1] or ""), str(r[0] or "")))
table("table2_preclinical_potency",
      ["Drug", "Generation", "Comparisons (k)", "Median IC50 wild-type (nM)",
       "Median IC50 G1202R (nM)", "G1202R fold-shift", "Median IC50 G1202R compound (nM)"],
      drug_rows,
      "Medians across all assays and papers in the database. Fold-shift is the ratio of the two "
      "medians and is indicative only; within-paper fold-shifts are in the Preclinical_Studies tab.")
RES["E_drug_potency_table"] = drug_rows

fig, ax = plt.subplots(1, 2, figsize=(9.2, 3.6))
for s, lab, col, a in ((wt, "Wild-type ALK fusion", "#4C72B0", ax[0]),
                       (g1202, "G1202R", "#C44E52", ax[0])):
    if s:
        a.scatter([r["_year"] for r in s], [r["_ic50"] for r in s], s=22, color=col,
                  label="%s (k=%d)" % (lab, len(s)), alpha=.7)
for key, col in (("E_wt_potency_vs_year", "#4C72B0"), ("E_g1202r_potency_vs_year", "#C44E52")):
    b = RES.get(key)
    if b and b.get("slope") is not None:
        src = wt if "wt" in key else g1202
        gx = np.linspace(min(r["_year"] for r in src), max(r["_year"] for r in src), 40)
        ax[0].plot(gx, 10 ** (b["intercept"] + b["slope"] * gx), "--", color=col, lw=1.2)
ax[0].set_yscale("log")
ax[0].set_xlabel("Year of publication")
ax[0].set_ylabel("IC50 (nM, log scale)")
ax[0].set_title("H. Preclinical potency over time")
ax[0].legend(fontsize=7)
folds = [r for r in PRE if r["_fold"] and r["_fold"] > 0 and str(r.get("Target", "")).strip() == "G1202R"]
bydrug = {}
for r in folds:
    bydrug.setdefault(r.get("Drug"), []).append(r["_fold"])
items = sorted(bydrug.items(), key=lambda kv: np.median(kv[1]))
ax[1].barh([k for k, v in items], [float(np.median(v)) for k, v in items],
           color=[GEN_COLOUR.get(next((r.get("Drug Generation") for r in folds
                                       if r.get("Drug") == k), ""), "grey") for k, v in items])
ax[1].set_xscale("log")
ax[1].set_xlabel("Median G1202R fold-shift vs wild-type (log scale)")
ax[1].axvline(1, color="grey", lw=.6)
ax[1].set_title("I. Who covers the G1202R bottleneck")
ax[1].tick_params(axis="y", labelsize=7)
fig.tight_layout()
fig.savefig(os.path.join(FIG, "fig5_preclinical_potency.png"))
plt.close(fig)

# ============================================ F. translational signal emergence
# A capability is dated by the first preclinical paper that demonstrates it and by
# the first clinical readout that reports the matching endpoint for the same drug.
# The pairs live in the Capability_Pairs tab. Clinical Problem Year is the year the problem
# was reported in patients; it is filled only for pairs coded Led By = Clinic.
def _yr(v):
    v = num(v)
    return int(v) if v else None


if "Capability_Pairs" not in wb.sheetnames:
    raise SystemExit("ALK_Evidence_Database.xlsx has no Capability_Pairs tab, which Table 3 and Fig. 6 need. "
                     "Restore it from data in docs/data/reference_tabs.json or from git.")
LAG = [{"capability": r["Capability"], "led_by": r.get("Led By"),
        "problem_year": _yr(r.get("Clinical Problem Year")),
        "problem_source": r.get("Clinical Problem Source"), "problem_pmid": r.get("Clinical Problem Pmid"),
        "preclinical_year": _yr(r["Preclinical Year"]), "preclinical_source": r["Preclinical Source"],
        "clinical_year": _yr(r.get("Clinical Readout Year")), "clinical_source": r["Clinical Readout Source"]}
       for r in read_sheet(wb, "Capability_Pairs")]
for L in LAG:
    L["lag_years"] = (L["clinical_year"] - L["preclinical_year"]) if L["clinical_year"] else None
    L["response_years"] = (L["preclinical_year"] - L["problem_year"]) if L["problem_year"] else None
lags = [L["lag_years"] for L in LAG if L["lag_years"] is not None]
RES["F_signal_emergence"] = LAG
RES["F_lag_summary"] = {"k": len(lags), "median_lag_years": float(np.median(lags)),
                        "mean_lag_years": round(float(np.mean(lags)), 2),
                        "range": [min(lags), max(lags)]}
RES["F_lag_trend"] = ols([L["preclinical_year"] for L in LAG if L["lag_years"] is not None], lags)
# the step before the lag: problem reported in patients -> preclinical solution published
_led = [L for L in LAG if L["led_by"] == "Clinic" and L["response_years"] is not None and L["clinical_year"]]
RES["F_clinic_first"] = {
    "k_clinic_led": len(_led), "k_with_readout": len(lags),
    "median_response_years": float(np.median([L["response_years"] for L in _led])),
    "response_range": [min(L["response_years"] for L in _led), max(L["response_years"] for L in _led)],
    "median_full_cycle_years": float(np.median([L["clinical_year"] - L["problem_year"] for L in _led])),
    "full_cycle_range": [min(L["clinical_year"] - L["problem_year"] for L in _led),
                         max(L["clinical_year"] - L["problem_year"] for L in _led)],
    "note": "clinical problem dates come from key papers, not a systematic search"} if _led else {}
table("table3_signal_emergence",
      ["Capability", "Problem first reported in patients", "First preclinical demonstration",
       "Years, problem to solution", "First clinical readout", "Lag (years)"],
      [[L["capability"],
        ("%s (%s (PMID %s))" % (L["problem_year"], L["problem_source"], L["problem_pmid"])) if L["problem_year"]
        else {"Bench": "Bench-led"}.get(L["led_by"], "Not assessed"),
        "%s (%s)" % (L["preclinical_year"], L["preclinical_source"]),
        L["response_years"] if L["response_years"] is not None else "-",
        ("%s (%s)" % (L["clinical_year"], L["clinical_source"])) if L["clinical_year"] else L["clinical_source"],
        L["lag_years"] if L["lag_years"] is not None else "open"] for L in LAG],
      "Dates are the year of the publication or readout recorded in the Capability_Pairs tab of the "
      "database. Dates for problems reported in patients come from key papers, not a systematic "
      "search, so earlier reports may exist. Bench-led: no clinical report set the problem. Lag is "
      "from preclinical demonstration to clinical readout. The compound-mutation and TRK-selectivity "
      "readouts are conference-reported and provisional.")

fig, ax = plt.subplots(figsize=(8.4, 4.2))
for i, L in enumerate(LAG):
    y = len(LAG) - i
    ax.plot([L["preclinical_year"], L["clinical_year"] or 2027], [y, y], "-",
            color="#999999", lw=1.4, zorder=1)
    ax.scatter(L["preclinical_year"], y, s=70, marker="o", color="#55A868", zorder=3,
               label="Preclinical demonstration" if i == 0 else None)
    if L["clinical_year"]:
        ax.scatter(L["clinical_year"], y, s=70, marker="s", color="#4C72B0", zorder=3,
                   label="Clinical readout" if i == 0 else None)
        ax.annotate("%d yr" % L["lag_years"],
                    ((L["preclinical_year"] + L["clinical_year"]) / 2, y), fontsize=7,
                    xytext=(0, 5), textcoords="offset points", ha="center")
    else:
        ax.scatter(2027, y, s=70, marker=">", color="#C44E52", zorder=3,
                   label="Awaiting clinical readout" if i == len(LAG) - 1 else None)
# blank band above the top row, so the upper-left legend sits on empty canvas
# instead of over the first capability (the lower right holds the 2026-27 degrader row)
ax.set_ylim(0.4, len(LAG) + 2.0)
ax.set_yticks(range(1, len(LAG) + 1))
ax.set_yticklabels([L["capability"] for L in reversed(LAG)], fontsize=7.5)
ax.set_xlabel("Year")
ax.set_title("J. Where the signal emerges: preclinical capability to clinical readout")
# upper left is empty: the 2026-2027 degrader markers sit at the lower right
ax.legend(fontsize=7, loc="upper left")
ax.grid(axis="x", alpha=.25)
fig.tight_layout()
fig.savefig(os.path.join(FIG, "fig6_signal_emergence.png"))
plt.close(fig)

# ---------------------------------------------------------------- main table
table("table1_clinical_randomised",
      ["Trial", "Generation", "Line", "N", "Assessor", "PFS exp (mo)", "PFS ctrl (mo)",
       "HR (95% CI)", "log HR", "SE", "Year", "Verification"],
      [[r.get("Trial") + (" [subgroup]" if is_subgroup(r) else ""),
        r["_gen"], r.get("Line"), r.get("N Total"), r.get("Assessor"),
        r.get("Pfs Exp"), r.get("Pfs Ctrl"), hr_ci(r),
        round(r["_loghr"], 4), round(r["_se"], 4) if r["_se"] else None, int(r["_year"]), r.get("Verification")]
       for r in sorted(hr_all, key=lambda x: (str(x["_gen"] or ""), x["_year"] or 0))],
      "Every randomised readout with an extractable hazard ratio, including subgroup readouts "
      "and successive data cuts of one trial, which are not independent of one another. NR, not "
      "reported. Rows marked [subgroup] and all but the latest cut of each registration are "
      "excluded from the pooled regressions in Figs 1A, 2C and 4G.")

with io.open(os.path.join(HERE, "manuscript", "results_auto.json"), "w", encoding="utf-8") as fh:
    json.dump(RES, fh, indent=1, ensure_ascii=False)

print("Analysis complete.")
print("  clinical rows %d (randomised with HR: %d)" % (RES["counts"]["clinical_rows"],
                                                       RES["counts"]["clinical_with_loghr"]))
print("  preclinical comparisons %d from %d papers" % (RES["counts"]["preclinical_rows"],
                                                       RES["counts"]["preclinical_papers"]))
print("  log HR vs year: slope %.4f/yr, p %s" % (RES["A_loghr_vs_year"]["slope"],
                                                 fmt_p(RES["A_loghr_vs_year"]["p"])))
print("  median translational lag: %.1f years" % RES["F_lag_summary"]["median_lag_years"])
print("  figures ->", FIG)
print("  tables  ->", TAB)
