# Analysis protocol

Pre-specified before the first full run, 21 December 2026. Deviations are recorded at the
bottom as they happen.

## 1. Question

Three linked questions, one per arm plus the cross-talk:

1. **Clinical.** Does the reported benefit of ALK inhibitors grow over calendar time, and
   is the growth a true generational step-up or an artefact of changing comparators,
   changing trial rigor, and small-study effects?
2. **Preclinical.** Does reported potency against ALK and against the resistance mutations
   improve over time, and does reporting rigor improve with it?
3. **Translational.** How long after a preclinical capability is first demonstrated does
   the clinical endpoint that depends on it move, and is that lag shortening?

## 2. Search

Run 21 December 2026. All queries, dates and hit counts in `extraction_logs/*.json`.

- PubMed E-utilities — broad ALK/NSCLC/inhibitor terms plus per-drug targeted queries for
  both arms.
- ClinicalTrials.gov API v2 — ALK condition/intervention queries; 293 registrations
  retrieved, 55 with posted results.
- Europe PMC and the PMC BioC full-text service for open-access full text (34 retrieved).

Seeding also drew on every trial named in Table 1 and the text of the 2025 review, with
each value checked against the registry or the primary report where obtainable.

## 3. Effect-size metrics

**Clinical**

- Primary: log hazard ratio for PFS, `logHR = ln(HR)`, `SE = (ln U − ln L) / z`, with `z`
  taken from the interval width the trial actually reports (2.33 for INSPIRE's 98.02%
  interval, 1.96 for a 95% interval). Not assumed.
- Secondary: median PFS in months, experimental and comparator arms held separately;
  ORR and intracranial ORR as percentages; median OS and OS HR.
- Adjuvant trials are excluded from every time-to-event trend. Their endpoint is
  disease-free survival after resection, which is not on the same scale as PFS in advanced
  disease; including them put a 74.6-month DFS point on the PFS trend line.
- Single-arm response rates and randomised hazard ratios are never pooled.

**Preclinical**

- Potency as `log10(IC50 in nM)`, for modelling, since IC50 distributions are log-normal.
- Fold-shift = `IC50(mutant) / IC50(wild-type)`, computed only within one paper and one
  assay, against the wild-type value from the same table. Cross-paper fold-shifts are not
  computed.
- In vivo: tumour growth inhibition (%) where reported; Hedges' *g* where means, SDs and
  group sizes are available, `g = J × (m1 − m2) / s_pooled`, `J = 1 − 3/(4(N1+N2) − 1)`,
  with `SD = SEM × √N` when only SEM is given.
- CNS penetration as Kp,uu where reported; TRK selectivity as the ratio of TRK to ALK IC50.

## 4. Rigor scoring

**Clinical**: randomised vs single-arm; phase; masking; endpoint assessor (blinded
independent central review vs investigator); crossover permitted; sample size.

**Preclinical**: 0–4, one point each for reported randomisation, reported blinding,
allocation concealment or a sample-size calculation, and stated replicate/group sizes —
the CB2 scoring, kept identical so the two literatures are comparable.

Scores record what is *reported*, not what was done.

## 5. Models

- Spearman correlation of year against effect size, with a Fisher-z confidence interval,
  as the assumption-light primary test.
- Weighted least squares on year, weighting by inverse variance where a standard error
  exists, as the parametric companion.
- Meta-regression of log HR on year, central review and log N, to test whether rigor
  moderates the reported effect.
- Egger-type small-study test: log HR regressed on its standard error.
- Kruskal–Wallis across drug generations for the step-change question.
- Within-trial drift: successive data cuts of the same trial, paired, Wilcoxon signed-rank.
  This is the clean test of the decline effect — it holds the trial constant.
- Translational lag: years from first preclinical demonstration to the dependent clinical
  readout, for each pre-specified capability pair, with the pairs and their PMIDs listed in
  `analyze_temporal_trends.py` rather than chosen after seeing the result.

No multiplicity correction. The analysis is descriptive and hypothesis-generating; the
number of tests is reported so readers can discount accordingly.

## 6. Living-database handling

