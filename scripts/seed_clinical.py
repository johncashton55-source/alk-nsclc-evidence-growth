# -*- coding: utf-8 -*-
"""Seed rows for the Clinical_Trials tab.

Each row records one reported analysis (trial x data-cut x population).

Verification_Status:
  Verified_Registry      value read from the trial's posted ClinicalTrials.gov results
  Extracted_OpenAccess   value read from the publication abstract / open-access full text
  Verified_From_Review   value taken from the 2025 Biochem Pharmacol review, not yet
                         checked against a primary source
  Needs_PDF_Verification value not available in any source we can read; user PDF required
"""
import io
import json
import os

K = ("row trial nct drug comparator generation line setting phase randomised masking assessor "
     "n_total n_exp n_ctrl orr_exp orr_ctrl pfs_exp pfs_ctrl hr_pfs hr_lo hr_hi "
     "ic_orr_exp ic_orr_ctrl ic_pfs_exp ic_pfs_ctrl os_exp os_ctrl hr_os hr_os_lo hr_os_hi "
     "year_readout year_first_report pmid doi source verification quote review_value conflict").split()
R = []


def add(**kw):
    kw.setdefault('row', len(R) + 1)
    for k in K:
        kw.setdefault(k, "")
    R.append({k: kw[k] for k in K})


# ---------------------------------------------------------------- crizotinib
add(trial="PROFILE 1001", nct="NCT00585195", drug="Crizotinib", comparator="None (single-arm)",
    generation="1G", line="Mixed (mostly >=2L)", setting="Advanced", phase="1", randomised="No",
    masking="Open-label", assessor="Investigator", n_total=149, n_exp=149,
    orr_exp=60.8, pfs_exp=9.7, os_exp="NR", year_readout=2012, year_first_report=2010,
    pmid="22954507", doi="10.1016/S1470-2045(12)70344-3",
    source="Camidge 2012 Lancet Oncol (abstract)", verification="Extracted_OpenAccess",
    quote="87 of 143 patients had an objective response (60.8%, 95% CI 52.3-68.9) ... Median PFS was 9.7 months (95% CI 7.7-12.8)")
add(trial="PROFILE 1001 (registry, ALK+ RP2D)", nct="NCT00585195", drug="Crizotinib",
    comparator="None (single-arm)", generation="1G", line="Mixed", setting="Advanced", phase="1",
    randomised="No", masking="Open-label", assessor="Investigator", n_total=596,
    orr_exp=61.2, pfs_exp=10.0, os_exp="NR", year_readout=2012, year_first_report=2010,
    pmid="22954507", source="ClinicalTrials.gov posted results", verification="Verified_Registry",
    quote="RP2D Cohort: ALK-Positive ORR 61.2 (51.7-70.1); PFS 10.0 months (8.2-14.7); OS NA")
add(trial="PROFILE 1005", nct="NCT00932451", drug="Crizotinib", comparator="None (single-arm)",
    generation="1G", line=">=2L", setting="Advanced", phase="2", randomised="No", masking="Open-label",
    assessor="Investigator", n_total=1069, orr_exp=54.1, pfs_exp=8.4, os_exp=21.8,
    year_readout=2017, year_first_report=2017, pmid="29209525", doi="10.1136/esmoopen-2017-000219",
    source="ClinicalTrials.gov posted results (ALK+ by IUO assay)", verification="Verified_Registry",
    quote="ALK Positive by IUO: ORR 54.1 (50.8-57.4); PFS 8.4 months (7.1-9.7); OS 21.8 months (19.4-24.0)")
add(trial="PROFILE 1007", nct="NCT00932893", drug="Crizotinib", comparator="Chemotherapy (pem or doc)",
    generation="1G", line="2L", setting="Advanced", phase="3", randomised="Yes", masking="Open-label",
    assessor="IRR", n_total=347, orr_exp=65.3, orr_ctrl=19.5, pfs_exp=7.7, pfs_ctrl=3.0,
    hr_pfs=0.487, hr_lo=0.371, hr_hi=0.638, os_exp=21.7, os_ctrl=21.9,
    hr_os=0.854, hr_os_lo=0.661, hr_os_hi=1.104,
    year_readout=2013, year_first_report=2013, pmid="23724913", doi="10.1056/NEJMoa1214886",
    source="ClinicalTrials.gov posted results (final) + Shaw 2013 NEJM", verification="Verified_Registry",
    quote="PFS 7.7 vs 3.0 months, HR 0.487 (0.371-0.638); ORR 65.3 vs 19.5%; OS 21.7 vs 21.9, HR 0.854 (0.661-1.104)")
add(trial="PROFILE 1014", nct="NCT01154140", drug="Crizotinib", comparator="Pemetrexed-platinum",
    generation="1G", line="1L", setting="Advanced", phase="3", randomised="Yes", masking="Open-label",
    assessor="IRR", n_total=343, n_exp=172, n_ctrl=171, orr_exp=74.4, orr_ctrl=45.0,
    pfs_exp=10.9, pfs_ctrl=7.0, hr_pfs=0.454, hr_lo=0.346, hr_hi=0.596,
    os_exp="NR", os_ctrl=47.5, hr_os=0.760, hr_os_lo=0.548, hr_os_hi=1.053,
    year_readout=2018, year_first_report=2014, pmid="25470694", doi="10.1056/NEJMoa1408440",
    source="ClinicalTrials.gov posted results + Solomon 2014 NEJM + Solomon 2018 JCO (final OS)",
    verification="Verified_Registry",
    quote="PFS 10.9 vs 7.0 months, HR 0.454 (0.346-0.596); ORR 74.4 vs 45.0%; OS NR vs 47.5, HR 0.760 (0.548-1.053)",
    review_value="ORR 74 vs 45% (Table 1); OS ~50 vs ~47 months",
    conflict="Review Table 1 gives chemotherapy ORR 45% (correct); the review TEXT states 65%, which is in fact the PROFILE 1007 crizotinib ORR. Review OS ~50 vs ~47 months does not match the published final OS (NR vs 47.5).")
add(trial="PROFILE 1014 (intracranial)", nct="NCT01154140", drug="Crizotinib", comparator="Pemetrexed-platinum",
    generation="1G", line="1L", setting="Advanced, brain mets", phase="3", randomised="Yes",
    masking="Open-label", assessor="Investigator/IRR", n_total=343, pfs_exp=9.0, pfs_ctrl=4.0, hr_pfs=0.40,
    year_readout=2016, year_first_report=2016, pmid="27022118", doi="10.1200/JCO.2015.63.5888",
    source="Solomon 2016 JCO (abstract)", verification="Extracted_OpenAccess",
    quote="tBM present: HR, 0.40; P < .001; median, 9.0 v 4.0 months ... IC-DCR 85% v 45% at 12 weeks; IC-TTP HR 0.45")
add(trial="PROFILE 1029 (East Asian)", nct="NCT01639001", drug="Crizotinib", comparator="Pemetrexed-platinum",
    generation="1G", line="1L", setting="Advanced", phase="3", randomised="Yes", masking="Open-label",
    assessor="IRR", n_total=207, orr_exp=87.5, orr_ctrl=45.6, pfs_exp=11.1, pfs_ctrl=6.8,
    hr_pfs=0.402, hr_lo=0.286, hr_hi=0.565, os_exp=33.7, os_ctrl=32.9,
    hr_os=1.056, hr_os_lo=0.734, hr_os_hi=1.521,
    year_readout=2018, year_first_report=2018, pmid="29966800", doi="10.1016/j.jtho.2018.06.012",
    source="ClinicalTrials.gov posted results + Wu 2018 JTO", verification="Verified_Registry",
    quote="PFS 11.1 vs 6.8, HR 0.402 (0.286-0.565); ORR 87.5 vs 45.6%; OS 33.7 vs 32.9, HR 1.056")
