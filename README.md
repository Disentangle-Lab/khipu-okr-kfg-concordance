# OKR v2.1.0 vs. KFG: Cross-Repository Concordance & Schema Audit

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24619586.svg)](https://doi.org/10.5281/zenodo.24619586)

Maria Contreras ([Disentangle Lab](https://github.com/Disentangle-Lab)) · companion to [Khipu-ML](https://github.com/Disentangle-Lab/Khipu-ML), [khipu-intra-grammar](https://github.com/Disentangle-Lab/khipu-intra-grammar), [khipu-structural-graphs](https://github.com/Disentangle-Lab/khipu-structural-graphs), and [khipu-semantic-alignment](https://github.com/Disentangle-Lab/khipu-semantic-alignment)

Reproducible inter-database concordance audit comparing the **Open Khipu Repository (OKR v2.1.0, 619 khipus; DOI: `10.5281/zenodo.18025748`)** and the **Khipu Field Guide (KFG, 650 rows; public GitHub snapshot `khipufieldguide/data-science-khipu-article` @ commit `167b8df`, Jan 9, 2024)**, plus a December 2026 verification against Ashok Khosla's updated **711-khipu KFG staging `khipu_summary.csv`**.

> **Update (Dec 2026 — KFG Staging 711-Khipu Verification):** Ashok Khosla kindly shared the updated 711-row `khipu_summary.csv` from the current KFG staging build (`staging.khipufieldguide.com`). Verification (`src/audit_kfg_staging_711.py`, `results/table5_kfg_staging_711_comparison.csv`) confirms that the **`2,313`-cord silent subsidiary drop** and **3 duplicate `okr_name` collisions** documented below were **specific to the Jan 2024 `data-science-khipu-article` snapshot** and are **resolved in the current KFG build** (see Section "Update: Verification Against KFG Staging" below).

## Key Findings (Jan 2024 Public KFG Snapshot, `n = 611` exact 1-to-1 physical matches)

1. **Exact 1-to-1 Corpus Accounting:**
   - **OKR v2.1.0 (`619`)** = `611` matched (`593` by `OKR_NUM == okr_name` + `18` Dallas Museum of Art `QU01–QU18` matched by `INVESTIGATOR_NUM == original_name`) + `8` OKR-only.
   - **KFG (`650`)** = `611` matched + `3` duplicate `okr_name` collisions (`KH0227`, `KH0267`, `KH0350` under `khipu_id` `6000025–6000027`) + `36` KFG-only.
2. **Cord-Level Identity (`33,752` aligned pendant cords across `567` khipus):**
   - `TWIST` (both S/Z known, `n = 27,994`): **100.00%** exact agreement (`0` mismatches).
   - `ATTACHMENT` (both R/V known, `n = 23,027`): **100.00%** exact agreement (`0` mismatches).
   - `VALUE` (unknotted, `n = 10,705`): **98.91%**; clean decimal (`n = 17,933`): **93.66%** (`87.3%` of mismatches are implicit zero-tier vertical spacing shifts such as `45` vs `405`); non-clean decimal (`n = 5,114`): **3.77%**.
3. **Silent Subsidiary Drop in Jan 2024 KFG `khipu_summary.csv` *(resolved in current KFG staging build)*:**
   - In the Jan 2024 `data-science-khipu-article` snapshot (`167b8df`), `63 / 399` subsidiary-bearing khipus (`15.8%`) report `0` subsidiaries in `khipu_summary.csv`, silently dropping **`2,313 / 15,115` subsidiary cords (`15.3%`)**.
   - `62 / 63` affected khipus (`99.8%` of dropped cords) come from just two recent OKR catalogers: `julia` (`44/51`, `1,716` cords) and `jclindaniel` (`18/20`, `593` cords). In `52 / 63` cases, the subsidiaries remain intact inside `KFG_DB_Excel/*.xlsx` and `KFG_DB.SQL`, isolating a `khipu_summary.csv` aggregation bug that has since been fixed in the current KFG staging build.
4. **Schema Harmonization:**
   - Restricting OKR clusters to `cord_cluster.CLUSTER_LEVEL = 1` lifts exact cluster agreement from `31.3%` to **`94.9%`** (remaining `~5%` driven by KFG singleton imputation on unsegmented OKR khipus).
   - Switching from `COLOR_CD_1` to `FULL_COLOR` (`PCORD_FLAG != 1`) lifts exact unique-color agreement from `25.7%` to **`71.0%`** (`79.5%` cord-by-cord).
5. **Independent Cross-Repository Replication of Within-Khipu Grammar (`N_perm = 1,000`):**
   - **KFG H3a (Color tabular homology):** `n = 312`, median $\Delta = +0.0862$ (`70.8%` positive), $p = 3.84 \times 10^{-32}$ (museum-collapsed $p = 2.57 \times 10^{-9}$; OKR–KFG Spearman $r = 0.9830$).
   - **KFG H3b (Numeric tabular homology, KFG vertical values):** `n = 330`, median $\Delta = +0.4027$ (`83.3%` positive), $p = 3.05 \times 10^{-38}$ (museum-collapsed $p = 1.19 \times 10^{-9}$; OKR–KFG Spearman $r = 0.6887$).
   - **KFG H5c (Cross-group exact slot sums):** `first/last` $45$ vs. $22.85$ expected ($1.97\times$, aggregate $p = 0.0010$); `any-row` $57$ vs. $41.31$ ($1.38\times$, aggregate $p = 0.0090$).

## Update (December 2026): Verification Against KFG Staging (711 Khipus)

Re-running our OKR v2.1.0 (`619` khipus) specimen-level audit against Ashok Khosla's updated 711-row `khipu_summary.csv` (`src/audit_kfg_staging_711.py` → `results/table5_kfg_staging_711_comparison.csv`) shows:

- **Expanded 1-to-1 coverage & zero duplicates:** `617 / 619` OKR khipus match (`611` directly by `OKR_NUM == kfg_name` + `6` multi-part specimens via `aliases`), with `2` OKR-only (`KH0146`, `KH0483`), **`0` duplicate rows** (the 3 collisions from 2024 are fixed), and `94` KFG-only khipus (`KH0653–KH0702`, `CM009`, `KT002–KT005`, `RA001–RA010`, `RS001`, plus multi-part splits).
- **Subsidiary aggregation bug resolved:** Zero-subsidiary discrepancies drop from `63 / 399` khipus (`2,313` cords, `15.3%`) in Jan 2024 down to **`2 / 403` khipus (`6 / 15,317` cords, `0.04%`)**: `KH0491` (`UR255`, 4 level-2/3 cords in OKR) and `KH0525` (`UR287`, 2 level-2 cords in OKR). For example, `KH0498` (`UR262`) now matches OKR v2.1.0 exactly (`490` total cords = `138` pendants + `352` subsidiaries). Exact subsidiary-cord agreement increases from `84.0%` ($r = 0.7622$) to **`92.2%`** ($r = 0.9408$), and total-cord agreement from `85.3%` to **`89.1%`** ($r = 0.9582$).
- **Schema changes in the new summary CSV:**
  - `num_knots` now reports **knot-cluster counts** rather than individual knots (e.g., `KH0498`: `725` knot clusters vs. `1,808` individual knots in OKR; `KH0192`: `413` vs. `913`; `KH0468`: `480` vs. `1,057`), explaining why exact agreement against OKR's individual-knot count shifts from `81.0%` to `18.0%`.
  - `mean_cord_value` is now stored as a full floating-point value (raising exact float agreement from `4.3%` to `24.8%`).
  - Cord-level replication (Section 3, `H3a`/`H3b`/`H5c`) remains pinned to the Jan 2024 `KFG_DB_Excel` archive until cord-level Excel/SQL files for the 711-khipu release are publicly archived.

## Update (December 2026 — `v1.0.2`): Inter-Cataloger Color Agreement & Museum-Number Alias Registry

Motivated by **Milillo et al. (2023)** (*Heritage* 6(3): 2355–2378, `doi:10.3390/heritage6030124`) and **FitzPatrick (2025)** (BEARC), who warn against visual Ascher color-code flattening across catalogers and lingering historical museum-number errors, `src/audit_inter_cataloger_color_and_museum_aliases.py` adds two new concordance tables without altering frozen `v1.0.0` outputs:

1. **Inter-Cataloger vs. Intra-Cataloger Ascher Color Agreement (`results/table6_inter_cataloger_color_agreement.csv`):**
   - On the **same physical Berlin artifact** cataloged by both Ascher and Urton (`KH0121`/`AS107` ↔ `KH0473`/`UR237`, `VA 66834`, reversed, `n = 26` cords), exact `FULL_COLOR` and primary `COLOR_CD_1` agreement is **`0.0%`**, yet **color-family agreement is `88.5%`** and **OKR darkness-tier agreement within `±1` is `96.2%`** (driven purely by brown-hue notation shifts: `LB→AB` 7, `YB→AB` 7, `BS→MB` 4). On high-contrast duplicate `KH0140`/`AS125` ↔ `KH0483`/`UR247` (`VA 42610`, `n = 15`), exact agreement reaches **`100.0%`**.
   - Across the **Berlin Triptych** (`KH0192` [Ascher] vs. `KH0470`/`KH0469` [Urton]), exact primary-code match is `17.4–20.0%`, rising to **`86.7–94.6%`** on darkness `±1` (in Part 3, entire 21-cord columns shift systematically: `LB→RB` 21/21, `YB→AB` 21/21).
   - Even in **intra-cataloger Inkawasi matched pairs** (`UR255↔UR267A`, `UR256↔UR267B`, same cataloger `julia`), `AB↔W` boundary shifts keep exact primary-code match at `28.2–36.7%` while darkness `±1` reaches **`97.1–97.5%`**. Computational khipu color analyses should therefore pair exact Ascher codes with family/darkness-tier sensitivity checks.
2. **Systematic Museum-Number Discrepancy & Alias Registry (`results/table7_museum_number_discrepancies_and_aliases.csv`):**
   - Comparing `MUSEUM_NUM` across all `611` directly matched OKR v2.1.0 ↔ KFG staging specimens surfaces **`146` normalized discrepancies**: **`47` substantive inventory reassignments** (e.g., `KH0121`: `VA24370(B) → VA66834`; `KH0140`: `VA42670 → VA42610`; `KH0144`: `VA77098 → VA47098`; `KH0189`: `VA16145(A) → VA42560`; `KH0193`: `VA37859(A) → VA63043`), **`25` sub-lot letter changes** (e.g., `KH0469`: `VA63038(B) → VA63038(A)`), **`11` `unnumbered`/`None` resolutions** to concrete museum numbers, **`62` format/alias expansions**, and `1` KFG missing/unnumbered entry.

## Repository Structure

```text
src/
  master_concordance_611.py                          # End-to-end 1-to-1 audit (Jan 2024 KFG, n=611) & H3/H5c replication
  audit_kfg_staging_711.py                           # Specimen-level verification against KFG staging (711 rows)
  audit_inter_cataloger_color_and_museum_aliases.py  # Inter-cataloger color agreement & museum-number discrepancy registry
  make_figures.py                                    # Generates all 4 publication figures (300 DPI)
notebooks/
  01_okr_kfg_concordance.ipynb # Executed summary & verification notebook
results/
  table1_specimen_concordance_611.csv
  table2_subsidiary_drop_611.csv
  table3_cord_level_benchmark_611.csv
  table4_kfg_replication_h3_h5c_611.csv
  table5_kfg_staging_711_comparison.csv
  table6_inter_cataloger_color_agreement.csv
  table7_museum_number_discrepancies_and_aliases.csv
  master_matched_611.csv
  kfg_h3a_611.csv, kfg_h3b_611.csv, kfg_h5c_611.csv
figures/
  fig1_concordance_overview.png
  fig2_subsidiary_drop.png
  fig3_cord_level_benchmark.png
  fig4_kfg_replication_h3_h5c.png
```

## Reproduction

1. Download OKR v2.1.0 (`khipu.db`, DOI `10.5281/zenodo.18025748`) and clone KFG (`https://github.com/khipufieldguide/data-science-khipu-article.git`) into `data/kfg/`.
2. Install dependencies: `pip install -r requirements.txt`
3. Run the master audit and figure generator:
   ```bash
   python src/master_concordance_611.py
   python src/make_figures.py
   ```

## Citation & Author

- **Author:** Maria Contreras (Disentangle Lab · ORCID: [0009-0003-0749-4971](https://orcid.org/0009-0003-0749-4971))
- **Citation:** See [`CITATION.cff`](CITATION.cff) (Zenodo Concept DOI: [`10.5281/zenodo.24619586`](https://doi.org/10.5281/zenodo.24619586)).