Every rerun uses whatever is in `ALK_Evidence_Database.xlsx` at the time, and the run
stamps the current counts and the verification breakdown into the Results. A result
computed mostly from `Needs_PDF_Verification` rows is therefore visible as such.

Sensitivity by extraction route (registry vs open access vs review) is reported rather
than resolved — if the three routes disagree, that is the finding.

## 7. Deviations

- **21 Dec 2026** — adjuvant readouts excluded from time-to-event trends after inspection
  of figure 1 showed a DFS point on the PFS axis. Pre-specified only as "advanced disease";
  made explicit here. Changed the experimental PFS slope from 1.71 to 1.27 months/year and
  the comparator slope from 1.73 to 0.70.
- **21 Dec 2026** — trial-level hazard-ratio analyses (figures 1A, 2C and 4G, the
  Kruskal–Wallis test and the meta-regression) restricted to one readout per registration:
  the latest analysis of the overall population. Subgroup readouts and superseded data cuts
  stay in Table 1. Within-trial drift (figure 2D) uses successive overall-population cuts
  only, which removes PROFILE 1014, whose earlier point was an intracranial subgroup.
  Decided after the first results had been seen, because repeat cuts were being counted as
  independent trials. Readouts fell from 22 to 16. The generation test changed from
  p = 0.030 (three generations) to p = 0.885 (first against second only), because the third
  generation is a single registration, CROWN, previously counted three times. The log HR
  slope changed from -0.030 to -0.029 per year. The median PFS and response-rate trends are
  not deduplicated.
- **21 Dec 2026** — each row is dated by the year its recorded efficacy result was first
  published, not by a later report that repeats it. Where PFS and response rate come from
  different reports, the PFS year applies. The year is held in `Year Efficacy`;
  `Year Readout` is kept unchanged. Decided after the results had been seen. Seven rows
  changed, each checked against PubMed abstracts: PROFILE 1014 (2018 to 2014), J-ALEX (2022
  to 2020), AF-001JP (2017 to 2013), NP28673 + NP28761 pooled (2020 to 2017), ALTA-2 (2023
  to 2022), J-ALTA TKI-naive (2023 to 2022) and the ensartinib China phase 2 (2024 to 2020).
  The log HR slope changed from -0.029 to -0.025 per year (p = 0.277 to 0.313), the
  experimental PFS slope from 1.27 to 1.23 months/year and the comparator slope from 0.70
  to 0.64.
  Seven rows could not be settled from abstracts and keep `Year Readout`: PROFILE 1001
  (registry), lorlatinib phase 2 EXP1 and EXP2-3A, brigatinib phase 1/2, J-ALTA
  (TKI-pretreated) and both ALTA arms. Moving all seven to their most plausible alternative
  year gives an experimental PFS slope of 1.40 months/year (p < 0.001) and leaves the
  response-rate trends non-significant.
- **21 Dec 2026** — data correction, not a change of method. The lorlatinib EXP2-3A row held
  registry values for EXP2 alone (n = 27) against the pooled N of 59. It now holds the pooled
  figures: ORR 69.5% and intracranial ORR 87.0% (PMID 30413378) and median PFS 11.1 months
  (PMC7540988), dated 2018. The PFS value and its year await confirmation in the full 2018
  paper. The experimental PFS slope changed from 1.23 to 1.24 months/year. Six rows of the
  seven listed above remain unsettled; moving them to their alternative years gives 1.43
  months/year (p < 0.001), with the response-rate trends still non-significant.
- **21 Dec 2026** — data corrections, not a change of method. ASCEND-1: N changed from 304
  (everyone enrolled) to 246 (the lung cancer patients the results describe). Lorlatinib China
  phase 2: the row paired all 109 patients with cohort 1 results, so it is now two rows,
  cohort 1 (N 67) and cohort 2 (N 42, ORR 47.6%, median PFS 5.6 months); cohort 2 had been
  missing from every trend. Clinical rows rose from 66 to 67. The experimental PFS slope
  changed from 1.24 to 1.15 months/year (p = 0.001); response-rate trends remain
  non-significant and the hazard-ratio results are unchanged. With the six unsettled rows
  above moved to their alternative years, the PFS slope is 1.31 months/year (p < 0.001). The
  year of the ASCEND-1 values is also unconfirmed.
