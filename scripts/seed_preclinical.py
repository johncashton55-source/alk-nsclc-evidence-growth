# -*- coding: utf-8 -*-
"""Seed rows for the Preclinical_Studies tab.

One row = one comparison: a drug tested against one ALK target (wild-type fusion
or a named resistance mutation) in one assay, in one paper.

Potency values come from tables and text in the open-access full text of each
paper (fetched from PubMed Central), so they are Extracted_OpenAccess unless
stated otherwise. Rigor items follow the CB2 blueprint: randomisation, blinding,
sample-size calculation and group size are scored only for IN VIVO experiments,
where they are meaningful; in vitro rows carry replicate counts instead.
"""
import io
import json
import os

K = ("row paper first_author year pmid pmc drug drug_generation assay model target "
     "ic50_nM fold_vs_wt comparator_drug comparator_ic50_nM tgi_pct in_vivo_model "
     "kp_uu trk_selectivity randomisation blinding n_per_group sample_size_calc "
     "replicates rigor_score verification quote").split()
R = []
PAPERS = {}


def paper(key, **kw):
    PAPERS[key] = kw


def add(pkey, **kw):
    p = PAPERS[pkey]
    kw.setdefault('row', len(R) + 1)
    for f in ('paper', 'first_author', 'year', 'pmid', 'pmc', 'randomisation', 'blinding',
              'n_per_group', 'sample_size_calc', 'replicates', 'rigor_score'):
        kw.setdefault(f, p.get(f, ""))
    kw.setdefault('verification', 'Extracted_OpenAccess')
    for f in K:
        kw.setdefault(f, "")
    R.append({f: kw[f] for f in K})


def grid(pkey, assay, model, drugs, targets, table, **common):
    """table[target] = list of IC50 aligned with drugs; '' entries are skipped."""
    wt = table.get(targets[0], [])
    for t in targets:
        row = table.get(t)
        if not row:
            continue
        for d, v in zip(drugs, row):
            if v in ("", None):
                continue
            fold = ""
            try:
                if wt and wt[drugs.index(d)] not in ("", None) and t != targets[0]:
                    w = float(str(wt[drugs.index(d)]).lstrip('>~<'))
                    fold = round(float(str(v).lstrip('>~<')) / w, 1) if w else ""
            except (ValueError, TypeError, ZeroDivisionError):
                fold = ""
            add(pkey, drug=d, drug_generation=GEN.get(d, ""), assay=assay, model=model,
                target=t, ic50_nM=v, fold_vs_wt=fold, **common)


GEN = {"Crizotinib": "1G", "Ceritinib": "2G", "Alectinib": "2G", "Brigatinib": "2G",
       "AP26113 (brigatinib)": "2G", "Ensartinib": "2G", "Iruplinalkib": "2G",
       "ASP3026": "2G (discontinued)", "TAE684": "Tool compound", "X-376": "Tool compound",
       "X-396 (ensartinib)": "2G", "Lorlatinib": "3G", "PF-06463922 (lorlatinib)": "3G",
       "Gilteritinib": "Repurposed (FLT3/AXL)", "Zotizalkib": "4G", "Neladalkib": "4G",
       "TPX-0131 (zotizalkib)": "4G", "NVL-655 (neladalkib)": "4G", "Repotrectinib": "Multi-target"}

# ---------------------------------------------------------------------------
paper("murray21", paper="TPX-0131, a potent CNS-penetrant next-generation inhibitor of wild-type ALK and ALK-resistant mutations",
      first_author="Murray", year=2021, pmid="34158340", pmc="PMC9398166",
      randomisation="Yes (by tumour size at randomisation)", blinding="Not reported",
      n_per_group="Not reported", sample_size_calc="No", replicates="3 independent replicates",
      rigor_score=1)
D6 = ["TPX-0131 (zotizalkib)", "Crizotinib", "Alectinib", "Brigatinib", "Ceritinib", "Lorlatinib"]
T_SINGLE = ["WT", "I1171N", "I1171S", "I1171T", "L1196M", "L1198F", "G1202R", "G1269A", "G1269S"]
grid("murray21", "Ba/F3 cell proliferation IC50", "Ba/F3 EML4-ALK", D6, T_SINGLE, {
    "WT": [0.4, 50, 7.4, 12, 3.9, 0.8],
    "I1171N": [516, 254, 4310, 49, 72, 48],
    "I1171S": [189, 188, 306, 31, 27, 31],
    "I1171T": [316, 232, 210, 33, 29, 25],
    "L1196M": [0.5, 274, 50, 21, 5.4, 38],
    "L1198F": ["<0.2", 18, 397, 74, 618, 30],
    "G1202R": [0.2, 434, 2690, 188, 329, 52],
    "G1269A": [13, 451, 197, 20, 15, 49],
    "G1269S": [701, 1390, 671, 46, 97, 191]},
     quote="Table 2: Inhibitory activity (IC50) of TPX-0131 and other ALK inhibitors in Ba/F3 cell proliferation assays against single and compound EML4-ALK mutations")
T_COMP = ["WT", "L1196M/L1198F", "L1198F/C1156Y", "L1198F/I1171N", "G1202R/C1156Y",
          "G1202R/L1196M", "G1202R/L1198F", "G1202R/G1269A", "G1202R/G1269A/L1204V",
          "G1202R/G1269A/L1198F"]
