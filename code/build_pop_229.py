"""
Stage 1B: population denominators -> pop_229.csv.

Source: Statistics Korea, KOSIS table DT_1B04006 (orgId 101), resident-registration
population by municipality and single year of age, retrieved through the KOSIS OpenAPI
(https://kosis.kr/openapi/Param/statisticsParameterData.do) as a long table.

Input: one or more CSV files with columns  code, year, ageGroup, gender, pop
  ageGroup is either a single year of age (integer) or one of the eight band labels
  used in the flow files; the total row ("전체") is ignored. gender "전체" = both sexes.
Output: pop_229.csv (panel_code, year, age, population) on the constant 229 geography.

Usage: python build_pop_229.py <kosis_long_1.csv> [<kosis_long_2.csv> ...]
"""
import csv, sys, os
from collections import defaultdict

AGES = ["10세이하","10대","20대","30대","40대","50대","60대","70대이상"]   # <=9, 10s, ..., 70+
ALL = "전체"
HERE = os.path.dirname(os.path.abspath(__file__))

def band(a):
    if a in AGES: return a
    n = int(a)
    return AGES[0] if n < 10 else AGES[7] if n >= 70 else AGES[n // 10]

M = {}; ROSTER = set()
for r in csv.DictReader(open(os.path.join(HERE, "..", "data", "sgg_harmonize_map.csv"), encoding="utf-8-sig")):
    if r["panel_code"]: M[int(r["raw_code"])] = int(r["panel_code"])
for r in csv.DictReader(open(os.path.join(HERE, "..", "data", "role_assignment_229.csv"), encoding="utf-8-sig")):
    ROSTER.add(int(r["panel_code"]))
assert len(ROSTER) == 229

pop = defaultdict(int)
for path in sys.argv[1:]:
    for r in csv.DictReader(open(path, encoding="utf-8-sig")):
        if r["gender"] != ALL or r["ageGroup"] == ALL: continue
        raw = int(r["code"])
        if raw == 44730: continue                      # Yeongi-gun, predecessor county of Sejong
        code = M.get(raw, raw); year = int(r["year"])
        if code not in ROSTER: continue
        if code == 36110 and year < 2012: continue     # Sejong enters in 2012
        pop[(code, year, band(r["ageGroup"]))] += int(float(r["pop"]))
assert pop, "no input rows - pass the KOSIS long table(s) as arguments"

years = sorted({y for _, y, _ in pop})
cells = {(c, y) for c, y, _ in pop}
assert {c for c, _ in cells} == ROSTER, sorted(ROSTER - {c for c, _ in cells})
for c in ROSTER:
    want = [y for y in years if not (c == 36110 and y < 2012)]
    assert all((c, y) in cells for y in want), (c, [y for y in want if (c, y) not in cells])
assert all((c, y, a) in pop and pop[(c, y, a)] > 0 for c, y in cells for a in AGES)
with open("pop_229.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f); w.writerow(["panel_code", "year", "age", "population"])
    for c, y in sorted(cells):
        for a in AGES: w.writerow([c, y, a, pop[(c, y, a)]])
print(f"wrote pop_229.csv: {len(cells):,} region-years, {years[0]}-{years[-1]}, 229 municipalities (Sejong from 2012)")