- **21 Dec 2026** — coding correction. The labels ICR and IRF also mean independent central
  review but were counted as investigator assessment (J-ALEX and both lorlatinib China rows).
  Mixed labels were traced to the recorded value: ASCEND-7 and dirozalkib are investigator,
  and the PROFILE 1014 brain-metastasis subgroup is central review, inferred from the trial's
  primary endpoint. ELEVATE and ALKOVE-1 could not be traced and count as investigator.
  Central review in 2015-2018, 2019-2022 and 2023-2027 changed from 56%, 50% and 41% to 61%,
  55% and 50%. In the meta-regression, central review changed from p = 0.930 to p = 0.950.
- **21 Dec 2026** — data corrections, not a change of method. All 28 registry-sourced rows were
  compared with the posted results; 25 could be matched. Four carried the enrolment of the
  whole trial instead of the group the results describe: PROFILE 1001 registry row (596 to
  119), PROFILE 1005 (1069 to 908), NP28761 (134 to 87) and lorlatinib phase 1 (54 to 41). The
  ALUR arm sizes changed from 72 and 35 to 79 and 40. The trial-size trend changed from -11.9
  patients per year (p = 0.029) to -7.1 (p = 0.154), so the manuscript no longer says that
  trials are getting smaller. No other trend uses these counts.
- **21 Dec 2026** — correction to the year sensitivity analyses above. They moved the PROFILE
  1001 registry row to 2021 on the mistaken basis that it covered 596 patients. It covers 119,
  and its year is unknown. Moving the other five unsettled rows gives an experimental PFS slope
  of 1.27 months/year (p < 0.001), against 1.15 in the main analysis. That row probably overlaps
  with the other PROFILE 1001 row; dropping either one gives 1.20 or 1.21 months/year
  (p < 0.01), and the response-rate trends stay non-significant.
- **21 Dec 2026** — data corrections, not a change of method. Five paper-sourced rows were checked
  against the papers (full text for three, abstract only for ficonalkib and TQ-B3139). All five
  carried total enrolment instead of the group the results describe: brigatinib phase 1/2 (137
  to 79), ensartinib phase 1/2 (131 to 60), ficonalkib (127 to 80), conteltinib (64 to 39) and
  TQ-B3139 phase 1 (63 to 43). The brigatinib response rate changed from 72 to 67, so that it
  comes from the same 79 patients and 2022 report as PFS and OS. Conteltinib and TQ-B3139 are
  now labelled ALKi-naive. Four trial registration numbers belonged to other studies and were
  corrected (ficonalkib, both deulorlatinib rows, TQ-B3139). The trial-size trend changed from
  -7.1 patients per year (p = 0.154) to -7.2 (p = 0.152) and the response-rate trend from
  p = 0.890 to p = 0.871; nothing else changed. Other paper-sourced rows remain unchecked
  (queue item 57).
- **21 Dec 2026** — addition, not planned in advance. The capability pairs moved from the analysis
  script to a new database tab, Capability_Pairs, with their dates unchanged. For pairs where the
  problem was reported in patients before the preclinical solution was published, the year of that
  report was added, and Table 3 now shows it. Five of the seven pairs with a clinical readout are
  classed as clinic-led: median 3.0 years from report to preclinical solution (range 1-5) and 6.0
  years from report to clinical readout (range 3-7). The classification is a judgement made after
  the lag results were known. The dates come from key papers, not a systematic search (queue
  item 58). The translational lag and all other results are unchanged.
- **21 Dec 2026** — data correction. The first preclinical demonstration of G1202R coverage was
  re-dated from 2015 (Zou, PMID 26144315) to 2014 (Johnson, PMID 24819116), which reported
  lorlatinib at 77 nM in cells. The value was read from ChEMBL, because the abstract does not
  name G1202R. For this pair, the time from clinical report to solution changed from 3 to 2 years
  and the translational lag from 3 to 4. Both medians stay at 3.0 years; the mean lag changed
  from 2.71 to 2.86 and the lag trend from p = 0.612 to p = 0.600.