grid("murray21", "Ba/F3 cell proliferation IC50", "Ba/F3 EML4-ALK (compound mutants)", D6, T_COMP, {
    "WT": [0.4, 50, 7.4, 12, 3.9, 0.8],
    "L1196M/L1198F": ["<0.2", 252, 2250, 253, 1410, 1310],
    "L1198F/C1156Y": ["<0.2", 19.3, 776, 102, 1310, 140],
    "L1198F/I1171N": [1.6, 626, 236, 55.1, 64.1, 78.7],
    "G1202R/C1156Y": [0.2, 745, 2420, 810, 1300, 521],
    "G1202R/L1196M": [0.7, 808, ">10000", 1100, 1260, 4780],
    "G1202R/L1198F": ["<0.2", 188, 3000, 2040, 2010, 1710],
    "G1202R/G1269A": [9.9, 705, 7200, 164, 303, 636],
    "G1202R/G1269A/L1204V": [14.9, 634, 6740, 176, 345, 673],
    "G1202R/G1269A/L1198F": [0.2, 596, ">10000", 907, 1670, 6330]},
     quote="Table 2 (compound mutations). Previous generations did not potently inhibit any of the nine compound mutations tested (IC50 19-10,000 nmol/L)")
for tgt, dose, tgi in [("G1202R", "2 mg/kg BID", 64), ("G1202R", "5 mg/kg BID", 120),
                       ("G1202R", "10 mg/kg BID", 200), ("G1202R/L1198F", "2-10 mg/kg BID", 200),
                       ("G1202R/L1196M", "0.6 mg/kg BID", 19), ("G1202R/L1196M", "2 mg/kg BID", 44),
                       ("G1202R/L1196M", "5 mg/kg BID", 83), ("G1202R/L1196M", "10 mg/kg BID", 200)]:
    add("murray21", drug="TPX-0131 (zotizalkib)", drug_generation="4G",
        assay="In vivo tumour growth inhibition", model="Ba/F3 EML4-ALK CDX",
        target=tgt, tgi_pct=tgi, in_vivo_model="Subcutaneous Ba/F3 CDX, " + dose,
        quote="TGI = 100%x(1-(TVt-TV0)/(CVt-CV0)); TGI >100% indicates regression, 200% = complete regression")
for tgt, tgi in [("G1202R", 158), ("G1202R/L1198F", 31), ("G1202R/L1196M", 18)]:
    add("murray21", drug="Lorlatinib", drug_generation="3G",
        assay="In vivo tumour growth inhibition", model="Ba/F3 EML4-ALK CDX",
        target=tgt, tgi_pct=tgi, in_vivo_model="Subcutaneous Ba/F3 CDX, 5 mg/kg BID",
        quote="lorlatinib treatment at 5 mg/kg twice daily resulted in %s%% TGI" % tgi)

# ---------------------------------------------------------------------------
paper("lin24", paper="NVL-655 is a selective and brain-penetrant inhibitor of diverse ALK-mutant oncoproteins, including lorlatinib-resistant compound mutations",
      first_author="Lin", year=2024, pmid="39269178", pmc="PMC11609626",
      randomisation="Yes (by tumour volume / bioluminescence)", blinding="Not reported",
      n_per_group="5-10 mice per group", sample_size_calc="No",
      replicates="Not stated per assay", rigor_score=1)
for d, t, v, q in [
    ("NVL-655 (neladalkib)", "WT (biochemical, 335-kinase screen)", 2.8,
     "In a biochemical activity screen against 335 WT human kinases, NVL-655 selectively inhibited ALK with IC50 = 2.8 nmol/L"),
    ("NVL-655 (neladalkib)", "WT ALK fusions (8 cell lines, average)", "<1.1",
     "NVL-655 potently inhibited eight cell lines expressing WT ALK fusions with average IC50 < 1.1 nmol/L"),
    ("NVL-655 (neladalkib)", "G1202R", 0.9,
     "NVL-655 was 57-fold more potent than lorlatinib against ALKG1202R (IC50 = 0.9 vs. 51 nmol/L)"),
    ("Lorlatinib", "G1202R", 51,
     "NVL-655 was 57-fold more potent than lorlatinib against ALKG1202R (IC50 = 0.9 vs. 51 nmol/L)"),
    ("NVL-655 (neladalkib)", "G1202R/L1196M", 1.8,
     "1G, 2G, and 3G ALK TKIs inhibited recombinant ALKG1202R/L1196M with IC50 > 100 nmol/L. By contrast, NVL-655 potently inhibited ALKG1202R/L1196M with an IC50 of 1.8 nmol/L"),
    ("NVL-655 (neladalkib)", "I1171N", 27,
     "In cell viability testing, I1171N was one of the least sensitive mutations for NVL-655, with IC50 = 27 nmol/L"),
    ("NVL-655 (neladalkib)", "I1171N/L1198F", 16,
     "NVL-655 inhibited ALKI1171N/L1198F with a moderate IC50 of 16 nmol/L, which was 12-fold more potent than lorlatinib (IC50 = 183 nmol/L)"),
    ("Lorlatinib", "I1171N/L1198F", 183,
     "12-fold more potent than lorlatinib (IC50 = 183 nmol/L)")]:
    add("lin24", drug=d, drug_generation=GEN.get(d, ""), assay="Biochemical / Ba/F3 cell viability IC50",
        model="Recombinant ALK and Ba/F3 EML4-ALK v1", target=t, ic50_nM=v, quote=q)
