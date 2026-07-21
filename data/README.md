# Data

## Included (small derived tables)

| File | Description |
|---|---|
| `sgg_harmonize_map.csv` | Many-to-one correspondence from raw area codes to the constant 229-municipality geography (83 superseded/reorganised codes; Yeongi-gun 44730 dropped, decision D4). |
| `role_assignment_229.csv` | Modal functional-role assignment and mean corrected membership for each of the 229 municipalities. |
| `schedules_229_periodmean_en.csv` | The 16-dimensional period-mean migration schedule for each municipality: `net_*` (net migration rate) and `turnover_*` (turnover rate) for eight age bands. This is the calibration input for the role space. |
| `TableA1_annual_totals.csv` | Annual inter-municipal movers, share aged 20-39, within-municipality moves, and region count (Appendix Table A1). |

## Not included (obtain from source)

- **Origin-destination register flows** and **resident-registration population** by age: publicly available from Statistics Korea, KOSIS (https://kosis.kr). Processed into `panel_229_flows.csv` and `pop_229.csv` by `code/build_panel_229.py` and `code/build_pop_229.py`.
- **Domestic Migration Statistics household microdata** (single year of age, ~140 million records, 2001-2025): available through the Microdata Integrated Service (MDIS) of Statistics Korea (https://mdis.kostat.go.kr) under application and access procedures; not redistributable. Processed into `mdis_age_panel.csv` by `code/mdis_parse.py` / `code/agg.awk`.

## Notes

- All region codes follow the constant 229-municipality roster; transition-year records are aggregated rather than truncated, preserving annual flow totals.
- Two resident-registration coverage changes (2010, 2015) shift national denominators by +1.5% and +0.4% and are noted where material.
- Region names are romanised (Revised Romanisation); the province field uses short forms (e.g., Gyeongbuk, Jeonnam).
