# Reference materials (local only — not in the repository)

The files themselves are deliberately excluded by `.gitignore`. GitHub Pages on a free
account requires a public repository, and two of these three are not ours to publish:

| File | What it is | Why it is not committed |
|---|---|---|
| `ALK_review_BiochemPharmacol_2025.pdf` | Ashton, *ALK inhibitors in ALK-positive NSCLC*, Biochem Pharmacol 2025 (`1-s2.0-S0006295225004794-main.pdf`) | Elsevier copyright; the published version may not be redistributed |
| `CB2_temporal_trends_blueprint.md` | *Temporal trends in effect size and risk of bias in preclinical CB2 agonist pain* — the methodological template for this project | Unpublished manuscript |
| `CB2_Supplementary_Tables_S1_S1b_S2.xlsx` | CB2 supplementary tables; the schema this project's workbook is modelled on | Unpublished data |

Nothing extracted from the review is treated as primary. Values taken from it are held in
their own columns and carry `Verification_Status = Verified_From_Review` until checked
against the primary report or the registry; every disagreement found is recorded in the
workbook's `Review_Conflicts` sheet rather than resolved silently.

If these files are missing (a fresh clone, or another machine), the pipeline still runs —
`data/*.json` and `ALK_Evidence_Database.xlsx` are already seeded, and nothing in
`scripts/` reads this folder.
