# -*- coding: utf-8 -*-
"""Rebuild the living manuscript from the current database.

  1  runs scripts/analyze_temporal_trends.py (unless --no-analysis), which
     re-reads ALK_Evidence_Database.xlsx and rewrites the figures, the tables
     and manuscript/results_auto.json
  2  creates manuscript/working_manuscript.md on first run from the template
     below, which follows the structure of the CB2 temporal meta-analysis
  3  refreshes every <!-- AUTO:name --> ... <!-- /AUTO:name --> block in the
     manuscript with the current numbers, leaving your own prose untouched
  4  renders manuscript/ALK_Temporal_Metascience_Draft.docx with the figures
     and tables embedded

Run:  PYTHONPATH=scripts/lib python scripts/build_manuscript.py
      PYTHONPATH=scripts/lib python scripts/build_manuscript.py --no-analysis
"""
import io
import json
import os
import re
import subprocess
import sys
from datetime import date

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HERE, "scripts", "lib"))
MS = os.path.join(HERE, "manuscript")
MD = os.path.join(MS, "working_manuscript.md")
FIGDIR = os.path.join(MS, "figures")
TABDIR = os.path.join(MS, "tables")


def p(v):
    if v is None:
        return "n/a"
    return "*p* < 0.001" if v < 0.001 else "*p* = %.3f" % v


def sl(d, unit="", dp=3, per="year"):
    """Format a slope with its CI."""
    if not d or d.get("slope") is None:
        return "not estimable"
    return "%.*f%s per %s (95%% CI %.*f to %.*f; %s)" % (
        dp, d["slope"], unit, per, dp, d["ci_lo"], dp, d["ci_hi"], p(d["p"]))