- **21 Dec 2026** — data correction. The clinic-first dates were checked against the papers. The first
  report of lorlatinib's central nervous system effects was re-dated from 2019 (Bauer, PMID
  30890623) to 2017 (Shaw, PMID 29074098), which reported cognitive effects in 13 of 54 patients
  and a dose-limiting neurocognitive toxicity. For this pair, the time from clinical report to
  solution changed from 5 to 7 years and to clinical readout from 6 to 8. The medians stay at 3.0
  and 6.0 years; the ranges changed from 1-5 to 1-7 and from 3-7 to 3-8. The G1202R (2012) and
  compound-mutation (2018) dates were confirmed in full text. The L1196M (2010) and crizotinib
  spinal fluid (2011) papers are paywalled, and their dates rest on later papers (queue item 58).
  The translational lag and all other results are unchanged.
- **21 Dec 2026** — data corrections, not a change of method. The remaining 32 paper-sourced rows
  with a published paper were checked for patient counts (full text where free, otherwise the
  abstract). Ten did not match the group the results describe: PROFILE 1014 brain metastases (343
  to 79), pooled crizotinib brain metastases (888 to 109), E4512 (166 to 153), ASCEND-8 450 mg
  (306 to 73), pooled alectinib CNS (136 to 50), ensartinib China (160 to 147), deulorlatinib
  phase 1 (198 to 144) and phase 2 (163 to 158), iruplinalkib phase 1 (153 to 137) and entrectinib
  phase 1 (84 to 7). For pooled alectinib and ensartinib China, using the patients assessable for
  the recorded response is a judgement. The eXalt3 crizotinib arm changed from 146 to 147. The ALEX
  brain-metastasis intracranial response changed from 85.7 vs 71.4 (prior radiotherapy only) to
  81.0 vs 50.0 (all measurable disease). ALKOVE-1 has no published paper to check. The trial-size
  trend changed from -7.2 patients per year (p = 0.152) to -1.1 (p = 0.792), the intracranial
  response trend from p = 0.826 to p = 0.794, and the randomised-row total from 8,084 to 7,574.
  No other trend and no meta-regression result changed.
- **21 Dec 2026** — data added. Iruplinalkib phase 1 (row 62) now has response rates from the full
  text: 78.0% (46 of 59) in ALK TKI-naive patients and 43.3% (29 of 67) after crizotinib, adding
  the two phases together, and intracranial response 50.0% in each group (2 of 4 and 5 of 10). As
  for deulorlatinib phase 1, results are kept by cohort because the trial mixes treatment lines, so
  they do not enter the response-rate trends. Provenance changed from Needs_PDF_Verification to
  Extracted_OpenAccess. No trend changed.
- **21 Dec 2026** — data correction. Iruplinalkib phase 1 (row 62) was checked against its
  supplementary tables. The post-crizotinib response rate changed from 43.3% (29 of 67) to 43.9%
  (29 of 66), because the abstract's figure included one patient not in the ALK-rearranged group.
  PFS by cohort was added for the expansion phase: not reached in TKI-naive patients and 6.9
  months after crizotinib. The paper is inconsistent about which group the 6.9 months describes;
  its results by prior treatment and its Discussion both support the post-crizotinib group. The
  supplement gives no PFS by prior treatment. Cohort values do not enter the trends, so no result
  changed.
- **21 Dec 2026** — data added. Deulorlatinib phase 1 (row 58) was checked against the paper's
  abstract. The recorded values and trial number match. The post-crizotinib cohort (n = 14) was
  missing and has been added: response 71.4%, intracranial response 50%. The assessor, PFS and
  intracranial denominators need the full paper (queue item 37). Cohort values do not enter the
  trends, so no result changed.
- **21 Dec 2026** — housekeeping. Both deulorlatinib trial numbers (NCT05441956 and NCT05955391) are
  confirmed by the papers' abstracts. The provisional notes were cleared, and the old numbers in
  the Review_Conflicts tab were corrected. No values or results changed.
