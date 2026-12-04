# From escalator region to escalator system

Reproducibility package for the paper **"From Escalator Region to Escalator System: The Life-Course Division of Labor in South Korea's Internal Migration, 2006–2025."**

The study measures a system of six *functional roles* from age-specific migration schedules for 229 South Korean municipalities (2006–2025), validates their longitudinal content with a diagonal cohort design on household-level microdata of the Domestic Migration Statistics, measures the age-specific flows that connect the roles, and tracks the reassignment of regions across a fixed role space over time.

---

## What this repository contains

```
reproduce.py              Runs the stages in fixed order; skips a stage whose inputs are absent
requirements.txt          Python dependencies
code/                     Data construction, measurement, validation, inference
code/supplementary/       Flows between roles, absolute and relative criteria, robustness checks, figures
data/                     Small derived tables, population denominators, data-availability note
```

### Pipeline stages

| Stage | Script | Output |
|---|---|---|
| **0. Pre-check** | `code/reproduce_precheck.py` | `precheck_repro.csv` (all-age slice equals the sum of the eight age-band slices) |
| **1A. Spatial harmonization** | `code/build_panel_229.py` | `sgg_harmonize_map.csv`, `panel_229_flows.csv` (83 codes → constant 229 geography; flow totals preserved) |
| **1B. Population denominators** | `code/build_pop_229.py` | `pop_229.csv` (KOSIS DT_1B04006, single years of age → 8 age bands); the output is provided in `data/` |
| **1C. MDIS single-age panel** | `code/mdis_parse.py` (or `code/agg.awk`), `code/build_mdis_panel.py` | `mdis_age_<year>.csv` → `mdis_age_panel.csv` (in- and out-moves by single year of age) |
| **2. Measurement (roles)** | `code/gmm_pipeline.py` | `memberships.csv`, `gmm_model.npz` (16-vector schedules → role space, calibrated once) |
| **2b. W-corrected scoring** | `code/membership_scoring_W.py` | `memberships_corrected.csv` (equation 3; asserts 4,118 region-years and the Appendix A4 statistics) |
| **3. Longitudinal validation** | `code/cohort_validation.py`, `code/cohort_micro_boot.py` | aggregate benchmark; diagonal-minus-placebo Δ(a,k) with cluster-bootstrap intervals (default: ages 25 and 28; `--grid`: ages 20–40 at k = 5; `--surface`: ages 20–40 × k = 1–15) |
| **4. Reconfiguration inference** | `code/f4_permutation.py` | transition matrix, within-region permutation test, BH-FDR on `memberships_corrected.csv` (asserts 105/228, +43, 11/19) |
| **5. Flows between roles** | `code/supplementary/s1_build.py` – `s4_marg.py`, `s6_fig.py`, `s7_tables.py` | role × role age-specific flows, net flows and migration efficiency, label-permutation tests (unrestricted and within province), comparison with marginal-implied flows, Figure 3 |
| **6. Absolute and relative criteria** | `code/supplementary/s5_relative.py`, `s8_fig_seoul.py`, `s9_fig_trajectories.py` | reconfiguration re-scored in the fixed role space after removing the national change in mobility; Figures A7 and A8.1 |
| **7. Robustness** | `code/supplementary/r1_robustness.py` | alternative features and algorithms, sub-period recalibration, alternative denominators (Appendix A2); information criteria, component sizes and bootstrap stability (Appendix A3, Figure A3); connectivity-based partition (Appendix A4) |

Fixed settings in the code: within-municipality moves are excluded on the 229 geography; flows cover 2006–2025, while rates and memberships cover 2008–2025 because the population denominators begin in 2008 (4,118 region-years, Sejong from 2012); a schedule is the 16-vector of net rate and turnover rate for 8 age bands; the mixture is calibrated **once** on the 229 period-mean schedules with diagonal covariances and six components; the modal role is the role with the highest window-averaged corrected membership. Seed = `20260716` throughout.

Stages 1C and 3 (microdata) need the restricted MDIS files and were not rerun for this release; `cohort_micro_boot.py --grid` and `--surface` were checked for execution on synthetic input only.

---

## How to reproduce

```bash
pip install -r requirements.txt

# Self-test of the measurement instrument (synthetic recovery, no data needed)
python reproduce.py --selftest

# Everything the available inputs allow (see data/README.md for the inputs)
mkdir work && cd work
ln -s /path/to/od_json od_json        # flow-all__sgg__<year>__<age>__ALL.json
python ../reproduce.py
```

`reproduce.py` runs the stages in order, skips a stage whose inputs are missing, and stops at the first failure. The checks sit in the stage scripts: `build_panel_229.py` asserts node counts and the preservation of annual flow totals; `build_pop_229.py` asserts coverage of the 229 municipalities; `gmm_pipeline.py` and `membership_scoring_W.py` assert the 4,118 region-year observations, and the latter the membership-uncertainty statistics of Appendix A4 (mean maximum membership 0.76; 47% of regions ≥ 0.80; 51 boundary regions < 0.60); `f4_permutation.py` asserts the transition counts of Table 3 and Figure 5. `code/supplementary/s1_build.py` prints the comparison of the rebuilt annual totals and period-mean schedules with `data/TableA1_annual_totals.csv` and `data/schedules_229_periodmean_en.csv`.

---

## Data availability

The **aggregated origin–destination flow tables** and **resident-registration population counts** are publicly available from Statistics Korea (KOSIS, https://kosis.kr); the population denominators used in the paper are included as `data/pop_229.csv`. The **household-level microdata of the Domestic Migration Statistics** are available through the Microdata Integrated Service (MDIS) of Statistics Korea under its application and access procedures; they cannot be redistributed here. Small derived tables sufficient to inspect the role structure are included in `data/`. See `data/README.md` for the source tables and file formats.

---

## Citation

If you use this code or the derived role classification, please cite the paper (full reference to be added on acceptance).

## Licence

Code released under the MIT Licence (see `LICENSE`).