add(trial="Crizotinib brain-metastasis pooled (1005/1007)", nct="NCT00932451;NCT00932893", drug="Crizotinib",
    comparator="None", generation="1G", line=">=2L", setting="Advanced, asymptomatic brain mets",
    phase="2/3", randomised="No (pooled retrospective)", masking="Open-label", assessor="Investigator",
    n_total=888, ic_pfs_exp=7.0, year_readout=2015, year_first_report=2015, pmid="25624436",
    doi="10.1200/JCO.2014.59.0539", source="Costa 2015 JCO (abstract)", verification="Extracted_OpenAccess",
    quote="previously untreated asymptomatic brain metastases: intracranial DCR 56%, median intracranial TTP 7 months (6.7-16.4); previously treated: intracranial DCR 62%, TTP 13.2 months")
add(trial="E4512 (adjuvant crizotinib)", nct="NCT02201992", drug="Crizotinib", comparator="Observation",
    generation="1G", line="Adjuvant", setting="Resected stage IB-IIIA", phase="3", randomised="Yes",
    masking="Open-label", assessor="Investigator", n_total=166, n_exp=85, n_ctrl=81,
    pfs_exp=74.6, pfs_ctrl=75.1, hr_pfs=1.08, hr_lo=0.61, hr_hi=1.90,
    year_readout=2026, year_first_report=2026, pmid="42641639",
    source="Gerber 2026 Lancet Respir Med (abstract)", verification="Extracted_OpenAccess",
    quote="median DFS was 74.6 months in the crizotinib group and 75.1 in the observation group (HR 1.08 [95% CI 0.61-1.90]; p=0.80)",
    conflict="NEWER THAN THE REVIEW. Endpoint is DFS, not PFS.")

# ----------------------------------------------------------------- ceritinib
add(trial="ASCEND-1", nct="NCT01283516", drug="Ceritinib", comparator="None (single-arm)", generation="2G",
    line="Mixed", setting="Advanced", phase="1", randomised="No", masking="Open-label", assessor="BIRC",
    n_total=304, orr_exp=54.5, pfs_exp=9.53, year_readout=2016, year_first_report=2014,
    pmid="26973324", doi="10.1016/S1470-2045(16)30033-2",
    source="ClinicalTrials.gov posted results (all NSCLC, BIRC)", verification="Verified_Registry",
    quote="All NSCLC BIRC ORR 54.5 (48.0-60.8); BIRC PFS 9.53 months (7.00-11.50); ALKi-naive ORR 65.1, PFS 19.32; prior ALKi ORR 49.1, PFS 6.97")
add(trial="ASCEND-2", nct="NCT01685060", drug="Ceritinib", comparator="None (single-arm)", generation="2G",
    line=">=3L (post-crizotinib)", setting="Advanced", phase="2", randomised="No", masking="Open-label",
    assessor="Investigator", n_total=140, orr_exp=40.7, pfs_exp=5.8, ic_orr_exp=45.0, os_exp=15.6,
    year_readout=2016, year_first_report=2016, pmid="27432917", doi="10.1200/JCO.2015.65.5936",
    source="ClinicalTrials.gov posted results + Crino 2016 JCO", verification="Verified_Registry",
    quote="ORR 40.7 (32.5-49.3) per investigator; PFS 5.8 months; OIRR per investigator 45.0 (23.1-68.5); OS 15.6 months")
add(trial="ASCEND-3", nct="NCT01685138", drug="Ceritinib", comparator="None (single-arm)", generation="2G",
    line="ALKi-naive", setting="Advanced", phase="2", randomised="No", masking="Open-label",
    assessor="Investigator", n_total=124, orr_exp=67.7, pfs_exp=16.6, ic_orr_exp=61.5, os_exp=51.3,
    year_readout=2020, year_first_report=2016, source="ClinicalTrials.gov posted results",
    verification="Verified_Registry",
    quote="ORR 67.7 (58.8-75.9); PFS per investigator 16.6 months, per BIRC 19.4; OIRR per BIRC 61.5; OS 51.3 months",
    conflict="The review lists NCT01742286 among ASCEND-1 to -5; NCT01742286 is the PAEDIATRIC ceritinib study. ASCEND-3 is NCT01685138.")
add(trial="ASCEND-4", nct="NCT01828099", drug="Ceritinib", comparator="Platinum-pemetrexed", generation="2G",
    line="1L", setting="Advanced", phase="3", randomised="Yes", masking="Open-label", assessor="BIRC",
    n_total=376, n_exp=189, n_ctrl=187, orr_exp=72.5, orr_ctrl=26.7, pfs_exp=16.6, pfs_ctrl=8.1,
    hr_pfs=0.55, hr_lo=0.42, hr_hi=0.73, ic_orr_exp=72.7, ic_orr_ctrl=27.3, os_exp=62.9, os_ctrl=40.7,
    year_readout=2017, year_first_report=2017, pmid="28126333", doi="10.1016/S0140-6736(17)30123-X",
    source="ClinicalTrials.gov posted results + Soria 2017 Lancet", verification="Verified_Registry",
    quote="PFS 16.6 vs 8.1 months, HR 0.55 (0.42-0.73); BIRC ORR 72.5 vs 26.7%; OIRR 72.7 vs 27.3; OS 62.9 vs 40.7 months",
    review_value="ORR ~72 vs 27%, HR ~0.55, PFS 16.6 vs 8.1, N 376")
add(trial="ASCEND-5", nct="NCT01828112", drug="Ceritinib", comparator="Chemotherapy (pem or doc)",
    generation="2G", line=">=3L (post-crizotinib)", setting="Advanced", phase="3", randomised="Yes",
    masking="Open-label", assessor="BIRC", n_total=231, n_exp=115, n_ctrl=116, orr_exp=40.9, orr_ctrl=6.9,
    pfs_exp=5.4, pfs_ctrl=1.6, hr_pfs=0.49, hr_lo=0.36, hr_hi=0.67, ic_orr_exp=10.6, ic_orr_ctrl=3.0,
    os_exp=17.7, os_ctrl=20.1, year_readout=2017, year_first_report=2017, pmid="28602779",
    doi="10.1016/S1470-2045(17)30339-X",
    source="ClinicalTrials.gov posted results + Shaw 2017 Lancet Oncol", verification="Verified_Registry",
    quote="PFS 5.4 vs 1.6 months, HR 0.49 (0.36-0.67); BIRC ORR 40.9 vs 6.9%; OIRR BIRC 10.6 vs 3.0; OS 17.7 vs 20.1",
    review_value="ORR 39 vs 7%, HR 0.49, PFS 5.4 vs 1.6, N 231",
    conflict="Review ORR 39 vs 7% is close to, but not identical with, the registry BIRC values 40.9 vs 6.9%.")
add(trial="ASCEND-7 (CNS / leptomeningeal)", nct="NCT02336451", drug="Ceritinib", comparator="None (5 arms)",
    generation="2G", line="Mixed", setting="Advanced, brain mets / LM", phase="2", randomised="No",
    masking="Open-label", assessor="Investigator/BIRC", n_total=156,
    orr_exp="35.7 / 30.0 / 50.0 / 59.1 / 16.7 by arm",
    ic_orr_exp="39.3 / 27.6 / 28.6 / 51.5 / 12.5 by arm",
    year_readout=2021, year_first_report=2021, source="ClinicalTrials.gov posted results",
    verification="Verified_Registry",
    quote="Arm1 ORR 35.7, Arm2 30.0, Arm3 50.0, Arm4 59.1, Arm5 (leptomeningeal) 16.7; OIRR Arm1 39.3 ... Arm5 12.5")
add(trial="ASCEND-8 (450 mg fed)", nct="NCT02299505", drug="Ceritinib 450 mg with food",
    comparator="750 mg fasted", generation="2G", line="1L", setting="Advanced", phase="1", randomised="Yes",
    masking="Open-label", assessor="BIRC", n_total=306, n_exp=108, orr_exp=78.1,
    year_readout=2019, year_first_report=2017, pmid="30851442", doi="10.1016/j.jtho.2019.03.020",
    source="Cho 2019 JTO (abstract)", verification="Extracted_OpenAccess",
    quote="BIRC-assessed ORR was 78.1% (66.9-86.9) [450 mg fed], 72.5% (58.3-84.1) [600 mg fed], 75.7% (64.3-84.9) [750 mg fasted]",
    review_value="3-yr OS 70.9% (750 mg) / 93.1% (450 mg)",
    conflict="The 93.1% vs 70.9% 36-month OS rates are from the ASIAN SUBSET of ASCEND-8 (Cho 2023 Cancer Res Treat, PMID 35344649), not the whole trial.")

