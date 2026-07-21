"""
Stage 0: design-stage pre-check reproduction.
- Input: flow-all__sgg__{year}__{age}__ALL.json (ori/des/flow edge list per age band)
- Output: precheck_repro.csv (region x year x age x {In, Out, MEI} x {self-loops included/excluded})
- Integrity assertion: the ALL-age slice equals the sum of the 8 age-band slices.
Usage: python reproduce_precheck.py <data_dir>
"""
import json, sys, csv, os

# Age-band labels and marker regions as they appear in the source data (Korean).
AGES = ["10세이하","10대","20대","30대","40대","50대","60대","70대이상"]
YEARS = list(range(2006, 2026))
# Gwanak, Gangnam, Hwaseong, Sejong, Uiseong
REGIONS = {"관악구": 11620, "강남구": 11680, "화성시": 41590, "세종시": 36110, "의성군": 47730}

def load(cache, yr, age):
    with open(os.path.join(cache, f"flow-all__sgg__{yr}__{age}__ALL.json"), encoding="utf-8") as f:
        return json.load(f)["data"]

def inout(edges, code, drop_self):
    I = O = 0
    for e in edges:
        if drop_self and e["ori"] == e["des"]: continue
        if e["des"] == code: I += e["flow"]
        if e["ori"] == code: O += e["flow"]
    return I, O

def mei(I, O):
    return (I - O) / (I + O) if (I + O) > 0 else None

def main(cache):
    rows = []
    for yr in YEARS:
        per_age = {a: load(cache, yr, a) for a in AGES}
        all_slice = load(cache, yr, "ALL")
        for name, code in REGIONS.items():
            for drop in (True, False):
                aI = sum(inout(per_age[a], code, drop)[0] for a in AGES)
                aO = sum(inout(per_age[a], code, drop)[1] for a in AGES)
                sI, sO = inout(all_slice, code, drop)
                assert (aI, aO) == (sI, sO), f"ALL != sum(age) {name} {yr} drop={drop}: {(aI,aO)} vs {(sI,sO)}"
                for a in AGES:
                    I, O = inout(per_age[a], code, drop)
                    rows.append(dict(region=name, code=code, year=yr, age=a,
                                     self_loop="excluded" if drop else "included",
                                     inflow=I, outflow=O, mei=mei(I, O)))
                rows.append(dict(region=name, code=code, year=yr, age="all",
                                 self_loop="excluded" if drop else "included",
                                 inflow=aI, outflow=aO, mei=mei(aI, aO)))
        print(f"  {yr} ok", flush=True)
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "precheck_repro.csv")
    with open(out, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader(); w.writerows(rows)
    print(f"\n{len(rows)} rows -> {out}")

if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else ".")