# --------------------------------------------------------------- AUTO blocks
def blocks(R):
    c = R["counts"]
    v = R["verification"]
    tot = sum(v.values())
    gen = R["B_loghr_by_generation"]
    kw = R.get("B_kruskal_generation", {})
    lag = R["F_lag_summary"]
    B = {}

    B["data_summary"] = (
        "As at %s the database holds **%d clinical readout rows** covering %d distinct trial "
        "registrations, and **%d preclinical comparisons** drawn from %d papers, %d compounds "
        "and %d distinct ALK targets (wild-type fusions and named resistance substitutions). "
        "Of the clinical rows, %d are randomised comparisons and %d carry an extractable hazard "
        "ratio (%d with a confidence interval). The randomised rows total %s patients, counting "
        "a trial once for each of its readouts. "
        "Provenance of the %d value-bearing rows is %s."
        % (R["generated"], c["clinical_rows"], c["clinical_trials_unique"],
           c["preclinical_rows"], c["preclinical_papers"], c["preclinical_drugs"],
           c["preclinical_targets"], c["clinical_randomised_rows"], c["clinical_with_loghr"],
           c["clinical_with_loghr_ci"],
           "{:,}".format(c["clinical_patients_randomised"]), tot,
           "; ".join("%s *n* = %d (%.0f%%)" % (k.replace("_", " "), n, 100.0 * n / tot)
                     for k, n in sorted(v.items(), key=lambda kv: -kv[1]))))

    dd = R.get("A_deduplication", {})
    if dd:
        B["data_summary"] += (
            "\n\nOne trial can contribute a subgroup readout and several successive data cuts, "
            "which are not independent of one another. The pooled trial-level regressions "
            "therefore use **one readout per registration** - the latest analysis of the overall "
            "population - reducing %d rows carrying a hazard ratio to **%d registrations**. "
            "This excludes %d subgroup readout(s) (%s) and %d superseded data cut(s) (%s). "
            "Every row remains in Table 1, and Figure 2D uses the successive cuts directly."
            % (dd["rows_with_loghr"], dd["registrations_analysed"],
               len(dd["subgroup_rows_excluded"]), "; ".join(dd["subgroup_rows_excluded"]) or "none",
               len(dd["superseded_cuts_excluded"]),
               "; ".join(dd["superseded_cuts_excluded"]) or "none"))

    adj = R.get("A_adjuvant_rows_excluded", {})
    es, cs = R["A_exp_pfs_vs_year"]["slope"], R["A_control_pfs_vs_year"]["slope"]
    share = (cs / es) if es else 0
    pace = ("at a very similar pace" if share > 0.8 else
            "at more than half that pace" if share > 0.5 else
            "at about a third of that pace" if share > 0.25 else
            "more slowly")
    gloss = ("A substantial share of the apparent progress in absolute terms - roughly %.0f%% of "
             "the annual gain - is therefore a property of the control condition improving, "
             "because the comparator shifted from platinum chemotherapy to crizotinib and then "
             "to second-generation inhibitors, rather than of a widening margin. The margin "
             "itself is widening, but at about %.2f months per year, not %.2f."
             % (100 * share, es - cs, es)) if 0 < share < 1 else (
        "The comparator arm is not improving, so the absolute gain reflects the experimental "
        "drugs alone.")
    B["clinical_trend"] = (
        "Across randomised readouts in advanced disease (*k* = %d; the %d adjuvant readouts are "
        "excluded because they report disease-free survival), the log hazard ratio for "
        "progression-free survival changed by %s. The precision-weighted estimate was %s. "
        "There is therefore **no evidence of a smooth calendar-time improvement** in relative "
        "effect size.\n\n"
        "Absolute progression-free survival tells a different story. Median PFS in the "
        "experimental arm rose by %s. Median PFS in the **comparator** arm rose %s, by %s. %s "
        "Intracranial response rate showed %s."
        % (R["A_loghr_vs_year"]["n"], adj.get("k", 0), sl(R["A_loghr_vs_year"]),
           sl(R["A_loghr_vs_year_weighted"]),
           sl(R["A_exp_pfs_vs_year"], " months", 2), pace,
           sl(R["A_control_pfs_vs_year"], " months", 2), gloss,
           sl(R["A_icorr_vs_year"], " percentage points", 2)))

    drift = R.get("B_within_trial_drift_test", {})
    g3 = gen.get("3G", {})
    thin = [g for g, d in gen.items() if d["k"] < 2]
    if g3.get("k", 0) >= 2:
        third = ("Only the third generation separates clearly (%.3f, *k* = %d)."
                 % (g3.get("mean_HR", float("nan")), g3["k"]))
    elif g3:
        third = ("The third generation sits far below both (%.3f), but after deduplication that "
                 "rests on a **single registration** (CROWN) and cannot be tested against the "
                 "others. The earlier, larger apparent step was an artefact of counting three "
                 "data cuts of that one trial as three studies."
                 % g3.get("mean_HR", float("nan")))
    else:
        third = "No third-generation randomised hazard ratio is yet in the database."
    B["generation_step"] = (
        "Grouping registrations by drug generation gives mean hazard ratios of %s. A "
        "Kruskal-Wallis test across the generations with at least two independent registrations "
        "was %s (*H* = %s, %s%s). First- and second-generation inhibitors have almost identical "
        "mean hazard ratios (%.3f and %.3f), because the second-generation trials were run "
        "against crizotinib while the first-generation trials were run against chemotherapy. %s"
        "\n\nWithin trials reporting more than one data cut of the same population (*k* = %s), "
        "the median change in log hazard ratio from the first to the last analysis was %s "
        "(Wilcoxon %s). A positive value would indicate the classic decline effect, in which the "
        "initial estimate is the most favourable one. %s"
        % (", ".join("%s **HR = %.3f** (*k* = %d)" % (g, d["mean_HR"], d["k"])
                     for g, d in gen.items()),
           "significant" if kw.get("p", 1) < 0.05 else "not significant",
           kw.get("H"), p(kw.get("p")),
           (", with %s excluded as single-registration" % ", ".join(sorted(thin))) if thin else "",
           gen.get("1G", {}).get("mean_HR", float("nan")),
           gen.get("2G", {}).get("mean_HR", float("nan")),
           third,
           drift.get("k_trials"), drift.get("median_delta_logHR"),
           p(drift.get("wilcoxon_p")),
           "On the present data the drift is slightly negative, that is, longer follow-up has so "
           "far made these drugs look better rather than worse - the opposite of the decline "
           "effect, and a consequence of mature PFS curves in trials that had not reached their "
           "median at the interim cut."
           if (drift.get("median_delta_logHR") or 0) <= 0 else
           "On the present data the drift is positive, consistent with a decline effect."))

    era = R["C_randomised_fraction_by_era"]
    mr = R.get("C_meta_regression_logHR", {})
    pr = R["E_rigor_paper_level"]
    B["rigor"] = (
        "Clinical design rigor by era of readout: %s. Trial size changed by %s, %s.\n\n"
        "In a meta-regression of log hazard ratio on year, blinded central review and log trial "
        "size (*k* = %s), none of the moderators reached significance: year %s, central review "
        "%s, log *N* %s. Open-label design is near-universal in this literature, so the usual "
        "blinding contrast is unavailable; independent central review is the only workable proxy "
        "and it does not predict effect size here.\n\n"
        "Preclinical reporting is markedly weaker and is **not improving**. Across %d papers "
        "contributing potency or efficacy values, %.0f%% reported randomisation of animals, "
        "%.0f%% reported any blinding of outcome assessment and %.0f%% reported a sample-size "
        "calculation. The paper-level rigor score changed by %s."
        % ("; ".join("%s, %.0f%% randomised, %.0f%% central review, median *N* = %s"
                     % (k, d["randomised_pct"], d["central_review_pct"], d["median_N"])
                     for k, d in era.items()),
           sl(R["C_trial_size_vs_year"], " patients", 1),
           ("so there is no clear trend" if (R["C_trial_size_vs_year"].get("p") or 1) >= 0.05 else
            "so trials are getting **smaller** as the field matures"
            if R["C_trial_size_vs_year"]["slope"] < 0 else
            "so trials are getting **larger** as the field matures"),
           mr.get("k"),
           p(mr.get("year_since_2010", {}).get("p")),
           p(mr.get("central_review", {}).get("p")),
           p(mr.get("log_N", {}).get("p")),
           pr["k_papers"], pr["reporting_randomisation_pct"],
           pr["reporting_blinding_pct"], pr["sample_size_calc_pct"],
           sl(R["E_rigor_vs_year_paper_level"], " points")))

    eg = R.get("D_loghr_vs_se", {})
    B["small_study"] = (
        "Regressing the log hazard ratio on its standard error across randomised readouts "
        "(*k* = %s) gave a slope of %s. %s"
        % (eg.get("n"), sl(eg, "", 2, per="unit of standard error"),
           "The negative slope means that less precise trials report larger benefits, the "
           "signature of a small-study effect; with this few trials it is suggestive rather than "
           "conclusive, and the funnel in Figure 4 should be read with that caution."
           if (eg.get("slope") or 0) < 0 and (eg.get("p") or 1) < 0.15 else
           "There is no clear asymmetry at present."))

    wt = R.get("E_wt_potency_vs_year", {})
    g12 = R.get("E_g1202r_potency_vs_year", {})
    B["preclinical_potency"] = (
        "Potency against the **wild-type** ALK fusion has not improved materially: log10 IC50 "
        "changed by %s (*k* = %s comparisons, median IC50 %s nM). Potency against **G1202R**, "
        "the solvent-front substitution that defines the clinical bottleneck after a "
        "second-generation inhibitor, improved by %s (*k* = %s, median IC50 %s nM) - a fall of "
        "roughly %.0f%% in IC50 per year.\n\n"
        "This dissociation is the central preclinical result. Medicinal chemistry in this field "
        "has not been optimising general potency, which was already sub-nanomolar by 2011; it has "
        "been optimising coverage of the specific mutation that the clinic kept returning. "
        "Effect size grows where the bottleneck is, and nowhere else."
        % (sl(wt, " log10 units", 4), wt.get("k"), wt.get("median_IC50_nM"),
           sl(g12, " log10 units", 4), g12.get("k"), g12.get("median_IC50_nM"),
           100 * (1 - 10 ** (g12.get("slope", 0))) if g12.get("slope") else 0))

    cf = R["F_clinic_first"]
    B["signal_emergence"] = (
        "Pairing each preclinical capability with the first clinical readout that reports the "
        "matching endpoint gives a median lag of **%.1f years** (mean %.2f, range %d-%d, *k* = %d "
        "capability pairs). The lag is not shortening over the series (%s).\n\n"
        "This lag covers only the step from bench to clinic. In %d of the %d pairs with a "
        "clinical readout, the problem had already been reported in patients before the preclinical "
        "solution was published, by a median of %.1f years (range %d-%d; Table 3). From that first "
        "report to the clinical readout of a solution took a median of %.1f years (range %d-%d). The "
        "remaining pairs were led by the bench: "
        "inhibition of wild-type EML4-ALK and the general potency gain of the second generation. "
        "The G1202R compound-mutation and ALK-over-TRK selectivity pairs are the two "
        "currently open at the clinical end, and both rest on conference-reported data."
        % (lag["median_lag_years"], lag["mean_lag_years"], lag["range"][0], lag["range"][1],
           lag["k"], sl(R["F_lag_trend"], " years", 3),
           cf["k_clinic_led"], cf["k_with_readout"], cf["median_response_years"], *cf["response_range"],
           cf["median_full_cycle_years"], *cf["full_cycle_range"]))

    B["limitations_counts"] = (
        "%d of %d value-bearing rows (%.0f%%) still carry *Needs_PDF_Verification* or "
        "*Verified_From_Review* status and are excluded from no analysis but weaken several of "
        "them, particularly the fourth-generation column, which currently has no peer-reviewed "
        "clinical efficacy publication."
        % (v.get("Needs_PDF_Verification", 0) + v.get("Verified_From_Review", 0), tot,
           100.0 * (v.get("Needs_PDF_Verification", 0) + v.get("Verified_From_Review", 0)) / tot))
    return B