# ----------------------------------------------------------------- alectinib
add(trial="AF-001JP", nct="JapicCTI-101264", drug="Alectinib", comparator="None (single-arm)",
    generation="2G", line="ALKi-naive", setting="Advanced", phase="1/2", randomised="No",
    masking="Open-label", assessor="Investigator", n_total=46, orr_exp=93.5,
    pfs_exp="NR (3-yr PFS 62%)", year_readout=2017, year_first_report=2013, pmid="23639470",
    doi="10.1016/S1470-2045(13)70142-6", source="Seto 2013 Lancet Oncol + Tamura 2017 JCO",
    verification="Extracted_OpenAccess",
    quote="43 of 46 achieved an objective response (93.5%, 95% CI 82.1-98.6); 3-year PFS rate 62% (45-75); 3-year OS rate 78%")
add(trial="NP28673", nct="NCT01801111", drug="Alectinib", comparator="None (single-arm)", generation="2G",
    line=">=2L (post-crizotinib)", setting="Advanced", phase="1/2", randomised="No", masking="Open-label",
    assessor="IRC", n_total=138, orr_exp=50.8, pfs_exp=8.9, ic_orr_exp=58.8, os_exp=29.2,
    year_readout=2016, year_first_report=2016, pmid="26598747", doi="10.1200/JCO.2015.63.9443",
    source="ClinicalTrials.gov posted results + Ou 2016 JCO", verification="Verified_Registry",
    quote="IRC ORR 50.8 (41.62-59.98); PFS 8.9 months (5.6-12.8); CNS ORR by IRC 58.8 (40.70-75.35); OS 29.2 months",
    review_value="ORR 50.8%, PFS 8.9, IC ORR ~64%, N 138",
    conflict="The ~64% intracranial ORR is the POOLED NP28673+NP28761 figure for measurable CNS disease (Gadgeel 2016 JCO, 64.0%); the NP28673 registry value is 58.8%.")
add(trial="NP28761", nct="NCT01871805", drug="Alectinib", comparator="None (single-arm)", generation="2G",
    line=">=2L (post-crizotinib)", setting="Advanced", phase="1/2", randomised="No", masking="Open-label",
    assessor="IRC", n_total=134, orr_exp=52.2, pfs_exp=8.2, ic_orr_exp=75.0, os_exp=27.9,
    year_readout=2016, year_first_report=2016, pmid="26708155", doi="10.1016/S1470-2045(15)00488-X",
    source="ClinicalTrials.gov posted results + Shaw 2016 Lancet Oncol", verification="Verified_Registry",
    quote="Phase II IRC ORR 52.2 (39.67-64.60); PFS 8.2 months (6.3-12.6); CNS ORR 75.0 (47.62-92.73); OS 27.9 months")
add(trial="NP28673 + NP28761 pooled (CNS)", nct="NCT01801111;NCT01871805", drug="Alectinib", comparator="None",
    generation="2G", line=">=2L", setting="Advanced, measurable CNS disease", phase="2", randomised="No",
    masking="Open-label", assessor="IRC", n_total=136, ic_orr_exp=64.0,
    year_readout=2016, year_first_report=2016, pmid="27863201", doi="10.1200/JCO.2015.65.5936",
    source="Gadgeel 2016 JCO (abstract)", verification="Extracted_OpenAccess",
    quote="For patients with baseline measurable CNS disease, IRC CORR was 64.0% (95% CI, 49.2% to 77.1%) ... median CDOR 10.8 months")
add(trial="NP28673 + NP28761 pooled (OS)", nct="NCT01801111;NCT01871805", drug="Alectinib", comparator="None",
    generation="2G", line=">=2L", setting="Advanced", phase="2", randomised="No", masking="Open-label",
    assessor="IRC", n_total=225, orr_exp=51.3, pfs_exp=8.3, os_exp=29.1,
    year_readout=2020, year_first_report=2017, pmid="31706099", doi="10.1016/j.lungcan.2019.11.006",
    source="Ou 2020 Lung Cancer + Yang 2017 JTO", verification="Extracted_OpenAccess",
    quote="median OS of 29.1 months (95% CI 21.3-39.0); pooled IRC ORR 51.3% (44.0-58.6); median PFS 8.3 months")
add(trial="ALEX (primary)", nct="NCT02075840", drug="Alectinib", comparator="Crizotinib", generation="2G",
    line="1L", setting="Advanced", phase="3", randomised="Yes", masking="Open-label",
    assessor="Investigator", n_total=303, n_exp=152, n_ctrl=151, orr_exp=82.9, orr_ctrl=75.5,
    pfs_exp="NR", pfs_ctrl=11.1, hr_pfs=0.47, hr_lo=0.34, hr_hi=0.65, ic_orr_exp=81.0, ic_orr_ctrl=50.0,
    year_readout=2017, year_first_report=2017, pmid="28586279", doi="10.1056/NEJMoa1704795",
    source="ClinicalTrials.gov posted results + Peters 2017 NEJM", verification="Verified_Registry",
    quote="PFS NA (17.7-NA) vs 11.1 (9.1-13.1), HR 0.47 (0.34-0.65); ORR 82.9 vs 75.5%; CNS ORR (measurable) 81.0 vs 50.0%; CNS progression 11.8 vs 45.0%, cause-specific HR 0.16 (0.10-0.28)",
    review_value="ORR ~79 vs 74; ~84% CNS progression reduction",
    conflict="Registry/NEJM ORR is 82.9 vs 75.5% (not ~79 vs 74). The CNS benefit is a cause-specific HR of 0.16, i.e. an 84% relative reduction, which is consistent with the review.")
add(trial="ALEX (mature PFS)", nct="NCT02075840", drug="Alectinib", comparator="Crizotinib", generation="2G",
    line="1L", setting="Advanced", phase="3", randomised="Yes", masking="Open-label",
    assessor="Investigator", n_total=303, pfs_exp=34.8, pfs_ctrl=10.9, hr_pfs=0.43, hr_lo=0.32, hr_hi=0.58,
    os_exp="NR", os_ctrl=57.4, hr_os=0.67, hr_os_lo=0.46, hr_os_hi=0.98,
    year_readout=2020, year_first_report=2017, pmid="32418886", doi="10.1016/j.annonc.2020.04.478",
    source="Mok 2020 Ann Oncol (abstract)", verification="Extracted_OpenAccess",
    quote="HR 0.43, 95% CI 0.32-0.58; median PFS 34.8 versus 10.9 months crizotinib ... Median OS was not reached with alectinib versus 57.4 months (stratified HR 0.67, 95% CI 0.46-0.98)",
    review_value="OS NR vs 57.4 (HR 0.67), PFS HR 0.43, 34.8 vs 10.9")
add(trial="ALEX (final OS, 2026)", nct="NCT02075840", drug="Alectinib", comparator="Crizotinib",
    generation="2G", line="1L", setting="Advanced", phase="3", randomised="Yes", masking="Open-label",
    assessor="Investigator", n_total=303, n_exp=152, n_ctrl=151, os_exp=81.1, os_ctrl=54.2,
    hr_os=0.78, hr_os_lo=0.56, hr_os_hi=1.08,
    year_readout=2026, year_first_report=2017, pmid="41110693", doi="10.1016/j.annonc.2025.10.010",
    source="Peters 2026 Ann Oncol (abstract) + ClinicalTrials.gov", verification="Verified_Registry",
    quote="median OS was 81.1 (95% CI 62.3-NE) versus 54.2 (95% CI 34.6-75.6) months (HR 0.78; 95% CI 0.56-1.08); median DOR 42.3 vs 11.1 months (HR 0.41)",
    conflict="NEWER THAN THE REVIEW: final ALEX OS (data cut 28 Apr 2025) supersedes the 2020 interim OS the review cites.")