add("lin24", drug="NVL-655 (neladalkib)", drug_generation="4G", assay="Unbound brain-to-plasma ratio",
    model="Wistar Han rat, 10 mg/kg PO", target="CNS penetration", kp_uu=0.16,
    quote="NVL-655 exhibited an unbound brain-to-plasma partition coefficient (Kp,uu) of 0.16 in Wistar Han rats ... comparable with that of lorlatinib (Kp,uu = 0.11)")
add("lin24", drug="Lorlatinib", drug_generation="3G", assay="Unbound brain-to-plasma ratio",
    model="Rat", target="CNS penetration", kp_uu=0.11,
    quote="comparable with that of lorlatinib (Kp,uu = 0.11), a TKI with high CNS penetration")
add("lin24", drug="NVL-655 (neladalkib)", drug_generation="4G", assay="ALK-over-TRKB selectivity window",
    model="Biochemical / cellular", target="TRKB selectivity", trk_selectivity=">=22-fold for every ALK oncogene tested",
    quote="NVL-655 was the most selective TKI for ALK over TRKB and was the only TKI to have a >=22-fold window for ALK and every mutant ALK oncogene shown; only 2% TRKB inhibition at 100 nmol/L")
add("lin24", drug="Lorlatinib", drug_generation="3G", assay="ALK-over-TRKB selectivity window",
    model="Biochemical / cellular", target="TRKB selectivity",
    trk_selectivity=">200-fold for WT ALK, eroded to 11-14-fold for G1202R, I1171N, L1196M",
    quote="Lorlatinib had a >200-fold selectivity window for WT ALK, but this window was eroded to only 11- to 14-fold for ALKG1202R, ALKI1171N, and ALKL1196M ... 41% TRKB inhibition by lorlatinib at 640 nmol/L")
add("lin24", drug="Zotizalkib", drug_generation="4G", assay="ALK-over-TRKB selectivity window",
    model="Biochemical / cellular", target="TRKB selectivity", trk_selectivity="<=0.63-fold (TRKB inhibited more strongly than ALK)",
    quote="Zotizalkib exhibited a <=0.63-fold selectivity window for every ALK oncogene tested, indicating stronger activity against TRKB than ALK or ALK mutants")

# ---------------------------------------------------------------------------
paper("zou15", paper="PF-06463922, an ALK/ROS1 inhibitor, overcomes resistance to first and second generation ALK inhibitors in preclinical models",
      first_author="Zou", year=2015, pmid="26144315", pmc="PMC4504786",
      randomisation="Yes (stratified on initial tumour size)", blinding="No (explicitly stated)",
      n_per_group="8-12 per group", sample_size_calc="Yes (80% power to detect 70% TGI)",
      replicates="n=3-7", rigor_score=3)
for t, v, q in [
    ("L1196M", "15-43", "PF-06463922 showed strong ALK phosphorylation potency against the L1196M (IC50 = 15-43 nM)"),
    ("G1269A", "14-80", "and G1269A (IC50 = 14-80 nM) ALK mutants"),
    ("1151Tins", "38-50", "potent ALK phosphorylation activity against the 1151Tins (IC50 = 38-50 nM)"),
    ("G1202R", "77-113", "and G1202R (IC50 = 77-113 nM) ALK mutants that confer a high-level of resistance to all 2nd generation ALK inhibitors")]:
    add("zou15", drug="PF-06463922 (lorlatinib)", drug_generation="3G",
        assay="ALK phosphorylation IC50", model="Ba/F3 / H3122 EML4-ALK", target=t, ic50_nM=v, quote=q)
for t, v, cv in [("Mutant line 1", 47, 3240), ("Mutant line 2", 63, 1046), ("Mutant line 3", 23, 271)]:
    add("zou15", drug="PF-06463922 (lorlatinib)", drug_generation="3G", assay="Cell growth IC50",
        model="Crizotinib-resistant lines", target=t, ic50_nM=v,
        comparator_drug="Crizotinib", comparator_ic50_nM=cv,
        quote="Cell growth IC50 values for PF-06463922 were 47 nM, 63 nM and 23 nM, respectively, compared with 3240 nM, 1046 nM and 271 nM, respectively, for crizotinib")
for t, ceff, mdl in [("WT", 6.5, "H3122 EML4-ALK WT"), ("G1269A", 38, "H3122 EML4-ALK G1269A"),
                     ("L1196M", 68, "H3122 EML4-ALK L1196M"), ("G1202R", 165, "3T3 EML4-ALK G1202R")]:
    add("zou15", drug="PF-06463922 (lorlatinib)", drug_generation="3G",
        assay="Efficacious free concentration for tumour stasis (100% TGI)", model=mdl, target=t,
        ic50_nM=ceff, tgi_pct=100, in_vivo_model="Subcutaneous xenograft",
        quote="the Ceffs for tumour stasis (100%% TGI) were determined to be 6.5 nM (WT), 38 nM (G1269A), 68 nM (L1196M) and 165 nM (G1202R)")
add("zou15", drug="PF-06463922 (lorlatinib)", drug_generation="3G", assay="Brain free fraction ratio",
    model="Mice with intracranial tumours", target="CNS penetration", kp_uu="0.30 +/- 0.13",
    quote="the brain free fraction of PF-06463922 (0.30 +/- 0.13) relative to free plasma concentration was > 4-fold higher than that of PF-06439015 (0.07 +/- 0.02)")

