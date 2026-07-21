"""
Stage 1A: administrative-boundary harmonisation + 229-region panel construction.
- Mapping: raw_code -> panel_code (many-to-one relabelling, no flow loss; exception:
  Yeongi-gun 44730 dropped, decision D4).
- Output: sgg_harmonize_map.csv, panel_229_flows.csv
- Assertions: (1) nodes = 228 (2006-11) / 229 (2012-); (2) flow totals preserved
  (with the dropped Yeongi-gun flow reported separately); (3) zero unmapped codes.
"""
import json, csv, os, sys

D = sys.argv[1] if len(sys.argv) > 1 else "."
# Age-band labels as they appear in the source JSON filenames (Korean).
AGES = ["10세이하","10대","20대","30대","40대","50대","60대","70대이상"]
YEARS = list(range(2006, 2026))
DROP = {44730}

ROSTER = set(map(int, """
11110 11140 11170 11200 11215 11230 11260 11290 11305 11320 11350 11380 11410 11440 11470 11500 11530 11545 11560 11590 11620 11650 11680 11710 11740
26110 26140 26170 26200 26230 26260 26290 26320 26350 26380 26410 26440 26470 26500 26530 26710
27110 27140 27170 27200 27230 27260 27290 27710 27720
28110 28140 28177 28185 28200 28237 28245 28260 28710 28720
29110 29140 29155 29170 29200
30110 30140 30170 30200 30230
31110 31140 31170 31200 31710
36110
41110 41130 41150 41170 41190 41210 41220 41250 41270 41280 41290 41310 41360 41370 41390 41410 41430 41450 41460 41480 41500 41550 41570 41590 41610 41630 41650 41670 41800 41820 41830
43110 43130 43150 43720 43730 43740 43745 43750 43760 43770 43800
44130 44150 44180 44200 44210 44230 44250 44270 44710 44760 44770 44790 44800 44810 44825
46110 46130 46150 46170 46230 46710 46720 46730 46770 46780 46790 46800 46810 46820 46830 46840 46860 46870 46880 46890 46900 46910
47110 47130 47150 47170 47190 47210 47230 47250 47280 47290 47730 47750 47760 47770 47820 47830 47840 47850 47900 47920 47930 47940
48110 48170 48220 48240 48250 48270 48310 48330 48720 48730 48740 48820 48840 48850 48860 48870 48880 48890
50110 50130
51110 51130 51150 51170 51190 51210 51230 51720 51730 51750 51760 51770 51780 51790 51800 51810 51820 51830
52110 52130 52140 52180 52190 52210 52710 52720 52730 52740 52750 52770 52790 52800
""".split()))
assert len(ROSTER) == 229

M = {}
def add(dst, *srcs):
    for s in srcs: M[s] = dst
add(41110, 41111,41113,41115,41117)
add(41130, 41131,41133,41135)
add(41170, 41171,41173)
add(41190, 41192,41194,41195,41196,41197,41199)
add(41270, 41271,41273)
add(41280, 41281,41285,41287)
add(41460, 41461,41463,41465)
add(43110, 43111,43112,43113,43114, 43710)
add(44130, 44131,44133)
add(47110, 47111,47113)
add(52110, 52111,52113, 45111,45113)
add(48110, 48160,48190, 48121,48123,48125,48127,48129)
add(44270, 44830)
add(41670, 41730)
add(28177, 28170)
add(27720, 47720)
for sfx in [110,130,150,170,190,210,230,720,730,750,760,770,780,790,800,810,820,830]:
    add(51000+sfx, 42000+sfx)
for sfx in [130,140,180,190,210,710,720,730,740,750,770,790,800]:
    add(52000+sfx, 45000+sfx)
add(50110, 49110, 49710)
add(50130, 49130, 49720)

non_id = {k for k in M if k != M[k]}
print(f"non-identity mappings {len(non_id)} + dropped {len(DROP)} = {len(non_id)+len(DROP)} (expected 83)")
assert len(non_id) + len(DROP) == 83
assert all(v in ROSTER for v in M.values())

rows, report = [], []
for yr in YEARS:
    raw_tot = mapped_tot = drop_tot = 0
    nodes, unmapped = set(), set()
    for a in AGES:
        data = json.load(open(os.path.join(D, f"flow-all__sgg__{yr}__{a}__ALL.json"), encoding="utf-8"))["data"]
        agg = {}
        for e in data:
            o, d, fl = e["ori"], e["des"], e["flow"]
            raw_tot += fl
            if o in DROP or d in DROP:
                drop_tot += fl; continue
            po, pd = M.get(o, o), M.get(d, d)
            for c in (po, pd):
                if c not in ROSTER: unmapped.add(c)
            mapped_tot += fl
            if po == pd:
                agg.setdefault(po, [0,0,0])[2] += fl
            else:
                agg.setdefault(pd, [0,0,0])[0] += fl
                agg.setdefault(po, [0,0,0])[1] += fl
        for c, (i, o_, s) in agg.items():
            rows.append((c, yr, a, i, o_, s)); nodes.add(c)
    assert not unmapped, f"{yr} unmapped: {sorted(unmapped)}"
    assert raw_tot == mapped_tot + drop_tot, f"{yr} flow preservation failed"
    expect = 228 if yr < 2012 else 229
    report.append((yr, len(nodes), expect, len(nodes)==expect, raw_tot, drop_tot))

print(f"\n{'year':<6}{'nodes':>6}{'exp':>5}{'ok':>6}{'total flow':>14}{'Yeongi drop':>13}")
for yr, n, exp, ok, rt, dt in report:
    print(f"{yr:<6}{n:>6}{exp:>5}{'OK' if ok else 'FAIL':>6}{rt:>14,}{dt:>13,}")
assert all(r[3] for r in report)

with open("sgg_harmonize_map.csv","w",newline="",encoding="utf-8-sig") as f:
    w=csv.writer(f); w.writerow(["raw_code","panel_code","note"])
    for k in sorted(non_id): w.writerow([k, M[k], ""])
    w.writerow([44730,"","DROP: Yeongi-gun (retained missing for Sejong 2006-11, D4)"])
with open("panel_229_flows.csv","w",newline="",encoding="utf-8-sig") as f:
    w=csv.writer(f); w.writerow(["panel_code","year","age","in_ext","out_ext","self_flow"])
    w.writerows(sorted(rows))
print(f"\npanel rows: {len(rows):,}")