add(trial="ALEX (CNS subgroup)", nct="NCT02075840", drug="Alectinib", comparator="Crizotinib", generation="2G",
    line="1L", setting="Advanced, baseline CNS mets", phase="3", randomised="Yes", masking="Open-label",
    assessor="IRC", n_total=122, n_exp=64, n_ctrl=58, hr_pfs=0.40, hr_lo=0.25, hr_hi=0.64,
    ic_orr_exp=85.7, ic_orr_ctrl=71.4, year_readout=2018, year_first_report=2018, pmid="30215676",
    doi="10.1093/annonc/mdy405", source="Gadgeel 2018 Ann Oncol (abstract)",
    verification="Extracted_OpenAccess",
    quote="PFS with alectinib consistent between patients with baseline CNS metastases (HR 0.40, 95% CI 0.25-0.64) and those without (HR 0.51, 0.33-0.80); CNS ORR 85.7% vs 71.4% with prior radiotherapy, 78.6% vs 40.0% without")
add(trial="J-ALEX", nct="JapicCTI-132316", drug="Alectinib 300 mg BID", comparator="Crizotinib",
    generation="2G", line="1L/2L (ALKi-naive, Japan)", setting="Advanced", phase="3", randomised="Yes",
    masking="Open-label", assessor="IRF", n_total=207, n_exp=103, n_ctrl=104, pfs_exp=34.1, pfs_ctrl=10.2,
    hr_pfs=0.37, hr_lo=0.26, hr_hi=0.52, os_exp="NR", os_ctrl=43.7,
    hr_os=1.03, hr_os_lo=0.67, hr_os_hi=1.58,
    year_readout=2022, year_first_report=2017, pmid="35843080", doi="10.1016/j.esmoop.2022.100527",
    source="Hotta 2022 ESMO Open + Nakagawa 2020 Lung Cancer", verification="Extracted_OpenAccess",
    quote="HR 0.37, 95% CI 0.26-0.52; median PFS 34.1 versus 10.2 months. Final OS: HR 1.03, 95.0405% CI 0.67-1.58; 5-year OS 60.9% vs 64.1%; 78.8% of the crizotinib arm switched to alectinib")
add(trial="ALESIA", nct="NCT02838420", drug="Alectinib", comparator="Crizotinib", generation="2G",
    line="1L (Asian)", setting="Advanced", phase="3", randomised="Yes", masking="Open-label",
    assessor="Investigator", n_total=187, n_exp=125, n_ctrl=62, orr_exp=91.2, orr_ctrl=77.4,
    pfs_exp=41.6, pfs_ctrl=11.1, hr_pfs=0.33, hr_lo=0.23, hr_hi=0.49,
    year_readout=2024, year_first_report=2019, pmid="39282663", doi="10.1016/j.jtocrr.2024.100700",
    source="Zhou 2024 JTO Clin Res Rep (abstract); primary Zhou 2019 Lancet Respir Med HR 0.22 (0.13-0.38)",
    verification="Extracted_OpenAccess",
    quote="Median PFS 41.6 months with alectinib versus 11.1 with crizotinib (stratified HR 0.33, 0.23-0.49); 5-year OS 66.4% vs 56.1%; ORR 91.2% vs 77.4%; CNS cause-specific HR 0.16")
add(trial="ALUR", nct="NCT02604342", drug="Alectinib", comparator="Pemetrexed or docetaxel", generation="2G",
    line=">=3L (post-crizotinib)", setting="Advanced", phase="3", randomised="Yes", masking="Open-label",
    assessor="Investigator", n_total=119, n_exp=72, n_ctrl=35, orr_exp=50.6, orr_ctrl=2.5,
    pfs_exp=10.9, pfs_ctrl=1.4, hr_pfs=0.20, hr_lo=0.12, hr_hi=0.33, ic_orr_exp=66.7, ic_orr_ctrl=0.0,
    os_exp=27.8, year_readout=2022, year_first_report=2018, pmid="35042152",
    doi="10.1016/j.esmoop.2021.100333",
    source="ClinicalTrials.gov posted results + Wolf 2022 ESMO Open", verification="Verified_Registry",
    quote="median 10.9 versus 1.4 months; hazard ratio 0.20, 95% CI 0.12-0.33; ORR 50.6% vs 2.5%; CNS ORR 66.7% vs 0%")
add(trial="ALINA (adjuvant)", nct="NCT03456076", drug="Alectinib", comparator="Platinum chemotherapy",
    generation="2G", line="Adjuvant", setting="Resected stage IB-IIIA", phase="3", randomised="Yes",
    masking="Open-label", assessor="Investigator", n_total=257, n_exp=130, n_ctrl=127,
    hr_pfs=0.24, hr_lo=0.13, hr_hi=0.43, year_readout=2024, year_first_report=2024, pmid="38598794",
    doi="10.1056/NEJMoa2310532", source="Wu 2024 NEJM (abstract)", verification="Extracted_OpenAccess",
    quote="alive and disease-free at 2 years 93.8% vs 63.0% (stage II/IIIA; HR 0.24, 0.13-0.45) and 93.6% vs 63.7% in the ITT population (HR 0.24, 0.13-0.43); CNS DFS HR 0.22 (0.08-0.58)",
    conflict="Endpoint is DFS, not PFS.")

# ---------------------------------------------------------------- brigatinib
add(trial="Brigatinib phase 1/2", nct="NCT01449461", drug="Brigatinib", comparator="None (single-arm)",
    generation="2G", line="Mixed (mostly post-crizotinib)", setting="Advanced", phase="1/2",
    randomised="No", masking="Open-label", assessor="Investigator", n_total=137, n_exp=79,
    orr_exp=72.0, pfs_exp=14.5, os_exp=47.6, ic_orr_exp=53.0, ic_pfs_exp=14.6,
    year_readout=2022, year_first_report=2016, pmid="27836716", doi="10.1016/S1470-2045(16)30392-8",
    source="Gettinger 2016 Lancet Oncol + Gettinger 2022 JTOCRR + Camidge 2018 JCO (CNS)",
    verification="Extracted_OpenAccess",
    quote="51 (72% [60-82]) of 71 ALK+ patients with previous crizotinib had an objective response; median investigator-assessed PFS 14.5 months (10.8-21.2); median OS 47.6 months; intracranial ORR 53% (8 of 15); median iPFS 14.6 months")
add(trial="ALTA arm A (90 mg)", nct="NCT02094573", drug="Brigatinib 90 mg",
    comparator="Brigatinib 180 mg (arm B)", generation="2G", line=">=2L (post-crizotinib)",
    setting="Advanced", phase="2", randomised="Yes", masking="Open-label", assessor="IRC",
    n_total=222, n_exp=112, orr_exp=51.8, pfs_exp=9.2, ic_orr_exp=47.4, ic_pfs_exp=12.8, os_exp=25.9,
    year_readout=2022, year_first_report=2017, pmid="28475456", doi="10.1200/JCO.2016.71.5904",
    source="ClinicalTrials.gov posted results", verification="Verified_Registry",
    quote="Arm A: IRC ORR 51.8 (42.1-61.3); PFS 9.2 months (7.4-11.1); CNS ORR measurable 47.4; iPFS 12.8; OS 25.9 months")
add(trial="ALTA arm B (180 mg with lead-in)", nct="NCT02094573", drug="Brigatinib 180 mg", comparator="Arm A",
    generation="2G", line=">=2L (post-crizotinib)", setting="Advanced", phase="2", randomised="Yes",
    masking="Open-label", assessor="IRC", n_total=222, n_exp=110, orr_exp=56.4, pfs_exp=15.6,
    ic_orr_exp=73.3, ic_pfs_exp=12.8, os_exp=40.6, year_readout=2022, year_first_report=2017,
    pmid="36065449", doi="10.1016/j.jtocrr.2022.100360",
    source="ClinicalTrials.gov posted results + Gettinger 2022 JTOCRR", verification="Verified_Registry",
    quote="Arm B: IRC ORR 56.4 (46.6-65.8); PFS 15.6 months (11.1-18.5); CNS ORR measurable 73.3 (44.9-92.2); OS 40.6 months (32.5-NA)",
    review_value="ORR 55%, PFS 16.7, IC ORR ~67%, OS ~27.6, N ~222",
    conflict="The review mixes the two ALTA arms. Registry arm B: ORR 56.4%, PFS 15.6 (IRC 16.7 in Huber 2020), iORR 73.3%, OS 40.6 months. OS ~27.6 months matches neither arm (A 25.9, B 40.6).")