TEMPLATE = """# Where the signal emerges: a living temporal meta-analysis of preclinical and clinical evidence for ALK inhibitors in ALK-positive non-small-cell lung cancer

J. C. Ashton
Department of Pharmacology and Toxicology, University of Otago, Dunedin, New Zealand

*Living draft. Regenerated by `scripts/build_manuscript.py`; blocks marked AUTO are rewritten from the database on every build and should not be edited by hand.*

---

## Abstract

**Background.** Discussion of the translatability crisis usually assumes one direction of travel: large preclinical effects are carried to the clinic and shrink or vanish there. ALK-positive non-small-cell lung cancer, a target pursued through successive drug generations, offers a test of a different model, in which clinical failure sets the preclinical agenda. Whether the reported benefit of each generation reflects real pharmacological advance, a moving comparator, or the familiar biases of a maturing literature has not been examined quantitatively.

**Methods.** We built a living database of clinical readouts and preclinical potency comparisons for ALK inhibitors, extracting values from posted registry results, open-access full text and abstracts, and flagging the provenance of every value. We modelled effect size against year of readout in both arms of the literature, tested generational step-changes and within-trial decline effects, tracked risk-of-bias and rigor reporting over time, and measured the lag between the first preclinical demonstration of a capability and the first clinical readout that reports it.

**Results.** <!-- AUTO:abstract_results -->pending first build<!-- /AUTO:abstract_results -->

**Conclusions.** The growth of this evidence base is bottleneck-driven rather than uniform, and its pattern is consistent with clinic-led "reverse translation": resistance, central nervous system progression and toxicity seen in patients defined most of the problems that preclinical work then solved. Potency has advanced sharply against G1202R, a resistance mutation that limits treatment in the clinic, while showing no detectable improvement against wild-type target. Hazard ratios have shown no clear trend while the comparator improved, which is better read as cumulative gain than as stagnation. Preclinical rigor reporting has not improved over nineteen years. Translation may be more reliable where clinical failure defines the preclinical question, but a single field, studied through its successes, cannot establish this.

---

## 1. Introduction

Meta-research on preclinical literatures has repeatedly found two things: effect sizes that shrink as a field matures, and risk-of-bias items that are reported rarely and do not improve with time. Together they underpin what is often called the translatability crisis, in which large effects at the bench fail to appear at the bedside. That account assumes translation runs in one direction. It also comes overwhelmingly from fields where the preclinical and clinical arms are loosely coupled, so that a decline in preclinical effect size cannot be checked against what happened to patients.

ALK-positive non-small-cell lung cancer is different. The EML4-ALK fusion was identified in 2007 (PMID 17625570), the first clinical results for an inhibitor were published in 2010, and four drug generations have followed in a tight, legible sequence. After that initial laboratory discovery, much of the preclinical agenda was set by the clinic: later compounds were aimed at resistance mechanisms, an anatomical sanctuary or toxicity that earlier drugs had exposed in patients. We call this pattern reverse translation. The two arms of the literature talk to each other continuously and on a short timescale, which makes the field a natural experiment for a question that is usually out of reach: **where does the signal actually emerge, and does the preclinical arm lead or follow?**

This manuscript addresses three questions.

1. **Does effect size grow?** Relative (hazard ratio) and absolute (median PFS, response rate) effect size are modelled against year of readout, and against drug generation, to separate genuine step-changes from calendar drift and from an improving comparator.
2. **Does rigor grow with it?** Design features in the clinical arm and reported risk-of-bias items in the preclinical arm are tracked over time and tested as moderators of reported effect size.
3. **Where does the signal emerge first?** Each preclinical capability is dated and paired with the clinical readout that reports it, to measure the translational lag. The Discussion then asks whether the clinic had already posed the problem that each capability solved.

The methodological template is a temporal meta-analysis of preclinical CB2 agonist studies in pain, which combined comparison-level extraction, two-tier aggregation, a four-item rigor score and multilevel meta-regression. We follow its structure, with the standardisation changes that a two-arm, two-species evidence base requires.

---

## 2. Methods

### 2.1 Search and sources

Searches were run on 21 December 2026 across PubMed (E-utilities), ClinicalTrials.gov (API v2) and Europe PMC. Broad searches covered ALK-positive NSCLC clinical trials, randomised trials, preclinical ALK inhibitor pharmacology, resistance mechanisms and CNS activity; targeted searches named each trial and each foundational preclinical paper. Every query string, its date and its hit count are recorded in the `Search_Log` tab of the database and in `extraction_logs/`.

### 2.2 Extraction and provenance

The unit of extraction in the clinical arm is one reported analysis: a trial, a data cut and a population. Successive data cuts of one trial are separate rows and are never treated as independent studies. The unit in the preclinical arm is one comparison: a drug tested against one target in one assay in one paper.

Every value carries a `Verification_Status` and the sentence or registry field it was read from:

- `Verified_Registry` - posted ClinicalTrials.gov results
- `Extracted_OpenAccess` - abstract or open-access full text
- `Verified_From_Review` - the 2025 narrative review only, not yet checked against a primary source
- `Needs_PDF_Verification` - not obtainable from any source readable without subscription access

No value is recorded without a quotation. Values taken from the review are stored in a separate column from values taken from primary sources, and every disagreement between them is recorded in the `Review_Conflicts` tab rather than silently resolved.

### 2.3 Effect-size metrics

**Clinical.** The primary metric is the log hazard ratio for progression-free survival, logHR = ln(HR), with standard error (ln U - ln L) / 2*z*, where *z* follows the interval width the trial reports (1.96 for 95%, 2.33 for the 98.02% interval in INSPIRE). Each result is dated by the year it was first published, not by a later report that repeats it; where that could not be established from the abstracts, the year of the latest report is used. Secondary metrics are median PFS in months in both arms, objective response rate, intracranial objective response rate and overall survival. Adjuvant trials report disease-free survival in resected disease and are excluded from time-to-event trends.

**Preclinical.** The primary metric is IC50 in nanomolar, with the mutation fold-shift IC50(mutant) / IC50(wild-type) computed within paper and assay, never across papers. In vivo efficacy is recorded as percent tumour growth inhibition; note that definitions differ between papers, with some capping at 100% and others using a scale on which 200% denotes complete regression, and the two are not pooled without rescaling. Where a paper reports group means with standard errors, SD = SEM sqrt(N) and Hedges' *g* = *J* (m1 - m2) / s_pooled with *J* = 1 - 3 / (4(N1 + N2) - 1).

### 2.4 Rigor and risk of bias

Clinical rows record randomisation, masking, and who assessed the scans (blinded independent central review versus investigator). Because almost every ALK trial is open-label, masking has essentially no variance in this literature and independent central review is used as the workable rigor contrast.

Preclinical rows score 0-4, one point each for randomisation of animals, blinded outcome assessment, a stated sample-size calculation and a reported group size. "Not reported" is held distinct from "No". In vitro-only rows score zero by construction and are excluded from rigor analyses rather than counted as low rigor.

### 2.5 Analysis

Effect size is regressed on year of readout by ordinary and precision-weighted least squares, with Spearman correlations and Fisher-z intervals as a distribution-free check. Generational differences are tested by Kruskal-Wallis. The decline effect is tested within trials, by comparing the first and last data cut of each trial. Small-study effects are assessed by regressing logHR on its standard error. Rigor is entered as a moderator in a meta-regression of logHR on year, central review and log trial size. Translational lag is the difference in years between the first preclinical demonstration of a capability and the first clinical readout reporting it. Where the problem had been reported in patients before the preclinical solution was published, the year of that report is also recorded, and the pair is classed as clinic-led. Those dates come from key papers rather than a systematic search.

All analyses are in `scripts/analyze_temporal_trends.py` and run directly against the live workbook, so every number below regenerates when the database changes.

---

## 3. Results

### 3.1 The living database

<!-- AUTO:data_summary -->pending first build<!-- /AUTO:data_summary -->

### 3.2 Clinical effect size over time

<!-- AUTO:clinical_trend -->pending first build<!-- /AUTO:clinical_trend -->

![Figure 1](figures/fig1_clinical_temporal.png)

**Figure 1.** Clinical effect size over time. **A**, log hazard ratio for PFS by year of readout, coloured by drug generation, with 95% confidence intervals. **B**, median PFS in the experimental and comparator arms.

### 3.3 Generational step-up and the decline effect

<!-- AUTO:generation_step -->pending first build<!-- /AUTO:generation_step -->

![Figure 2](figures/fig2_generation_decline.png)

**Figure 2.** **C**, hazard ratio by drug generation. **D**, successive data cuts of the same trial.

### 3.4 Rigor over time, and as a moderator

<!-- AUTO:rigor -->pending first build<!-- /AUTO:rigor -->

![Figure 3](figures/fig3_rigor.png)

**Figure 3.** **E**, clinical design rigor by era. **F**, preclinical rigor score by year of publication.

### 3.5 Small-study effects

<!-- AUTO:small_study -->pending first build<!-- /AUTO:small_study -->

![Figure 4](figures/fig4_funnel.png)

**Figure 4.** Funnel plot of randomised ALK trials.

### 3.6 Preclinical potency: general versus bottleneck-specific

<!-- AUTO:preclinical_potency -->pending first build<!-- /AUTO:preclinical_potency -->

![Figure 5](figures/fig5_preclinical_potency.png)

**Figure 5.** **H**, IC50 against wild-type ALK and against G1202R over time. **I**, median G1202R fold-shift by compound.

### 3.7 Where the signal emerges

<!-- AUTO:signal_emergence -->pending first build<!-- /AUTO:signal_emergence -->

![Figure 6](figures/fig6_signal_emergence.png)

**Figure 6.** Preclinical capability to clinical readout, by capability.

---

## 4. Discussion

The headline result is that this evidence base does **not** grow the way the standard meta-research narrative predicts, and it does not grow the way the field's own generational story implies either. Its pattern is better explained by a cycle in which the clinic poses the problems and the bench solves them.

**Reframing the translatability crisis.** The usual account of translational failure is unidirectional: a large effect is found at the bench, carried to patients, and evaporates. ALK-positive lung cancer began in that direction. Soda and colleagues identified the EML4-ALK fusion in 2007 (PMID 17625570), and crizotinib carried the discovery into the clinic. From then on the main direction reversed. The problems that shaped later compounds were largely found in patients whose treatment had stopped working or was poorly tolerated. This is reverse translation, and it changes what a preclinical experiment is for. Its task is no longer to predict whether a target matters in patients, which is already known, but to solve a defined problem in a validated target.

**A bidirectional cycle led by the clinic.** The cycle has four steps. Clinical failure defines the molecular problem; preclinical work on mechanism and structure-guided design solves it; trials test the solution against the standard of care of the day; and longer survival on the new drug exposes the next problem. Five of the seven capability pairs with a clinical readout in section 3.7 fit this pattern, in that the problem was reported in patients before the preclinical solution was published:

- *The L1196M gatekeeper mutation* was found in a patient relapsing on an ALK inhibitor in 2010 (PMID 20979473). Compounds covering it were published in 2011.
- *Central nervous system progression.* In 2011, a patient whose brain metastases had progressed on crizotinib was found to have very little drug in the cerebrospinal fluid, about 0.3% of the plasma level (PMID 21422405, as reported in PMID 26342831). Intracranial activity of alectinib in animal models followed in 2014.
- *G1202R.* Solvent-front mutations were described in crizotinib-resistant tumours in 2012 (PMID 22277784), and lorlatinib's activity against G1202R was published in 2014 (PMID 24819116). Repeat biopsies then showed that G1202R becomes more frequent after second-generation inhibitors (PMID 27432227).
- *Compound mutations* were found in 7 of 20 biopsies from patients whose disease had progressed on lorlatinib in 2018 (PMID 29650534). Potent inhibition of G1202R/L1196M was published in 2021.
- *TRK-mediated neurotoxicity.* Lorlatinib's phase 1 trial reported cognitive effects in 24% of patients and a dose-limiting neurocognitive toxicity in 2017 (PMID 29074098); pooled data in 2019 put central nervous system effects of any kind at about 40% (PMID 30890623). NVL-655, designed to avoid the TRK inhibition considered dose-limiting in the clinic, was published in 2024 (PMID 39269178).

The other two pairs, inhibition of wild-type EML4-ALK and the general potency gain of the second generation, were led by the bench. The two directions also overlap. The same 2018 study predicted compound mutations by mutagenesis in cells and confirmed them in patients, and the one-year interval for L1196M is too short for the drugs that covered it to have been designed from scratch in response.

**What the two arms measure over time.** Meta-research usually expects effect sizes to shrink as replications of a finding accumulate. That decline-effect framework assumes repeated estimates of one fixed parameter, and neither arm of this literature supplies them, so it does not apply here in any straightforward way. The two arms also measure different things, and their trends need to be read separately.

*The preclinical arm tracks sequential solutions to distinct engineering problems.* Each new compound is a designed response to a specific clinical failure, not a further estimate of the potency of its predecessors. Potency against wild-type ALK was high early and shows no detectable improvement since, as expected once a problem has largely been solved. Potency against G1202R, the substitution that emerged as a leading cause of clinical resistance to second-generation inhibitors, has improved steeply. The two slopes describe successive medicinal-chemistry bottlenecks, one passed early and one attacked later, rather than the growth or decay of a single effect.

*The clinical arm measures comparative efficacy against a moving comparator.* A hazard ratio in this field is not an explanatory biological effect size. It is the benefit of a new drug relative to the standard of care of its day, and that standard has moved from chemotherapy to crizotinib to alectinib. Crizotinib was tested against chemotherapy (hazard ratios 0.40 to 0.49); second-generation inhibitors in the first-line setting were then mostly tested against crizotinib (0.33 to 0.51), and lorlatinib against crizotinib (0.19). A flat trend in hazard ratio across these trials is therefore not stagnation. Holding a strong hazard ratio against an active and increasingly effective control means that each advance is built on the last: a cumulative efficacy ratchet, in which relative gains compound multiplicatively. The rise in absolute PFS in both the experimental and the control arms is what such a ratchet would produce.

Two limits apply. Compounding hazard ratios across trials is an indirect comparison, which assumes similar populations and proportional hazards, so we use it to interpret the trend and do not estimate a cumulative effect. The ratchet has also not yet been shown at its latest step: the only completed randomised comparison with alectinib in the database, ALTA-3, found no PFS advantage for brigatinib (hazard ratio 0.97) in crizotinib-pretreated patients, and the first-line comparison of neladalkib with alectinib or lorlatinib (ALKAZAR) is still under way.

**Against the generational narrative.** The near-identical mean hazard ratios of first- and second-generation inhibitors do not mean that the second generation added nothing, because the two were mostly measured against different controls. Nor do they show an equal step with every generation: the third rests on a single registration. Any synthesis that pools hazard ratios across these eras without modelling the comparator will mislead.

**On rigor.** The preclinical arm reports blinding in a small minority of papers, with no improvement across nineteen years, which replicates what has been found in every preclinical field examined. In the clinical arm there is no clear trend in trial size. Many readouts nevertheless rest on modest numbers, because the biomarker-defined population is small and the effect sizes are large, and that leaves the literature vulnerable to the small-study effects examined in section 3.5.

**What the cycle explains.** Reverse translation offers one account of three results that look unrelated, or even disappointing, when read separately. First, wild-type potency stays flat while G1202R potency steepens because effort followed the clinical bottleneck; once crizotinib had shown that ALK inhibition works, further wild-type potency was no longer the limiting problem. Second, hazard ratios hold steady because each successful solution becomes, in time, the control that the next must beat; this is the cumulative efficacy ratchet described above, seen from the clinical side. Third, the median lag of about three years from preclinical demonstration to clinical readout looks like the working time of an iterative programme rather than delay or failed replication. For the five clinic-led problems above, the preceding step, from report in patients to published preclinical solution, took between one and seven years.

**Implications for the translatability crisis.** If this reading is right, part of the crisis is a problem of question selection as well as of rigor. Preclinical rigor reporting here is as poor as elsewhere and has not improved, yet translation has repeatedly succeeded. A plausible reason is that these experiments asked narrow questions about a target already validated in patients, with a molecular readout close to the clinical mechanism. Fields without a validated target, or without repeat sampling of patients when treatment fails, may not be able to copy the model directly. What they could adopt is its discipline: to study clinical failure systematically and let it set the preclinical question.

Three cautions apply. The clinical origin dates above (Table 3) were taken from key papers, not found by a systematic search, so they illustrate the cycle and do not test it. The capability pairs were chosen because a solution existed, so they cannot show how often solutions fail. Zotizalkib (TPX-0131) shows that they do: it was the first compound in the database with potent activity against G1202R compound mutations, but its phase 1 trial was terminated after 11 patients because of an adverse change in risk and benefit (NCT04849273). Finally, this is one oncogene-driven cancer with an unusually clear target, and there is no comparison field, so the link between clinic-led questions and successful translation remains a hypothesis.

**Limitations.** <!-- AUTO:limitations_counts -->pending first build<!-- /AUTO:limitations_counts --> The capability pairs in section 3.7 are necessarily judgement calls about what counts as the first demonstration of a capability; they are tabulated explicitly so that readers can disagree with specific rows. Hazard ratios from trials with different comparators are not pooled, but they are plotted on one axis, which invites exactly the comparison the discussion warns against. Preclinical IC50 values are compared across papers and assay formats; within-paper fold-shifts are the more defensible quantity and are reported alongside.

---

## 5. Data availability

The database, the extraction logs, the analysis code and this manuscript are at
https://github.com/johncashton55-source/alk-nsclc-evidence-growth
with a curation tool at https://johncashton55-source.github.io/alk-nsclc-evidence-growth/

---

## References

References are maintained as PMIDs and DOIs in the database. Every value in the Results section is traceable to a specific row, with its source quotation, in `ALK_Evidence_Database.xlsx`.
"""


