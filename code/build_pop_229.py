"""
Stage 1B: KOSIS single-age municipal population (five split files) -> pop_229.csv.
Assertions: duplicate-year agreement across files; per-region age sum == total row;
national total (with Yeongi-gun adjustment); full 229 coverage (only Sejong 2008-11
may be missing). Age-band labels and administrative names follow the Korean source.
"""
import re, csv
from collections import defaultdict

def cells(r):
    return [re.sub(r"<[^>]+>","",c) for c in re.findall(r"<Cell[^>]*>(.*?)</Cell>", r, re.S)]

SIDOS = {"서울특별시","부산광역시","대구광역시","인천광역시","광주광역시","대전광역시","울산광역시",
         "세종특별자치시","경기도","강원특별자치도","충청북도","충청남도","전북특별자치도",
         "전라남도","경상북도","경상남도","제주특별자치도"}
data = defaultdict(dict)   # (sido, region, age) -> {year: pop}
overlap_bad = 0
for t in ["151442","151559","151649","151758","151839"]:
    txt = open(f"kr_{t}.xml", encoding="utf-8").read()
    rows = re.findall(r"<Row[^>]*>(.*?)</Row>", txt, re.S)
    hdr = [h.strip() for h in cells(rows[1])]
    ycols = {j: int(m.group(1)) for j, h in enumerate(hdr) if (m := re.match(r"(\d{4}) 년", h))}
    cur_sido, cur_reg = None, None
    for r in rows[2:]:
        c = cells(r)
        if len(c) < 6: continue
        name = c[0].strip()
        if name:
            if name == "전국": cur_sido, cur_reg = "전국", "전국"
            elif name in SIDOS: cur_sido, cur_reg = name, name
            else:
                if cur_sido in (None, "전국"): cur_sido = "서울특별시"
                cur_reg = name
        age = c[1].strip()
        key = (cur_sido, cur_reg, age)
        for j, yr in ycols.items():
            v = c[j].strip() if j < len(c) else ""
            if v and v not in ("-", "X"):
                iv = int(float(v))
                if yr in data[key] and data[key][yr] != iv: overlap_bad += 1
                data[key][yr] = iv
assert overlap_bad == 0, f"duplicate-year mismatch: {overlap_bad}"
YEARS = sorted({y for s in data.values() for y in s})
print(f"parsed: years {YEARS[0]}-{YEARS[-1]}, duplicate years all agree")

def band(age):
    if age == "계": return None   # 'total' row
    if age.startswith("100"): return "70대이상"
    a = int(re.match(r"(\d+)", age).group(1))
    if a < 10: return "10세이하"
    if a >= 70: return "70대이상"
    return f"{a//10*10}대"

MASTER = {}
for line in open("roster_named.csv", encoding="utf-8"):
    sido, name, code = line.strip().split(",")
    MASTER[(sido, name)] = int(code)
# Special-case mappings (consolidations, renames).
SPECIAL = {
    ("인천광역시","남구"): 28177, ("경기도","여주군"): 41670, ("충청남도","당진군"): 44270,
    ("경상남도","창원시(통합)"): 48110, ("경상남도","마산시"): 48110, ("경상남도","진해시"): 48110,
    ("경상남도","창원시"): 48110,
    ("대구광역시","군위군"): 27720, ("경상북도","군위군"): 27720,
    ("세종특별자치시","세종특별자치시"): 36110, ("충청북도","청원군"): 43110,
}
# District names to exclude (sub-city administrative units aggregated into their city).
EXCLUDE = {"장안구","권선구","팔달구","영통구","수정구","중원구","분당구","만안구","동안구",
 "원미구","소사구","오정구","상록구","단원구","덕양구","일산동구","일산서구",
 "처인구","기흥구","수지구","상당구","서원구","흥덕구","청원구","동남구","서북구",
 "완산구","덕진구","의창구","성산구","마산합포구","마산회원구","진해구","북부출장소"}

pop = defaultdict(lambda: defaultdict(int))
gye = defaultdict(int)   # (code, year) -> total row (validation)
unmapped = set()
for (sido, reg, age), series in data.items():
    if reg == "전국" or (reg == sido and sido != "세종특별자치시"): continue
    if reg.endswith("출장소") or reg in EXCLUDE: continue
    if sido == "경상북도" and reg in ("남구","북구"): continue
    if reg == "연기군": continue   # D4
    code = SPECIAL.get((sido, reg)) or MASTER.get((sido, reg))
    if code is None: unmapped.add(f"{sido} {reg}"); continue
    b = band(age)
    for yr, v in series.items():
        if b is None: gye[(code, yr)] += v
        else: pop[(code, yr)][b] += v
assert not unmapped, f"unmapped: {sorted(unmapped)}"
bad = [(c,y) for (c,y),d in pop.items() if abs(sum(d.values())-gye[(c,y)])>2]
assert not bad, f"age sum != total: {bad[:5]}"
for yr in YEARS:
    nat = data[("전국","전국","계")].get(yr)
    tot = sum(gye[(c,y)] for (c,y) in gye if y==yr)
    yg = data.get(("충청남도","연기군","계"),{}).get(yr,0)
    assert nat and abs(nat-tot-yg)<=5, f"{yr}: national {nat:,} vs sum {tot+yg:,}"
cov = defaultdict(set)
for (c,y) in pop: cov[c].add(y)
hole = {c: sorted(set(YEARS)-ys) for c,ys in cov.items() if set(YEARS)-ys and not (c==36110 and max(set(YEARS)-ys)<=2011)}
assert len(cov)==229 and not hole, f"coverage: {len(cov)}, {hole}"
print("4 assertions passed: duplicate-agreement, age-sum, national-total, 229-coverage")

AGES8 = ["10세이하","10대","20대","30대","40대","50대","60대","70대이상"]
with open("pop_229.csv","w",newline="",encoding="utf-8-sig") as f:
    w = csv.writer(f); w.writerow(["panel_code","year","age","population"])
    for (c, y) in sorted(pop):
        for a in AGES8: w.writerow([c, y, a, pop[(c,y)][a]])
print("wrote pop_229.csv")