# ---------------------------------------------------------------------------
paper("takei25", paper="Preclinical prediction of resistance mutations and proposal of sequential treatment strategies for ALK-positive lung cancer",
      first_author="Takei", year=2025, pmid="40993323", pmc="PMC12508005",
      randomisation="Not applicable (in vitro)", blinding="Not reported", n_per_group="",
      sample_size_calc="No", replicates="Not stated", rigor_score=0)
D7 = ["Zotizalkib", "Gilteritinib", "Neladalkib", "Alectinib", "Crizotinib", "Lorlatinib", "Brigatinib"]
grid("takei25", "Ba/F3 cell viability IC50", "Ba/F3 EML4-ALK", D7,
     ["no mutation", "G1202R", "I1171N"], {
         "no mutation": [6.5, 1.1, 0.2, 11.1, 85.2, 3.0, 25.2],
         "G1202R": [9.0, 107.1, 0.1, 299.5, 315.8, 59.0, 156.3],
         "I1171N": [190.7, 0.9, 19.1, 145.1, 243.3, 69.4, 68.7]},
     quote="Table II: IC50s of several ALK-TKIs in the presence of various resistance mutations")
grid("takei25", "Ba/F3 cell viability IC50", "Ba/F3 EML4-ALK (G1202R compound mutants)", D7,
     ["no mutation", "G1202R/F1174L", "G1202R/F1245L", "G1202R/P1153H"], {
         "no mutation": [6.5, 1.1, 0.2, 11.1, 85.2, 3.0, 25.2],
         "G1202R/F1174L": [277.5, "", "", ">3000", 350.8, 466.4, 683.3],
         "G1202R/F1245L": [81.0, "", "", 27.9, 112.6, 6.8, 85.8],
         "G1202R/P1153H": [77.2, "", "", ">3000", 345.9, 102.9, 283.0]},
     quote="Table II, G1202R-containing double mutants")
grid("takei25", "Ba/F3 cell viability IC50", "Ba/F3 EML4-ALK (I1171N compound mutants)", D7,
     ["no mutation", "I1171N/E1210K", "I1171N/D1203N", "I1171N/E1129V", "I1171N/E1129K",
      "I1171N/C1156Y", "I1171N/L1256F"], {
         "no mutation": [6.5, 1.1, 0.2, 11.1, 85.2, 3.0, 25.2],
         "I1171N/E1210K": ["", 165.4, "", 849.7, 402.1, 116.5, 167.7],
         "I1171N/D1203N": ["", 261.9, "", 931.1, 842.7, 894.9, 478.8],
         "I1171N/E1129V": ["", 68.9, 286.0, 540.1, 597.9, 350.6, 301.5],
         "I1171N/E1129K": ["", "", 251.4, 444.5, 493.4, 287.9, 278.3],
         "I1171N/C1156Y": ["", "", 194.5, 519.5, 451.1, 833.3, 279.0],
         "I1171N/L1256F": ["", "", ">3000", 17.8, 401.2, ">3000", 74.0]},
     quote="Table II, I1171N-containing double mutants")

# ---------------------------------------------------------------------------
paper("villa24", paper="New pan-ALK inhibitor-resistant EML4::ALK mutations detected by liquid biopsy in lung cancer patients",
      first_author="Villa", year=2024, pmid="38448512", pmc="PMC11589140",
      randomisation="Not applicable (in vitro)", blinding="Not reported",
      sample_size_calc="No", replicates="Not stated", rigor_score=0)
D7b = ["Crizotinib", "Brigatinib", "Ceritinib", "Alectinib", "Lorlatinib", "Zotizalkib", "Repotrectinib"]
grid("villa24", "Ba/F3 cell viability IC50", "Ba/F3 EML4::ALK", D7b,
     ["WT", "E1154K", "F1174L", "L1196P", "L1198R", "T1211I", "D1232N", "C1235R", "C1237Y",
      "E1154K/F1174L", "L1196M/G1202R"], {
         "WT": [90, 30, 37, 19, 1.8, 7.1, 67],
         "E1154K": [205, 46, 129, 13, 4.6, 7.6, 64],
         "F1174L": [199, 57, 484, 19, 5.7, 53, 227],
         "L1196P": [2140, 3112, 1798, ">3000", 1854, 338, 1061],
         "L1198R": [230, 207, 106, 59, 7.6, 7.2, 57],
         "T1211I": [32, 19, 23, 4.7, 0.4, 7.0, 66],
         "D1232N": [45, 20, 18, 8, 1.4, 7.0, 31],
         "C1235R": [191, 33, 110, 50, 1.8, 8.0, 42],
         "C1237Y": [1230, 330, ">10000", ">3000", 1051, 274, 488],
         "E1154K/F1174L": [159, 59, 324, 40, 5.8, 31, 100],
         "L1196M/G1202R": [2401, 1429, 1826, 2461, 1964, "", ""]},
     quote="Table: Activity of ALK inhibitors (IC50, nM) on EML4::ALK-transfected Ba/F3 cells, wild-type (WT) or mutant")

# ---------------------------------------------------------------------------
paper("fontana15", paper="Activity of second-generation ALK inhibitors against crizotinib-resistant mutants in an NPM-ALK model",
      first_author="Fontana", year=2015, pmid="25727400", pmc="PMC4529334",
      randomisation="Not applicable (in vitro)", blinding="Not reported",
      sample_size_calc="No", replicates="Not stated", rigor_score=0)