def main():
    os.makedirs(MS, exist_ok=True)
    if "--no-analysis" not in sys.argv:
        print("running analysis ...")
        env = dict(os.environ)
        env["PYTHONPATH"] = os.path.join(HERE, "scripts", "lib") + os.pathsep + env.get("PYTHONPATH", "")
        r = subprocess.run([sys.executable,
                            os.path.join(HERE, "scripts", "analyze_temporal_trends.py")],
                           env=env, capture_output=True, text=True)
        sys.stdout.write(r.stdout)
        if r.returncode:
            sys.stderr.write(r.stderr)
            raise SystemExit("analysis failed")

    with io.open(os.path.join(MS, "results_auto.json"), encoding="utf-8") as fh:
        R = json.load(fh)
    B = blocks(R)
    B["abstract_results"] = " ".join([
        B["data_summary"].replace("**", ""),
        "The log hazard ratio showed %s." % sl(R["A_loghr_vs_year"]),
        "Mean hazard ratios by generation were %s; the generations with at least two "
        "registrations %s (%s)."
        % (", ".join("%s %.3f" % (g, d["mean_HR"]) for g, d in R["B_loghr_by_generation"].items()),
           "differed" if R.get("B_kruskal_generation", {}).get("p", 1) < 0.05
           else "did not differ significantly",
           p(R.get("B_kruskal_generation", {}).get("p"))),
        "Potency against G1202R improved by %s while potency against wild-type ALK did not (%s)."
        % (sl(R.get("E_g1202r_potency_vs_year", {}), " log10 units", 4),
           p(R.get("E_wt_potency_vs_year", {}).get("p"))),
        "The median lag from preclinical demonstration to clinical readout was %.1f years."
        % R["F_lag_summary"]["median_lag_years"]])

    if not os.path.exists(MD):
        with io.open(MD, "w", encoding="utf-8") as fh:
            fh.write(TEMPLATE)
        print("created", MD)
    with io.open(MD, encoding="utf-8") as fh:
        text = fh.read()

    n = 0
    for name, body in B.items():
        pat = re.compile(r"(<!-- AUTO:%s -->)(.*?)(<!-- /AUTO:%s -->)" % (name, name), re.S)
        if pat.search(text):
            text = pat.sub(lambda m: m.group(1) + body + m.group(3), text)
            n += 1
    text = re.sub(r"(\*Living draft\..*?build\.\*)",
                  "*Living draft, rebuilt %s. Regenerated by `scripts/build_manuscript.py`; "
                  "blocks marked AUTO are rewritten from the database on every build.*" % date.today(),
                  text, count=1, flags=re.S)
    with io.open(MD, "w", encoding="utf-8") as fh:
        fh.write(text)
    print("refreshed %d AUTO blocks in %s" % (n, MD))

    render_docx(text)


