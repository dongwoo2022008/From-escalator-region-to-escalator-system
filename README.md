# From escalator region to escalator system

Reproducibility package for the paper **"From escalator region to escalator system: the life-course division of labour in South Korea's internal migration, 2006–2025."**

The study measures a system of six *functional roles* from age-specific migration schedules for 229 South Korean municipalities (2006–2025), validates their longitudinal content with a diagonal cohort design on household register microdata, and tracks the reassignment of regions across a fixed role space over time.

---

## What this repository contains

```
reproduce.py              Orchestrator: runs the pipeline end-to-end with assertions
requirements.txt          Python dependencies
code/                     Analysis scripts (measurement, validation, inference)
data/                     Small derived tables + data-availability note
```

### Pipeline stages (and the code that runs them)

| Stage | Script | Output |
|---|---|---|
| **0. Pre-check reproduction** | `code/reproduce_precheck.py` | `precheck_repro.csv` (ALL-slice = Σ age-band integrity check) |
| **1A. Spatial harmonisation** | `code/build_panel_229.py` | `sgg_harmonize_map.csv`, `panel_229_flows.csv` (83 codes → constant 229 geography; flow totals preserved) |
| **1B. Population denominators** | `code/build_pop_229.py` | `pop_229.csv` (single-age KOSIS population → 8 age bands) |
| **1C. MDIS single-age panel** | `code/mdis_parse.py`, `code/agg.awk` | `mdis_age_panel.csv` (per-year in/out by single year of age) |
| **2. Measurement (roles)** | `code/gmm_pipeline.py` | `memberships.csv`, `gmm_model.npz` (16-vector schedules → GMM role space, calibrated once) |
| **2b. W-corrected scoring** | `code/membership_scoring_W.py` | `memberships_corrected.csv` (Eq. 3: posteriors under Σ_k + W, where W = diagonal within-region inter-annual variance; reproduces Appendix A5 statistics by assertion) |
| **3. Longitudinal validation** | `code/cohort_validation.py`, `code/cohort_micro_boot.py` | diagonal-minus-placebo Δ(a,k) with cluster-bootstrap CIs |
| **4. Reconfiguration inference** | `code/f4_permutation.py` | transition matrix, within-region permutation test, BH-FDR |

Fixed decisions encoded in the code: self-loops excluded on the 229 geography (D1); window 2006–2025 (D2); 16-vector = [net rate, turnover rate] × 8 age bands (D6′); GMM calibrated **once** on 229 period-mean profiles with diagonal covariances, K fixed by a stability protocol (D7); modal role = argmax of window-averaged corrected membership (D8). Seed = `20260716` throughout.

---

## How to reproduce

```bash
pip install -r requirements.txt

# Self-test the measurement instrument (synthetic recovery, no data needed)
python code/gmm_pipeline.py --selftest

# Full pipeline (requires raw register/microdata — see data/README.md)
python reproduce.py
```

`reproduce.py` runs each stage in order and asserts the published headline figures (229 regions; 105/228 regions changed modal role; permutation p < 0.001; 11/19 FDR-significant transitions all descending; cohort Δ significantly negative at arrival ages 23–30). Stage 2b additionally asserts the membership-uncertainty statistics of Appendix A5 (mean maximum membership 0.76; 47% of regions ≥ 0.80; 51 boundary regions < 0.60).

---

## Data availability

The **aggregated origin–destination flow tables** and **resident-registration population counts** are publicly available from Statistics Korea (KOSIS, https://kosis.kr). The **household-level microdata of the Domestic Migration Statistics** are available through the Microdata Integrated Service (MDIS) of Statistics Korea under its application and access procedures; they cannot be redistributed here. Small derived tables sufficient to inspect the role structure are included in `data/`. See `data/README.md` for provenance and the exact source series.

---

## Citation

If you use this code or the derived role classification, please cite the paper (full reference to be added on acceptance).

## Licence

Code released under the MIT Licence (see `LICENSE`).
