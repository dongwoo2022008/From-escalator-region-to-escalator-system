# Data

## Included (small derived tables)

| File | Description |
|---|---|
| `sgg_harmonize_map.csv` | Many-to-one correspondence from raw area codes to the constant 229-municipality geography (83 superseded/reorganised codes; Yeongi-gun 44730 dropped). |
| `role_assignment_229.csv` | Modal functional-role assignment and mean corrected membership for each of the 229 municipalities. |
| `schedules_229_periodmean_en.csv` | The 16-dimensional period-mean migration schedule for each municipality: `net_*` (net migration rate) and `turnover_*` (turnover rate) for eight age bands. This is the calibration input for the role space. |
| `pop_229.csv` | Resident-registration population by eight age bands for each municipality and year, 2008-2025 (KOSIS table DT_1B04006, single years of age summed to bands), on the constant 229-municipality geography; Sejong enters in 2012. Columns: `panel_code, year, age, population`; 4,118 region-years. Denominator of the migration schedules. |
| `TableA1_annual_totals.csv` | Annual inter-municipal movers, share aged 20-39, within-municipality moves, and region count (Appendix Table A1). |

## Not included (obtain from source)

- **Origin-destination register flows** by age band (Statistics Korea, Domestic Migration Statistics). The scripts read one JSON edge list per year and age band, named `flow-all__sgg__<year>__<age>__ALL.json`, each holding `{"data": [{"ori": <origin code>, "des": <destination code>, "flow": <persons>}, ...]}` with five-digit municipality codes; `<age>` is one of the eight Korean band labels listed in the scripts, or `ALL` for the all-age slice used by the pre-check. Processed into `panel_229_flows.csv` by `code/build_panel_229.py`.
- **Resident-registration population** by single year of age: KOSIS table `DT_1B04006` (orgId 101), retrieved through the KOSIS OpenAPI as a long table (`code, year, ageGroup, gender, pop`). Processed into `pop_229.csv` by `code/build_pop_229.py`; the result is included above.
- **Domestic Migration Statistics household microdata** (single year of age, about 140 million records, 2001-2025): available through the Microdata Integrated Service (MDIS) of Statistics Korea (https://mdis.kostat.go.kr) under application and access procedures; not redistributable. Processed into `mdis_age_<year>.csv` by `code/mdis_parse.py` (or `code/agg.awk`) and stacked into `mdis_age_panel.csv` by `code/build_mdis_panel.py`.

## Notes

- All region codes follow the constant 229-municipality roster; transition-year records are aggregated rather than truncated, preserving annual flow totals.
- Two resident-registration coverage changes (2010, 2015) shift national denominators by +1.5% and +0.4%.
- `role_assignment_229.csv` identifies municipalities by code and gives the province in short romanized form (e.g., Gyeongbuk, Jeonnam); it has no municipality-name column.