add(trial="ALTA-1L", nct="NCT02737501", drug="Brigatinib", comparator="Crizotinib", generation="2G",
    line="1L", setting="Advanced", phase="3", randomised="Yes", masking="Open-label", assessor="BIRC",
    n_total=275, n_exp=137, n_ctrl=138, orr_exp=74.5, orr_ctrl=62.3, pfs_exp=24.0, pfs_ctrl=11.1,
    hr_pfs=0.481, hr_lo=0.35, hr_hi=0.66, ic_orr_exp=66.0, ic_orr_ctrl=14.3,
    ic_pfs_exp=24.0, ic_pfs_ctrl=5.5, year_readout=2021, year_first_report=2018, pmid="34537440",
    doi="10.1016/j.jtho.2021.07.035",
    source="ClinicalTrials.gov posted results + Camidge 2021 JTO (final)", verification="Verified_Registry",
    quote="PFS 24.016 vs 11.072 months, HR 0.481 (0.35-0.66); ORR 74.5 vs 62.3%; iORR 66.0 vs 14.3%; iPFS 23.951 vs 5.520 months, HR 0.293 (0.17-0.51)",
    review_value="ORR 74 vs 62, HR 0.48, PFS 24.0 vs 11.1, IC PFS 24.0 vs 5.5 (HR 0.29), 4-yr OS 66 vs 60%",
    conflict="Registry intracranial ORR is 66.0 vs 14.3%; the often-quoted 78 vs 29% is the FIRST interim analysis (Camidge 2018 NEJM) in patients with measurable lesions.")
add(trial="ALTA-2", nct="NCT03535740", drug="Brigatinib", comparator="None (single-arm)", generation="2G",
    line=">=3L (post 2G TKI)", setting="Advanced", phase="2", randomised="No", masking="Open-label",
    assessor="IRC", n_total=103, orr_exp=26.2, pfs_exp=3.8, ic_orr_exp=14.5, ic_pfs_exp=5.2, os_exp=21.3,
    year_readout=2023, year_first_report=2021, pmid="33569983",
    source="ClinicalTrials.gov posted results", verification="Verified_Registry",
    quote="IRC ORR 26.2 (18.0-35.8); IRC PFS 3.811 months; iORR 14.5 (6.5-26.7); iPFS 5.224 months; OS 21.290 months")
add(trial="ALTA-3", nct="NCT03596866", drug="Brigatinib", comparator="Alectinib", generation="2G",
    line=">=2L (post-crizotinib)", setting="Advanced", phase="3", randomised="Yes", masking="Open-label",
    assessor="BIRC", n_total=248, n_exp=125, n_ctrl=123, orr_exp=52.0, orr_ctrl=61.0,
    pfs_exp=19.3, pfs_ctrl=19.2, hr_pfs=0.968, hr_lo=0.658, hr_hi=1.424,
    ic_orr_exp=73.3, ic_orr_ctrl=67.7, hr_os=1.592, hr_os_lo=0.956, hr_os_hi=2.652,
    year_readout=2023, year_first_report=2023, pmid="37574132", doi="10.1016/j.jtho.2023.08.010",
    source="ClinicalTrials.gov posted results + Yang 2023 JTO", verification="Verified_Registry",
    quote="PFS 19.253 vs 19.187 months, HR 0.968 (0.658-1.424); BIRC ORR 52.0 vs 61.0%; iORR 73.3 vs 67.7%; OS HR 1.592 (0.956-2.652). The study met its futility criterion.")
add(trial="J-ALTA (TKI-pretreated)", nct="NCT03410108", drug="Brigatinib", comparator="None (single-arm)",
    generation="2G", line=">=2L (post-alectinib)", setting="Advanced, Japan", phase="2", randomised="No",
    masking="Open-label", assessor="IRC", n_total=47, orr_exp=34.0, pfs_exp=7.3,
    year_readout=2023, year_first_report=2021, pmid="37434391", doi="10.1111/cas.15890",
    source="Yoshida 2023 Cancer Sci + Nishio 2021 JTO", verification="Extracted_OpenAccess",
    quote="IRC-assessed ORR was 34% (95% CI, 21%-49%); median duration of response 14.8 months; median IRC-assessed PFS 7.3 months (3.7-12.9)")
add(trial="J-ALTA (TKI-naive cohort)", nct="NCT03410108", drug="Brigatinib", comparator="None (single-arm)",
    generation="2G", line="1L", setting="Advanced, Japan", phase="2", randomised="No", masking="Open-label",
    assessor="IRC", n_total=32, orr_exp=97.0, pfs_exp="NR (2-yr PFS 73%)",
    year_readout=2023, year_first_report=2022, pmid="36036294", doi="10.1007/s10147-022-02240-7",
    source="Yoshida 2023 Cancer Sci + Sugawara 2022 Int J Clin Oncol", verification="Extracted_OpenAccess",
    quote="2-year IRC-assessed PFS was 73% (90% CI, 55%-85%); IRC-assessed ORR was 97% (95% CI, 84%-100%)")

# ---------------------------------------------------------------- ensartinib
add(trial="Ensartinib phase 1/2", nct="NCT01625234", drug="Ensartinib", comparator="None (single-arm)",
    generation="2G", line="Mixed", setting="Advanced", phase="1/2", randomised="No", masking="Open-label",
    assessor="Investigator", n_total=131, orr_exp=60.0, pfs_exp=9.2, ic_orr_exp=64.0,
    year_readout=2018, year_first_report=2018, pmid="29563138", doi="10.1158/1078-0432.CCR-17-2398",
    source="Horn 2018 Clin Cancer Res (abstract)", verification="Extracted_OpenAccess",
    quote="Among the ALK-positive efficacy evaluable patients treated at >=200 mg, the response rate was 60%, and median PFS was 9.2 months. RR in ALK TKI-naive patients was 80%, median PFS 26.2 months ... intracranial RR of 64%")
add(trial="Ensartinib China phase 2", nct="NCT03215693", drug="Ensartinib", comparator="None (single-arm)",
    generation="2G", line=">=2L (crizotinib-refractory)", setting="Advanced", phase="2", randomised="No",
    masking="Open-label", assessor="IRC", n_total=160, orr_exp=52.0, ic_orr_exp=70.0, os_exp=42.8,
    year_readout=2024, year_first_report=2020, pmid="38421881", doi="10.1002/cac2.12524",
    source="Yang 2020 Lancet Respir Med + Zheng 2024 Cancer Commun", verification="Extracted_OpenAccess",
    quote="76 (52% [95% CI 43-60]) of 147 had an objective response; 28 (70% [53-83]) of 40 with measurable brain metastases had an intracranial objective response; median OS 42.8 months (29.3-53.2)")