D4 = ["AP26113 (brigatinib)", "ASP3026", "Alectinib", "Ceritinib"]
TF = ["WT", "C1156Y", "L1196M", "L1152R", "G1202R", "G1269A", "S1206Y"]
grid("fontana15", "Ba/F3 cell proliferation IC50 (nM, converted from uM)",
     "Ba/F3 EML4-ALK", D4, TF, {
         "WT": [6, 56, 13, 21], "C1156Y": [5, 90, 10, 26], "L1196M": [8, 141, 22, 19],
         "L1152R": [1, 514, 17, 99], "G1202R": [325, 1210, 868, 467],
         "G1269A": [9, 118, 84, 33], "S1206Y": [21, 118, 37, 38]},
     quote="Table 2 (values reported in umol/L, converted to nM here): Ba/F3 EA WT 0.006, EA G1202R 0.325 for AP26113 etc")
grid("fontana15", "Ba/F3 cell proliferation IC50 (nM, converted from uM)",
     "Ba/F3 NPM-ALK", D4, TF, {
         "WT": [11, 84, 20, 20], "C1156Y": [16, 284, 38, 71], "L1196M": [30, 682, 32, 42],
         "L1152R": [4, 2763, 47, 288], "G1202R": [149, 1177, 549, 277],
         "G1269A": [11, 364, 104, 19], "S1206Y": [22, 110, 25, 37]},
     quote="Table 2, NPM-ALK (NA) rows")
add("fontana15", drug="Crizotinib", drug_generation="1G", assay="Ba/F3 cell proliferation IC50",
    model="Ba/F3 EML4-ALK", target="WT", ic50_nM=11,
    quote="The IC50 value for EA WT was 11 nmol/L, while the corresponding values for mutated cells lie in a range comprised between 36 and 785 nmol/L")
add("fontana15", drug="Crizotinib", drug_generation="1G", assay="Ba/F3 cell proliferation IC50",
    model="Ba/F3 NPM-ALK", target="WT", ic50_nM=42,
    quote="the observed IC50 value for NA WT cell lines was 42 nmol/L, while the corresponding values for mutated cells are in a range comprised between 121 and 902 nmol/L")

# ---------------------------------------------------------------------------
paper("mologni15", paper="NPM/ALK mutants resistant to ASP3026 display variable sensitivity to alternative ALK inhibitors",
      first_author="Mologni", year=2015, pmid="25749034", pmc="PMC4467397",
      randomisation="Not applicable (in vitro)", blinding="Not reported",
      sample_size_calc="No", replicates="mean +/- SD", rigor_score=0)
D6b = ["ASP3026", "AP26113 (brigatinib)", "Alectinib", "Crizotinib", "Ceritinib", "PF-06463922 (lorlatinib)"]
grid("mologni15", "Ba/F3 cell viability IC50", "Ba/F3 NPM-ALK", D6b,
     ["WT", "G1128S", "C1156F", "I1171N", "I1171T", "F1174I", "N1178H", "E1210K", "C1156F/D1203N"], {
         "WT": [70, 6.7, 3.8, 41, 21, 1.2],
         "G1128S": [1022, 4.9, 8.2, 140, 102, 12],
         "C1156F": [1293, 143, 149, 80, 217, 183],
         "I1171N": [519, 35, 108, 251, 187, 11],
         "I1171T": [445, 51, 73, 95, 82, 173],
         "F1174I": [184, 6.2, 3.2, 48, 13, 2.2],
         "N1178H": [169, 17, 4.5, 47, 42, 2.9],
         "E1210K": [748, 103, 120, 99, 187, 67],
         "C1156F/D1203N": [2809, 67, 15, 570, 254, 64]},
     quote="Table 2: IC50 values [nanomolar units] obtained with parental and N/A-transfected Ba/F3 cells treated with the indicated inhibitors")

# ---------------------------------------------------------------------------
paper("mizuta21", paper="Gilteritinib overcomes lorlatinib resistance in ALK-rearranged cancer",
      first_author="Mizuta", year=2021, pmid="33627640", pmc="PMC7904790",
      randomisation="Yes (at ~150-200 mm3)", blinding="Not reported", n_per_group="6 per group",
      sample_size_calc="No", replicates="N=3 independent experiments", rigor_score=1)
for t, v in [("I1171T", 4.17), ("I1171N", 6.13), ("I1171S", 2.86), ("V1180L", 1.45),
             ("L1196M", 20.4), ("G1202R", 168), ("C1156Y", 0.66), ("F1174V", 3.41),
             ("F1245V", 1.41), ("G1269A", 1.39), ("T1151K", 1.24), ("L1256F", 0.34),
             ("I1171S/G1269A", 13.3), ("I1171N/F1174I", 23.5), ("I1171N/F1174L", 3.15),
             ("I1171N/L1196M", 14.0), ("I1171N/L1198F", 1.64), ("I1171N/L1198H", 6.95),
             ("I1171N/L1256F", 0.41), ("I1171N/G1269A", 11.4), ("G1202R/L1196M", 117),
             ("D1203N/F1245V", 64), ("L1196M/D1203N", 109)]:
    add("mizuta21", drug="Gilteritinib", drug_generation="Repurposed (FLT3/AXL)",
        assay="Ba/F3 cell viability IC50", model="Ba/F3 EML4-ALK", target=t, ic50_nM=v,
        quote="gilteritinib IC50 values reported in the Results text and Supplementary Table 1")

