# ALK-positive NSCLC: temporal growth and translational evolution of the evidence base

A living meta-research database and analysis pipeline covering both arms of the ALK
inhibitor literature — preclinical potency/resistance/CNS-penetration data and clinical
trial readouts — built to ask when a preclinical capability first appears, how long it
takes to show up in a clinical endpoint, and whether reported effects grow, hold, or
decay as the field matures.

Methods follow the CB2 temporal meta-analysis blueprint
(`reference_materials/CB2_temporal_trends_blueprint.md`); clinical seeding follows the
2025 *Biochemical Pharmacology* ALK review plus PubMed, ClinicalTrials.gov and Europe PMC.

**Curation app:** https://johncashton55-source.github.io/alk-nsclc-evidence-growth/

## What is in here

```
ALK_Evidence_Database.xlsx     the master workbook — 7 sheets, the single source of truth
data/*.json                    canonical seed rows (clinical, preclinical)
docs/index.html                the GitHub Pages curation app (queue, PDF extractor, database, export)
docs/data/*.json               what the app loads at startup
scripts/                       seeding, workbook build, analysis, manuscript build, sync
manuscript/working_manuscript.md   hand-written prose + auto-updated AUTO blocks
manuscript/ALK_Temporal_Metascience_Draft.docx   the rendered draft
manuscript/figures/, tables/   regenerated on every run
extraction_logs/*.json         every search query, date and hit count, for PRISMA
reference_materials/           local only, gitignored — see its README
analysis/                      protocol notes
```

## Current contents

| | |
|---|---|
| Clinical readout rows | 66, from 52 unique registrations; 30 randomised; 25 with an extractable log HR; 8,084 randomised patients |
| Preclinical comparisons | 499, from 31 papers, 20 drugs, 79 targets; 463 with an IC50, 337 with a fold-shift, 15 in-vivo TGI values |
| Extraction queue | 43 items, ranked |
| Review discrepancies recorded | 23, in the `Review_Conflicts` sheet |

Verification across all 565 value rows: `Extracted_OpenAccess` 521, `Verified_Registry` 28,
`Needs_PDF_Verification` 14, `Verified_From_Review` 2. The last category is deliberately
almost empty — a number that exists only in the review is not treated as verified.

### Verification statuses

| Status | Meaning |
|---|---|
| `Verified_Registry` | Posted ClinicalTrials.gov results |
| `Extracted_OpenAccess` | Abstract or open-access full text, with the source sentence stored |
| `Verified_From_Review` | From the 2025 review only, not yet checked against the primary report |
| `Needs_PDF_Verification` | Not obtainable without the PDF — in the queue |
| `User_Entered` | Added through the curation app from a PDF supplied locally |

These never mix. The point of the column is that estimates do not silently become data.

## Setup

Python 3.12. Third-party packages are vendored into `scripts/lib` so nothing is installed
system-wide:

```bash
python -m pip install --target scripts/lib openpyxl pypdf pandas statsmodels python-docx
```

`numpy`, `scipy` and `matplotlib` are expected to be available globally. Every script is
then run with that directory on the path:

```bash
export PYTHONPATH=scripts/lib
export PYTHONIOENCODING=utf-8      # Windows: otherwise cp1252 breaks on printing
```

## The loop

1. **Curate.** Open the app, work the queue, drop in a PDF, capture the source sentence,
   add rows. Everything is held in that browser until exported.
2. **Export.** *Export & sync* → `ALK_Evidence_Database.xlsx`, saved over the copy in this
   folder.
3. **Rebuild.**
   ```bash
   PYTHONPATH=scripts/lib python scripts/build_manuscript.py
   ```
   This runs the analysis, rewrites `manuscript/figures/*.png` and `manuscript/tables/*.md`,
   injects the current counts, slopes and p-values into the `AUTO` blocks of
   `working_manuscript.md`, and renders the `.docx`. Prose written outside those blocks
   survives.
4. **Feed it back.**
   ```bash
   PYTHONPATH=scripts/lib python scripts/sync_from_workbook.py
   ```
   Refreshes `data/*.json` and `docs/data/*.json` so the live app starts from the
   accumulated database rather than the original seed. Commit `docs/data/` to publish it.

## Scripts

| Script | What it does |
|---|---|
| `seed_clinical.py` | Rebuilds `data/clinical_trials.json` from the hard-coded extraction (66 rows). Destructive — discards app-added rows. |
| `seed_preclinical.py` | Same for `data/preclinical_studies.json` (499 rows). |
| `build_workbook.py` | Builds `ALK_Evidence_Database.xlsx` from `data/*.json` + `extraction_logs/`. Also destructive with respect to app-added rows. |
| `analyze_temporal_trends.py` | Reads the workbook, runs sections A–F, writes figures, tables and `manuscript/results_auto.json`. |
| `build_manuscript.py` | Runs the analysis (`--no-analysis` to skip), updates the `AUTO` blocks, renders the `.docx`. |
| `sync_from_workbook.py` | Workbook → `data/` and `docs/data/`. The non-destructive direction. |

The two seed scripts and `build_workbook.py` regenerate from source and will overwrite
rows added through the app. Once curation has started, `sync_from_workbook.py` is the
script to use.

## Analysis sections

- **A** — clinical effect size vs year: log HR, median PFS (experimental and comparator
  separately), ORR, intracranial ORR. Adjuvant readouts (ALINA, E4512, ELEVATE) are
  excluded from all time-to-event trends; their endpoint is disease-free survival in
  resected disease, not PFS in advanced disease.
- **B** — generational step-change vs decline effect: HR by drug generation, and
  within-trial drift across successive data cuts of the same trial.
- **C** — rigor trajectories: randomised share, blinded independent central review vs
  investigator assessment, trial size over time, and meta-regression of log HR on year,
  central review and log N.
- **D** — small-study effects: log HR against its standard error.
- **E** — preclinical potency over time, wild-type vs G1202R, and paper-level rigor
  (randomisation, blinding, sample-size calculation).
- **F** — translational lag: years from first preclinical demonstration of a capability
  to the clinical readout that depends on it.

## Caveats

- Effect sizes are only comparable within an assay and paper; preclinical fold-shifts are
  always computed against the wild-type value from the same table.
- Single-arm response rates and randomised hazard ratios are not pooled together.
- Confidence interval widths vary — INSPIRE reports a 98.02% interval, which changes the
  log HR standard error. The conversion uses the stated width, not an assumed 95%.
- The search was run on 21 December 2026; `extraction_logs/` holds the queries and counts.

## Licence and data provenance

Code and the curated database are the authors'. The documents in `reference_materials/`
are not redistributed. Extracted values carry their source identifier (PMID, NCT, DOI) and,
where the source was open access, the sentence they came from.