add(trial="eXalt3", nct="NCT02767804", drug="Ensartinib", comparator="Crizotinib", generation="2G",
    line="1L", setting="Advanced", phase="3", randomised="Yes", masking="Open-label", assessor="BIRC",
    n_total=290, n_exp=143, n_ctrl=146, orr_exp=74.0, orr_ctrl=67.0, pfs_exp=25.8, pfs_ctrl=12.7,
    hr_pfs=0.51, hr_lo=0.35, hr_hi=0.72, ic_orr_exp=63.6, ic_orr_ctrl=21.1,
    year_readout=2021, year_first_report=2021, pmid="34473194", doi="10.1001/jamaoncol.2021.3523",
    source="Horn 2021 JAMA Oncol (abstract)", verification="Extracted_OpenAccess",
    quote="median PFS was significantly longer with ensartinib (25.8 vs 12.7 months; hazard ratio, 0.51 [95% CI, 0.35-0.72]) ... intracranial response rate 63.6% (7 of 11) with ensartinib vs 21.1% (4 of 19) with crizotinib",
    review_value="HR 0.56 (text 0.561), ORR 74 vs 67, PFS 25.8 vs 12.7, IC ORR 63.6 vs 21.1, OS HR 0.88",
    conflict="The published ITT PFS HR is 0.51 (0.35-0.72) by BIRC; 0.56 is not the ITT value in Horn 2021 (mITT HR 0.45). OS HR 0.88 is not in the primary paper - the review's source for it is needed.")
add(trial="ELEVATE (adjuvant ensartinib)", nct="NCT05341583", drug="Ensartinib", comparator="Placebo",
    generation="2G", line="Adjuvant", setting="Resected stage IB-IIIB", phase="3", randomised="Yes",
    masking="Quadruple (blinded)", assessor="Investigator/BICR", n_total=274, n_exp=137, n_ctrl=137,
    hr_pfs=0.20, hr_lo=0.10, hr_hi=0.37, year_readout=2026, year_first_report=2026, pmid="42418775",
    source="Yue 2026 NEJM (abstract)", verification="Extracted_OpenAccess",
    quote="At 24 months ... 86.4% in the ensartinib group and 53.5% in the placebo group (HR 0.20; 95% CI, 0.11 to 0.38); overall population HR 0.20 (0.10-0.37)",
    conflict="NEWER THAN THE REVIEW. Endpoint is DFS. This is the only placebo-controlled, fully blinded trial in the dataset.")

# ---------------------------------------------------------------- lorlatinib
add(trial="Lorlatinib phase 1", nct="NCT01970865", drug="Lorlatinib", comparator="None (single-arm)",
    generation="3G", line=">=2L", setting="Advanced", phase="1", randomised="No", masking="Open-label",
    assessor="Investigator", n_total=54, n_exp=41, orr_exp=46.0, pfs_exp=5.4, os_exp=22.3,
    ic_orr_exp=41.2, year_readout=2017, year_first_report=2017, pmid="29074098",
    doi="10.1016/S1470-2045(17)30680-0", source="Shaw 2017 Lancet Oncol + ClinicalTrials.gov",
    verification="Verified_Registry",
    quote="For ALK-positive patients, objective response 19 (46%) of 41 (95% CI 31-63); registry phase 1 ALK+ ORR 39.0, intracranial 41.2, PFS 5.4 months, OS 22.3 months")
add(trial="Lorlatinib phase 2 EXP1 (TKI-naive)", nct="NCT01970865", drug="Lorlatinib", comparator="None",
    generation="3G", line="1L", setting="Advanced", phase="2", randomised="No", masking="Open-label",
    assessor="IRC", n_total=30, orr_exp=90.0, pfs_exp=16.6, ic_orr_exp=75.0, os_exp="NR",
    year_readout=2025, year_first_report=2018, pmid="39581380", doi="10.1016/j.jtho.2024.11.011",
    source="ClinicalTrials.gov posted results + Ou 2025 JTO", verification="Verified_Registry",
    quote="EXP-1 ORR 90.0 (73.5-97.9); intracranial ORR 75.0 (34.9-96.8); PFS 16.6 months (11.8-28.3); OS not reached")
add(trial="Lorlatinib phase 2 EXP2-3A (post-crizotinib)", nct="NCT01970865", drug="Lorlatinib",
    comparator="None", generation="3G", line="2L", setting="Advanced", phase="2", randomised="No",
    masking="Open-label", assessor="IRC", n_total=59, orr_exp=74.1, pfs_exp=20.6, ic_orr_exp=58.8,
    os_exp="NR", year_readout=2025, year_first_report=2018, pmid="39581380",
    source="ClinicalTrials.gov posted results", verification="Verified_Registry",
    quote="EXP-2 ORR 74.1 (53.7-88.9); intracranial ORR 58.8; PFS 20.6 months; OS NR (95% CI 51.5-NR) for EXP2-3A")
add(trial="Lorlatinib phase 2 EXP3B-5 (post 2G TKI)", nct="NCT01970865", drug="Lorlatinib", comparator="None",
    generation="3G", line=">=3L", setting="Advanced", phase="2", randomised="No", masking="Open-label",
    assessor="IRC", n_total=139, orr_exp=39.6, pfs_exp=6.6, ic_orr_exp=56.1, os_exp=20.7,
    year_readout=2021, year_first_report=2018, pmid="33639216", doi="10.1016/j.annonc.2021.02.009",
    source="Felip 2021 Ann Oncol (abstract)", verification="Extracted_OpenAccess",
    quote="the objective response rate was 39.6% (31.4-48.2), intracranial ORR 56.1% (42.4-69.3) ... median progression-free survival 6.6 (5.4-7.4) months, median overall survival 20.7 months (16.1-30.3)",
    review_value="Lorlatinib Ph II: ORR ~40%, PFS ~6.9, N 228",
    conflict="ORR ~40% and PFS ~6.9 months correspond to the pooled post-2G-TKI cohorts (EXP3B-5, n=139), not to all 228 phase 2 patients.")
add(trial="CROWN (primary)", nct="NCT03052608", drug="Lorlatinib", comparator="Crizotinib", generation="3G",
    line="1L", setting="Advanced", phase="3", randomised="Yes", masking="Open-label", assessor="BICR",
    n_total=296, n_exp=149, n_ctrl=147, orr_exp=75.8, orr_ctrl=57.8, pfs_exp="NR", pfs_ctrl=9.3,
    hr_pfs=0.28, hr_lo=0.191, hr_hi=0.413, ic_orr_exp=65.8, ic_orr_ctrl=20.0,
    hr_os=0.72, hr_os_lo=0.414, hr_os_hi=1.249, year_readout=2020, year_first_report=2020,
    pmid="33207094", doi="10.1056/NEJMoa2027187",
    source="ClinicalTrials.gov posted results + Shaw 2020 NEJM", verification="Verified_Registry",
    quote="PFS NR vs 9.3 months, HR 0.28 (0.191-0.413); BICR ORR 75.8 vs 57.8%; IC-ORR 65.8 vs 20.0%",
    review_value="ORR 76 vs 58, HR 0.28, IC ORR 82 vs 23, N 296",
    conflict="IC-ORR 82 vs 23% is the NEJM subgroup with MEASURABLE brain metastases; the registry all-comers IC-ORR is 65.8 vs 20.0%. The review also says CROWN led to approval in 2018 - the 2018 accelerated approval rested on the phase 1/2 study; first-line (CROWN) approval was 2021.")
add(trial="CROWN (5-year)", nct="NCT03052608", drug="Lorlatinib", comparator="Crizotinib", generation="3G",
    line="1L", setting="Advanced", phase="3", randomised="Yes", masking="Open-label", assessor="BICR",
    n_total=296, pfs_exp="NR (5-yr PFS 60%)", pfs_ctrl=9.1, hr_pfs=0.19, hr_lo=0.13, hr_hi=0.27,
    year_readout=2024, year_first_report=2020, pmid="38819031", doi="10.1200/JCO.24.00581",
    source="Solomon 2024 JCO (abstract)", verification="Extracted_OpenAccess",
    quote="median PFS was not reached (NR [95% CI, 64.3 to NR]) with lorlatinib and 9.1 months with crizotinib (HR, 0.19 [95% CI, 0.13 to 0.27]); 5-year PFS 60% vs 8%; median time to intracranial progression NR vs 16.4 months (HR 0.06)")
