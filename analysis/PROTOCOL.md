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