# ---------------------------------------------------------------------------
paper("yoda18", paper="Sequential ALK inhibitors can select for lorlatinib-resistant compound ALK mutations in ALK-positive lung cancer",
      first_author="Yoda", year=2018, pmid="29650534", pmc="PMC5984716",
      randomisation="Not reported", blinding="Not reported", sample_size_calc="No", rigor_score=0)
for mdl, t, v in [("Ba/F3", "G1202R/L1196M", 1116), ("Ba/F3", "G1202R", 37), ("Ba/F3", "L1196M", 18),
                  ("H3122", "G1202R/L1196M", 2253), ("H3122", "G1202R", 46)]:
    add("yoda18", drug="Lorlatinib", drug_generation="3G", assay="Cell viability IC50",
        model=mdl + " EML4-ALK", target=t, ic50_nM=v,
        quote="the compound ALK G1202R/L1196M mutant conferred high-level resistance to lorlatinib (IC50 1,116 nM vs 37 or 18 nM with G1202R or L1196M); H3122 2,253 nM vs 46 nM")

# ---------------------------------------------------------------------------
paper("shaw16", paper="Resensitization to crizotinib by the lorlatinib ALK resistance mutation L1198F",
      first_author="Shaw", year=2016, pmid="26698910", pmc="PMC4773904",
      randomisation="Not applicable", blinding="Not reported", sample_size_calc="No", rigor_score=0)
for t, v in [("WT", 20), ("L1198F", 0.4), ("C1156Y/L1198F", 12), ("G1202R", 382), ("G1202R/L1198F", 31)]:
    add("shaw16", drug="Crizotinib", drug_generation="1G", assay="Cell viability IC50",
        model="Ba/F3 EML4-ALK", target=t, ic50_nM=v,
        quote="crizotinib inhibited ALK C1156Y-L1198F and wild-type ALK with similar potencies (IC50, 12 nM and 20 nM); L1198F IC50 0.4 nM; G1202R 382 nM; G1202R-L1198F 31 nM")

# ---------------------------------------------------------------------------
paper("friboulet14", paper="The ALK inhibitor ceritinib overcomes crizotinib resistance in non-small cell lung cancer",
      first_author="Friboulet", year=2014, pmid="24675041", pmc="PMC4068971",
      randomisation="Yes (randomised into groups of 5, 6 or 8 mice)", blinding="Not reported",
      n_per_group="5-8", sample_size_calc="No", rigor_score=1)
for mdl, cv, sv, fold in [("ALK enzymatic assay", 3, 0.15, 20), ("H2228", 107, 3.8, 28),
                          ("H3122", 245, 6.3, 39)]:
    add("friboulet14", drug="Ceritinib", drug_generation="2G", assay="GI50", model=mdl, target="WT",
        ic50_nM=sv, comparator_drug="Crizotinib", comparator_ic50_nM=cv, fold_vs_wt="",
        quote="Table 1: GI50 (nM) crizotinib vs ceritinib - enzymatic 3 vs 0.15 (%sx), H2228 107 vs 3.8, H3122 245 vs 6.3" % fold)

# ---------------------------------------------------------------------------
paper("gainor16", paper="Molecular mechanisms of resistance to first- and second-generation ALK inhibitors in ALK-rearranged lung cancer",
      first_author="Gainor", year=2016, pmid="27432227", pmc="PMC5050111",
      randomisation="Not applicable", blinding="Not reported", sample_size_calc="No", rigor_score=0)
add("gainor16", drug="Lorlatinib", drug_generation="3G", assay="ALK phosphorylation IC50",
    model="Ba/F3 EML4-ALK v1", target="G1202R", ic50_nM=49.9,
    quote="lorlatinib was the only ALK inhibitor to potently inhibit ALK phosphorylation across all single ALK secondary mutations, including ALK G1202R (IC50 49.9 nM)")

# ---------------------------------------------------------------------------
paper("sasaki11", paper="A novel ALK secondary mutation and EGFR signaling cause resistance to ALK kinase inhibitors",
      first_author="Sasaki", year=2011, pmid="21791641", pmc="PMC3278914",
      randomisation="Not reported", blinding="Not reported", sample_size_calc="No", rigor_score=0)
grid("sasaki11", "Cell viability IC50", "Ba/F3 and H3122 EML4-ALK", ["Crizotinib", "TAE684"],
     ["WT", "L1152R", "C1156Y", "L1196M", "F1174L"], {
         "WT": [68, 3], "L1152R": [853, 66], "C1156Y": [240, ""], "L1196M": [240, ""],
         "F1174L": [620, ""]},
     quote="Table: Ba/F3 EML4-ALK crizotinib 68+/-4 nM, L1152R 853+/-27; TAE684 3+/-1 vs 66+/-6; H3122 overexpression C1156Y 240, L1196M 240, F1174L 620 nM")

# ---------------------------------------------------------------------------
paper("heuckmann11", paper="ALK mutations conferring differential resistance to structurally diverse ALK inhibitors",
      first_author="Heuckmann", year=2011, pmid="21948233", pmc="PMC3382103",
      randomisation="Not applicable", blinding="Not reported", sample_size_calc="No", rigor_score=0)