def render_docx(text):
    from docx import Document
    from docx.shared import Inches, Pt, RGBColor
    from docx.enum.text import WD_ALIGN_PARAGRAPH

    doc = Document()
    st = doc.styles["Normal"]
    st.font.name = "Calibri"
    st.font.size = Pt(11)
    st.paragraph_format.space_after = Pt(8)
    for lvl, sz in ((1, 16), (2, 13), (3, 11.5)):
        h = doc.styles["Heading %d" % lvl]
        h.font.name = "Calibri"
        h.font.size = Pt(sz)
        h.font.bold = True
        h.font.color.rgb = RGBColor(0x1F, 0x38, 0x64)
        h.paragraph_format.space_before = Pt(14)
        h.paragraph_format.space_after = Pt(6)

    def rich(par, s):
        """Render **bold**, *italic* and `code` inline."""
        for tok in re.split(r"(\*\*.+?\*\*|\*.+?\*|`.+?`)", s):
            if not tok:
                continue
            if tok.startswith("**") and tok.endswith("**"):
                par.add_run(tok[2:-2]).bold = True
            elif tok.startswith("*") and tok.endswith("*") and len(tok) > 2:
                par.add_run(tok[1:-1]).italic = True
            elif tok.startswith("`") and tok.endswith("`"):
                r = par.add_run(tok[1:-1])
                r.font.name = "Consolas"
                r.font.size = Pt(9.5)
            else:
                par.add_run(tok)

    lines = text.split("\n")
    i = 0
    while i < len(lines):
        ln = lines[i].rstrip()
        if ln.startswith("<!--"):
            i += 1
            continue
        ln = re.sub(r"<!--.*?-->", "", ln)
        if not ln.strip():
            i += 1
            continue
        if ln.strip() == "---":
            i += 1
            continue
        m = re.match(r"^(#{1,4})\s+(.*)", ln)
        if m:
            doc.add_heading(m.group(2), min(len(m.group(1)), 4))
            i += 1
            continue
        mi = re.match(r"^!\[.*?\]\((.*?)\)", ln.strip())
        if mi:
            path = os.path.join(MS, mi.group(1).replace("/", os.sep))
            if os.path.exists(path):
                doc.add_picture(path, width=Inches(6.3))
                doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
            i += 1
            continue
        if ln.lstrip().startswith("- "):
            rich(doc.add_paragraph(style="List Bullet"), ln.lstrip()[2:])
            i += 1
            continue
        if re.match(r"^\d+\.\s", ln.lstrip()):
            rich(doc.add_paragraph(style="List Number"), re.sub(r"^\d+\.\s", "", ln.lstrip()))
            i += 1
            continue
        rich(doc.add_paragraph(), ln)
        i += 1

    # appendix tables
    doc.add_page_break()
    doc.add_heading("Appendix: generated tables", 1)
    for fn, title in (("table1_clinical_randomised.md", "Table 1. Randomised clinical readouts"),
                      ("table2_preclinical_potency.md", "Table 2. Preclinical potency by compound"),
                      ("table3_signal_emergence.md", "Table 3. From clinical problem to preclinical solution to clinical readout")):
        path = os.path.join(TABDIR, fn)
        if not os.path.exists(path):
            continue
        doc.add_heading(title, 2)
        with io.open(path, encoding="utf-8") as fh:
            rows = [l for l in fh.read().strip().split("\n")]
        grid = [[c.strip() for c in r.strip().strip("|").split("|")]
                for r in rows if r.startswith("|") and not set(r) <= set("|- ")]
        note = "\n".join(r for r in rows if not r.startswith("|") and r.strip())
        if not grid:
            continue
        t = doc.add_table(rows=1, cols=len(grid[0]))
        t.style = "Light Grid Accent 1"
        for j, c in enumerate(grid[0]):
            cell = t.rows[0].cells[j]
            cell.text = ""
            run = cell.paragraphs[0].add_run(c)
            run.bold = True
            run.font.size = Pt(7.5)
        for row in grid[1:]:
            cells = t.add_row().cells
            for j, c in enumerate(row[:len(grid[0])]):
                cells[j].text = ""
                cells[j].paragraphs[0].add_run(c).font.size = Pt(7.5)
        if note:
            par = doc.add_paragraph()
            r = par.add_run(note)
            r.italic = True
            r.font.size = Pt(8.5)

    out = os.path.join(MS, "ALK_Temporal_Metascience_Draft.docx")
    doc.save(out)
    print("wrote", out)


if __name__ == "__main__":
    main()