add(trial="CROWN (7-year, 2026)", nct="NCT03052608", drug="Lorlatinib", comparator="Crizotinib",
    generation="3G", line="1L", setting="Advanced", phase="3", randomised="Yes", masking="Open-label",
    assessor="BICR", n_total=296, pfs_exp="NR (7-yr PFS 55%)", pfs_ctrl=9.1,
    hr_pfs=0.19, hr_lo=0.13, hr_hi=0.26,
    year_readout=2026, year_first_report=2020, pmid="42217582",
    source="Shaw 2026 Ann Oncol (abstract)", verification="Extracted_OpenAccess",
    quote="median PFS was not reached with lorlatinib (95% CI, 68.5-NR) and was 9.1 months with crizotinib (HR 0.19, 95% CI 0.13-0.26); 7-year PFS 55% and 3%. No new intracranial progression events occurred after the first 30 months on lorlatinib.",
    conflict="NEWER THAN THE REVIEW (7-year follow-up, published 2026).")
add(trial="Lorlatinib China phase 2", nct="NCT03909971", drug="Lorlatinib", comparator="None (two cohorts)",
    generation="3G", line="2L (cohort 1) / >=3L (cohort 2)", setting="Advanced, China", phase="2",
    randomised="No", masking="Open-label", assessor="ICR", n_total=109, orr_exp=70.1, pfs_exp=26.3,
    ic_orr_exp=83.8, os_exp="NR", year_readout=2024, year_first_report=2022, pmid="38879393",
    doi="10.1016/j.cllc.2024.05.001",
    source="ClinicalTrials.gov posted results + Lu 2024 Clin Lung Cancer", verification="Verified_Registry",
    quote="Cohort 1 ORR 70.1 (57.7-80.7), PFS 26.3 months, IC-ORR 83.8; cohort 2 ORR 47.6, PFS 5.6 months, IC-ORR 50.0, OS 21.9 months")
add(trial="Lorlatinib CNS-only relapse (phase 2)", nct="NCT02927340", drug="Lorlatinib", comparator="None",
    generation="3G", line=">=2L", setting="CNS-only progression", phase="2", randomised="No",
    masking="Open-label", assessor="Investigator", n_total=23, ic_orr_exp=59.0, ic_pfs_exp=24.6,
    year_readout=2022, year_first_report=2022, pmid="35584349", doi="10.1200/PO.22.00096",
    source="Dagogo-Jack 2022 JCO Precis Oncol (abstract)", verification="Extracted_OpenAccess",
    quote="The intracranial objective response rate was 59% with six complete and seven partial responses. The median intracranial progression-free survival was 24.6 months")
add(trial="Lorlatinib phase 4 (post 2G TKI)", nct="NCT04362072", drug="Lorlatinib", comparator="None",
    generation="3G", line="2L", setting="Advanced", phase="4", randomised="No", masking="Open-label",
    assessor="Investigator", n_total=71, orr_exp=42.0, pfs_exp=12.2, ic_orr_exp=47.0,
    year_readout=2026, year_first_report=2026, pmid="41949116",
    source="Bearz 2026 Future Oncol (abstract)", verification="Extracted_OpenAccess",
    quote="ORR was 42% (95% CI, 31%-55%) ... median progression-free survival was 12.2 months (6.9-22.1). In patients with CNS metastases (n = 30), intracranial ORR was 47%.")

# ------------------------------------------------------- newer / regional agents
add(trial="INTELLECT", nct="NCT04641754", drug="Iruplinalkib", comparator="None (single-arm)",
    generation="2G", line=">=2L (crizotinib-resistant)", setting="Advanced, China", phase="2",
    randomised="No", masking="Open-label", assessor="IRC", n_total=146, orr_exp=69.9, pfs_exp=19.8,
    ic_orr_exp=46.0, year_readout=2023, year_first_report=2023, pmid="36829154",
    doi="10.1186/s12916-023-02738-5", source="Shi 2023 BMC Med (abstract)",
    verification="Extracted_OpenAccess",
    quote="IRC-assessed ORR and DCR were 69.9% (61.7-77.2%) and 96.6% ... IRC-assessed median PFS 19.8 months (14.5-NE); investigator intracranial ORR 46% (41/90)")
add(trial="INSPIRE", nct="NCT04632758", drug="Iruplinalkib", comparator="Crizotinib", generation="2G",
    line="1L", setting="Advanced, China", phase="3", randomised="Yes", masking="Open-label",
    assessor="IRC", n_total=292, n_exp=143, n_ctrl=149, orr_exp=93.0, orr_ctrl=89.3,
    pfs_exp=27.7, pfs_ctrl=14.6, hr_pfs=0.34, hr_lo=0.23, hr_hi=0.52,
    ic_orr_exp=90.9, ic_orr_ctrl=60.0, year_readout=2024, year_first_report=2024, pmid="38280448",
    doi="10.1016/j.jtho.2024.01.013", source="Shi 2024 JTO (abstract)",
    verification="Extracted_OpenAccess",
    quote="median PFS, 27.7 mo [95% CI: 26.3-NE] versus 14.6 mo [11.1-16.5]; hazard ratio, 0.34 [98.02% CI: 0.23-0.52]. ORR by IRC 93.0% versus 89.3%; intracranial ORR 90.9% (10 of 11) versus 60.0% (9 of 15)",
    review_value="ORR 93.0 vs 89.3, HR 0.34, PFS 27.7 vs 14.6, IC ORR 91 vs 60, N 292",
    conflict="The HR interval is a 98.02% CI (interim analysis), not 95%. This changes the log-HR standard error.")
add(trial="Envonalkib phase 3 (primary)", nct="NCT04009317", drug="Envonalkib (TQ-B3139)",
    comparator="Crizotinib", generation="2G", line="1L", setting="Advanced, China", phase="3",
    randomised="Yes", masking="Open-label", assessor="IRC", n_total=264, n_exp=131, n_ctrl=133,
    orr_exp=81.68, orr_ctrl=70.68, pfs_exp=24.87, pfs_ctrl=11.60, hr_pfs=0.47, hr_lo=0.34, hr_hi=0.64,
    ic_orr_exp=78.95, ic_orr_ctrl=23.81, hr_os=0.84, hr_os_lo=0.48, hr_os_hi=1.47,
    year_readout=2023, year_first_report=2023, pmid="37574511", doi="10.1038/s41392-023-01538-w",
    source="Yang 2023 Signal Transduct Target Ther (abstract)", verification="Extracted_OpenAccess",
    quote="Median IRC-assessed PFS 24.87 (15.64-30.36) and 11.60 (8.28-13.73) months (HR = 0.47, 95% CI: 0.34-0.64); ORR 81.68% vs 70.68%; CNS-ORR 78.95% vs 23.81%")
add(trial="Envonalkib phase 3 (final)", nct="NCT04009317", drug="Envonalkib (TQ-B3139)",
    comparator="Crizotinib", generation="2G", line="1L", setting="Advanced, China", phase="3",
    randomised="Yes", masking="Open-label", assessor="Investigator", n_total=264,
    pfs_exp=30.4, pfs_ctrl=12.0, hr_pfs=0.48, hr_lo=0.35, hr_hi=0.65,
    year_readout=2026, year_first_report=2023, pmid="42830869",
    source="Huang 2026 MedComm (abstract)", verification="Extracted_OpenAccess",
    quote="Envonalkib significantly improved PFS over crizotinib (median PFS: 30.4 vs. 12.0 months, p < 0.0001; HR = 0.48, 95% CI: 0.35-0.65)",
    conflict="NEWER THAN THE REVIEW (46.5-month follow-up, 2026).")
add(trial="Dirozalkib (XZP-3621) phase 3", nct="NCT05204628", drug="Dirozalkib", comparator="Crizotinib",
    generation="2G", line="1L", setting="Advanced, China", phase="3", randomised="Yes",
    masking="Open-label", assessor="Investigator/BICR", n_total=275, n_exp=137, n_ctrl=138,
    pfs_exp=29.5, pfs_ctrl=12.9, hr_pfs=0.47, hr_lo=0.34, hr_hi=0.66,
    year_readout=2026, year_first_report=2026, pmid="43011476",
    source="Liu 2026 Cancer Commun (abstract)", verification="Extracted_OpenAccess",
    quote="Median investigator-assessed PFS was 29.5 vs 12.9 months (HR = 0.47, 95% CI = 0.34 to 0.66; P < 0.001); BICR-assessed 27.5 vs 12.9 months (HR = 0.54, 0.39-0.74)",
    conflict="NEWER THAN THE REVIEW (2026).")