for d, t, v in [("Crizotinib", "L1198P", 3396), ("TAE684", "L1198P", 624),
                ("Crizotinib", "D1203N", 3357), ("TAE684", "D1203N", 604)]:
    add("heuckmann11", drug=d, drug_generation=GEN.get(d, ""), assay="GI50",
        model="Ba/F3 EML4-ALK", target=t, ic50_nM=v,
        quote="GI50 3,396 nmol/L (PF02341066) and 624 nmol/L (TAE684) for the first mutation; D1203N induced resistance to PF02341066 (GI50 3,357) and TAE684 (GI50 604)")

# ---------------------------------------------------------------------------
paper("lovly11", paper="Insights into ALK-driven cancers revealed through development of novel ALK tyrosine kinase inhibitors",
      first_author="Lovly", year=2011, pmid="21613408", pmc="PMC3138877",
      randomisation="Yes (mice randomised at ~290 mm3)", blinding="Not reported",
      n_per_group="3 tumours/timepoint/group", sample_size_calc="No", rigor_score=1)
for d, v in [("Crizotinib", 180), ("X-376", 77), ("X-396 (ensartinib)", 15)]:
    add("lovly11", drug=d, drug_generation=GEN.get(d, ""), assay="Cell growth IC50",
        model="H3122 (EML4-ALK v1)", target="WT", ic50_nM=v,
        quote="In H3122 lung cancer cells harboring EML4-ALK E13;A20 (variant 1), X-376 and X-396 were 3-fold and 10-fold more potent, respectively, than PF-1066 (IC50: PF-1066 180nM, X-376 77nM, X-396 15nM)")

# ---------------------------------------------------------------------------
paper("yang23iru", paper="Iruplinalkib (WX-0593), a novel ALK/ROS1 inhibitor, overcomes crizotinib resistance in preclinical models",
      first_author="Yang", year=2023, pmid="37036582", pmc="PMC10140010",
      randomisation="Not reported", blinding="Not reported", sample_size_calc="No", rigor_score=0)
add("yang23iru", drug="Iruplinalkib", drug_generation="2G", assay="Kinase autophosphorylation IC50",
    model="Recombinant ALK", target="WT, L1196M, C1156Y", ic50_nM="5.38-16.74",
    quote="iruplinalkib inhibited the total tyrosine autophosphorylation of ALKWT, ALKL1196M, ALKC1156Y and EGFRL858R/T790M mutant with IC50 values in the range of 5.38-16.74 nM")
add("yang23iru", drug="Iruplinalkib", drug_generation="2G", assay="Cell growth IC50",
    model="Karpas 299 / Ba/F3 EML4-ALK", target="WT", ic50_nM="4-9",
    comparator_drug="Brigatinib", comparator_ic50_nM="4-9",
    quote="In models harboring WT ALK fusion proteins, iruplinalkib exhibited similar cell growth inhibitory potency compared with brigatinib (IC50, 4-9 nM)")
add("yang23iru", drug="Iruplinalkib", drug_generation="2G", assay="Cell growth IC50",
    model="Crizotinib-resistant lines", target="Crizotinib-resistant", ic50_nM="9.5 and 9",
    comparator_drug="Brigatinib", comparator_ic50_nM="19.5 and 14",
    quote="Cell growth IC50 values for iruplinalkib were 9.5 and 9 nM, compared with 19.5 and 14 nM, respectively, for brigatinib")

# ---------------------------------------------------------------------------
paper("ando23", paper="Efficacy of gilteritinib in comparison with alectinib for the treatment of ALK-rearranged non-small cell lung cancer",
      first_author="Ando", year=2023, pmid="37715310", pmc="PMC10637052",
      randomisation="Not reported", blinding="Not reported", sample_size_calc="No", rigor_score=0)
grid("ando23", "Cell viability IC50", "ALK-rearranged NSCLC cell lines",
     ["Gilteritinib", "Alectinib"], ["H3122", "H2228", "ABC-11", "ABC-19"], {
         "H3122": [0.8, 12], "H2228": [45, 235], "ABC-11": [5.4, 109], "ABC-19": [7.8, 74]},
     quote="gilteritinib consistently surpassed alectinib in potency ... (IC50: 0.8, 45, 5.4, and 7.8 nmol/L) compared to alectinib (12, 235, 109, 74 nmol/L)")

# ---------------------------------------------------------------------------
# Blood-brain barrier / efflux studies
paper("bbb", paper="Blood-brain barrier efflux studies (multiple papers)", first_author="various",
      year="", pmid="", pmc="", randomisation="Not applicable", blinding="Not reported",
      sample_size_calc="No", rigor_score=0)