add(trial="Ficonalkib (SY-3505) phase 1/2", nct="NCT04223349", drug="Ficonalkib",
    comparator="None (single-arm)", generation="3G", line=">=2L (post 2G TKI)", setting="Advanced, China",
    phase="1/2", randomised="No", masking="Open-label", assessor="Investigator", n_total=127,
    orr_exp=47.5, year_readout=2024, year_first_report=2024, pmid="38295954",
    doi="10.1016/j.jtho.2024.01.011", source="Shi 2024 JTO (abstract)",
    verification="Extracted_OpenAccess",
    quote="The ORR in efficacy-assessable patients who received ficonalkib at 600 mg QD was 47.5% (38 of 80, 95% CI: 36.2%-59.0%)")
add(trial="Deulorlatinib phase 1", nct="NCT04632758-TGRX", drug="Deulorlatinib (TGRX-326)",
    comparator="None", generation="3G", line="Mixed", setting="Advanced, China", phase="1",
    randomised="No", masking="Open-label", assessor="Investigator", n_total=198,
    orr_exp="87.9 (TKI-naive) / 38.1 (post-2G)", ic_orr_exp="75 (TKI-naive) / 70.4 (post-2G)",
    year_readout=2025, year_first_report=2025, pmid="39551469", doi="10.1016/j.jtho.2024.11.002",
    source="Zhao 2025 JTO (abstract)", verification="Extracted_OpenAccess",
    quote="For crizotinib-treated (n = 14), second-generation TKI-treated (n = 97), and TKI-naive (n = 33) patients, the ORR at RP2D was 71.4%, 38.1%, and 87.9%; intracranial ORR 50%, 70.4%, and 75%",
    conflict="NCT number for this phase 1 needs checking against the paper; the registry ID recorded here is provisional.")
add(trial="Deulorlatinib pivotal phase 2", nct="NCT05315700", drug="Deulorlatinib (TGRX-326)",
    comparator="None", generation="3G", line=">=2L (post 2G TKI)", setting="Advanced, China", phase="2",
    randomised="No", masking="Open-label", assessor="IRC", n_total=163, orr_exp=43.7, pfs_exp=11.1,
    ic_orr_exp=55.8, year_readout=2026, year_first_report=2026, pmid="42031067",
    source="Huang 2026 JTO (abstract)", verification="Extracted_OpenAccess",
    quote="IRC-assessed ORR of 43.7% (95% CI, 35.8-51.8) ... median PFS 11.1 months (8.3-13.7); intracranial ORR 55.8% (39.9-70.9); G1202R (n = 8) ORR 62.5%, median PFS 11.0 months",
    conflict="NEWER THAN THE REVIEW (2026). NCT number provisional - confirm from the paper.")
add(trial="Conteltinib (CT-707) phase 1", nct="NCT02695550", drug="Conteltinib", comparator="None",
    generation="2G", line="Mixed, China", setting="Advanced", phase="1", randomised="No",
    masking="Open-label", assessor="Investigator", n_total=64, orr_exp=64.1, pfs_exp=15.9,
    year_readout=2022, year_first_report=2022, pmid="36424628", doi="10.1186/s12916-022-02646-0",
    source="Xing 2022 BMC Med (abstract)", verification="Extracted_OpenAccess",
    quote="Among 39 ALK TKI-naive patients, ORR was 64.1% (47.2-78.8), median PFS 15.9 months (9.26-23.3)")
add(trial="TQ-B3139 (envonalkib) phase 1", nct="NCT03130881", drug="Envonalkib (TQ-B3139)",
    comparator="None", generation="2G", line="Mixed, China", setting="Advanced", phase="1",
    randomised="No", masking="Open-label", assessor="Investigator", n_total=63, orr_exp=76.7,
    pfs_exp=25.2, ic_orr_exp=70.0, ic_pfs_exp=15.9, year_readout=2022, year_first_report=2022,
    pmid="35940055", doi="10.1016/j.ejca.2022.06.038", source="Ma 2022 Eur J Cancer (abstract)",
    verification="Extracted_OpenAccess",
    quote="At >=200 mg BID, ORR was 76.7% (33/43) and mPFS 25.2 months for TKI-naive patients; TKI-treated ORR 37.5%, mPFS 5.4 months; intracranial ORR 70% (7/10), intracranial PFS 15.9 months")
add(trial="Iruplinalkib phase 1", nct="NCT03389815", drug="Iruplinalkib (WX-0593)", comparator="None",
    generation="2G", line="Mixed, China", setting="Advanced", phase="1", randomised="No",
    masking="Open-label", assessor="Investigator", n_total=153, year_readout=2022, year_first_report=2022,
    pmid="35087031", doi="10.1038/s41392-021-00841-8",
    source="Shi 2022 Signal Transduct Target Ther", verification="Needs_PDF_Verification",
    quote="PubMed abstract is truncated before the efficacy numbers; ORR/PFS by cohort need the full text.")
add(trial="ALKOVE-1 (neladalkib)", nct="NCT05384626", drug="Neladalkib (NVL-655)",
    comparator="None (single-arm)", generation="4G", line=">=2L (heavily pretreated)", setting="Advanced",
    phase="1/2", randomised="No", masking="Open-label", assessor="Investigator/BICR", n_total=133,
    orr_exp="38 (all doses); ~54-58 (ALK-mutation positive)", year_readout=2025, year_first_report=2024,
    source="2025 Biochem Pharmacol review (Ashton); conference data", verification="Verified_From_Review",
    review_value="ORR ~38% all doses, ~58% selected mutations, N 133; text: 54-55% any mutation, G1202R 71-76%, compound 56-58%, lorlatinib-naive ~57%, DOR ~14 months",
    conflict="No peer-reviewed ALKOVE-1 efficacy publication is indexed in PubMed as at 21 Dec 2026. These are conference-reported values; the user's PDF or abstract is needed to verify them.")
add(trial="ALKAZAR (neladalkib 1L)", nct="NCT06765109", drug="Neladalkib (NVL-655)",
    comparator="Alectinib or lorlatinib", generation="4G", line="1L", setting="Advanced", phase="3",
    randomised="Yes", masking="Single", assessor="BICR", n_total=450,
    year_readout="Ongoing (started 2025-07-17)", source="ClinicalTrials.gov registry record",
    verification="Verified_Registry",
    quote="Phase 3, randomised, single-masked, enrolment target 450, start date 2025-07-17, status RECRUITING")
add(trial="TPX-0131 phase 1", nct="NCT04849273", drug="Zotizalkib (TPX-0131)", comparator="None",
    generation="4G", line=">=2L", setting="Advanced", phase="1", randomised="No", masking="Open-label",
    assessor="Investigator", n_total=11, year_readout="Terminated",
    source="ClinicalTrials.gov registry record", verification="Verified_Registry",
    quote="Status TERMINATED with 11 participants enrolled (start 2021-07-28)")
add(trial="STARTRK-1 / ALKA-372-001 (entrectinib)", nct="NCT02097810", drug="Entrectinib", comparator="None",
    generation="Multi-target (ALK/ROS1/TRK)", line="Mixed", setting="Advanced solid tumours", phase="1",
    randomised="No", masking="Open-label", assessor="Investigator", n_total=84,
    year_readout=2017, year_first_report=2017, pmid="28183697", doi="10.1158/2159-8290.CD-16-1237",
    source="Drilon 2017 Cancer Discov", verification="Verified_From_Review",
    review_value="ALK ORR 57%",
    conflict="The pooled phase 1 abstract reports responses qualitatively; the 57% ALK ORR needs the full text or the review's source.")

if __name__ == "__main__":
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    out = os.path.join(here, "data", "clinical_trials.json")
    with io.open(out, "w", encoding="utf-8") as fh:
        json.dump(R, fh, indent=1, ensure_ascii=False)
    print(len(R), "clinical rows ->", out)