for d, gen, fold, pm, au, yr, q in [
    ("Ceritinib", "2G", ">38-fold higher brain concentration in Abcb1a/1b-/- mice", "26361725", "Kort", 2015,
     "the brain concentrations were greatly increased (>38-fold) in Abcb1a/1b(-/-) mice at 3 and 24h after oral administration of 20mg/kg ceritinib"),
    ("Lorlatinib", "3G", "4-fold increase in brain accumulation in Abcb1a/1b-/- mice", "29744867", "Li", 2018,
     "brain accumulation was fourfold increased in Abcb1a/1b-/- and Abcb1a/1b;Abcg2-/- mice, but not in single Abcg2-/- mice"),
    ("Repotrectinib", "Multi-target", "Brain-to-plasma ratio 0.15 in WT; 4.1-fold up in Abcb1a/1b-/-, 14.2-fold in double KO",
     "34834176", "Li", 2021,
     "Wild-type mice showed a relatively low brain-to-plasma ratio (0.15), which was substantially increased by 4.1-fold in Abcb1a/1b-/- mice and 14.2-fold in combination Abcb1a/1b;Abcg2-/- mice"),
    ("Zotizalkib", "4G", "ABCB1 markedly restricts brain accumulation; reversed by elacridar", "39312722", "Rijmers", 2024,
     "ABCB1 markedly restricts the brain accumulation of zotizalkib. ABCB1-mediated efflux of zotizalkib was completely inhibited by elacridar"),
    ("Alectinib", "2G", "High brain-to-plasma ratio in rats; not a P-glycoprotein substrate", "25205428", "Kodama", 2014,
     "alectinib showed a high brain-to-plasma ratio, and in an in vitro drug permeability study using Caco-2 cells, alectinib was not transported by P-glycoprotein efflux transporter"),
    ("Ensartinib", "2G", "ABCB1 and ABCG2 inhibitor; P-gp confers 3-6-fold resistance in vitro", "35565470", "Wu", 2022,
     "the IC50 values of ensartinib for P-gp-overexpressing cancer cell lines were significantly higher than in the respective drug-sensitive parental cells (e.g. KB-V1 5.86 vs KB-3-1 0.92 uM)")]:
    add("bbb", drug=d, drug_generation=gen, assay="CNS penetration / efflux-transporter study",
        model="Transporter-knockout mice or transfected cells", target="CNS penetration",
        kp_uu=fold, pmid=pm, first_author=au, year=yr, in_vivo_model="Mouse knockout model", quote=q)

# ---------------------------------------------------------------------------
# Foundational papers, values not in the open-access text we could read
paper("queued", paper="Foundational papers queued for PDF extraction", first_author="various",
      year="", randomisation="", blinding="", sample_size_calc="", rigor_score="")
for au, yr, pm, ttl, note in [
    ("Soda", 2007, "17625570", "Identification of the transforming EML4-ALK fusion gene in NSCLC (Nature)",
     "Discovery paper. No inhibitor potency values; records the 6.7% (5/75) prevalence figure."),
    ("Galkin", 2007, "17185414", "Identification of NVP-TAE684 (PNAS)",
     "TAE684 blocked ALK-dependent cell lines with IC50 between 2 and 10 nM (abstract)."),
    ("Christensen", 2007, "18089725", "Cytoreductive antitumor activity of PF-2341066 (Mol Cancer Ther)",
     "Apoptosis IC50 25-50 nmol/L in Karpas299; complete regression at 100 mg/kg/d. Full IC50 table needs the PDF."),
    ("Sakamoto", 2011, "21575866", "CH5424802, a selective ALK inhibitor (Cancer Cell)",
     "Alectinib discovery paper; WT and L1196M IC50 values need the PDF."),
    ("Marsilje", 2013, "23742252", "Synthesis and in vivo efficacy of LDK378 (J Med Chem)",
     "Ceritinib medicinal-chemistry paper; enzymatic and cell IC50 need the PDF."),
    ("Johnson", 2014, "24819116", "Discovery of PF-06463922 / lorlatinib (J Med Chem)",
     "Lorlatinib discovery paper; full mutant IC50 panel needs the PDF."),
    ("Zhang", 2016, "27780853", "Brigatinib overcomes resistance to 1G and 2G inhibitors (Clin Cancer Res)",
     "Brigatinib inhibited native ALK (IC50 10 nmol/L), 12-fold more potent than crizotinib; 17 secondary mutants tested - table needs the PDF."),
    ("Huang", 2016, "27144831", "Discovery of brigatinib (J Med Chem)",
     "Brigatinib medicinal-chemistry paper; IC50 table needs the PDF."),
    ("Ardini", 2016, "26939704", "Entrectinib, a pan-TRK, ROS1 and ALK inhibitor (Mol Cancer Ther)",
     "Potency and TRK selectivity values need the PDF - relevant to the TRK-toxicity thread."),
    ("Mori", 2014, "24419060", "ASP3026 induces tumour regression (Mol Cancer Ther)",
     "Tumour concentrations >10-fold plasma; TGI values need the PDF."),
    ("Katayama", 2011, "21502504", "Therapeutic strategies to overcome crizotinib resistance (PNAS)",
     "First L1196M gatekeeper model; IC50 values need the figures."),
    ("Conery", 2026, "42717093", "TRI-611, a molecular glue degrader of ALK (Nature)",
     "NEWER THAN THE REVIEW. Degrader DC50 values and intracranial regression data need the PDF."),
    ("Shiba-Ishii", 2022, "35726063", "Analysis of lorlatinib analogs (Nat Cancer)",
     "LA7/LA9 IC50 values are in figures, not text; needs the PDF or source data.")]:
    add("queued", drug="(see paper)", assay="To be extracted", model="", target="",
        first_author=au, year=yr, pmid=pm, paper=ttl,
        verification="Needs_PDF_Verification", quote=note)

if __name__ == "__main__":
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    out = os.path.join(here, "data", "preclinical_studies.json")
    with io.open(out, "w", encoding="utf-8") as fh:
        json.dump(R, fh, indent=1, ensure_ascii=False)
    print(len(R), "preclinical rows ->", out)
