"""
Stage 1C: parse the Domestic Migration Statistics (MDIS) annual microdata into a
per-year (panel municipality x single year of age x in/out) aggregate.

Usage: python mdis_parse.py <year>   (auto-detects the yearly zip; newest wins on duplicates)

Applies the harmonisation map (raw code -> panel code), drops Yeongi-gun (44730),
and excludes within-municipality moves on the 229 geography (D1). Source records
are EUC-KR encoded. Age labels are capped at 100.
"""
import zipfile, glob, sys, csv, os
from collections import defaultdict

CACHE=os.environ.get("MDIS_DIR", ".")
# Load harmonisation map (raw -> panel); drop Yeongi-gun.
M={}
for r in csv.DictReader(open(os.path.join(CACHE,"sgg_harmonize_map.csv"),encoding="utf-8-sig")):
    if r["panel_code"]: M[int(r["raw_code"])]=int(r["panel_code"])
DROP={44730}
ROSTER=set()
for r in csv.DictReader(open(os.path.join(CACHE,"panel_229_flows.csv"),encoding="utf-8-sig")):
    ROSTER.add(int(r["panel_code"]))

def pc(c):
    if c in DROP: return None
    c2=M.get(c,c)
    return c2 if c2 in ROSTER else ("UNK",c)

def run(year):
    zips=sorted(glob.glob(os.path.join(CACHE,"*.zip")), key=os.path.getmtime, reverse=True)
    target=None
    for zf in zips:
        z=zipfile.ZipFile(zf)
        for n in z.namelist():
            if n.startswith(str(year)+"_"): target=(z,n); break
        if target: break
    assert target, f"{year} not found"
    z,n=target
    IN=defaultdict(int); OUT=defaultdict(int)
    unk=defaultdict(int); nrec=npers=selfm=0
    with z.open(n) as f:
        for raw in f:
            nrec+=1
            p=raw.decode("euc-kr","replace").rstrip("\n\r").split(",")
            d=pc(int(p[0])*1000+int(p[1])); o=pc(int(p[6])*1000+int(p[7]))
            if isinstance(d,tuple): unk[d[1]]+=1; continue
            if isinstance(o,tuple): unk[o[1]]+=1; continue
            ages=[]
            for i in range(10,len(p)-1,3):
                a=p[i+1].strip() if i+1<len(p) else ""
                if a: ages.append(min(int(a),100))
            npers+=len(ages)
            if d is None or o is None: continue
            if d==o: selfm+=len(ages); continue   # D1: within-municipality moves excluded
            for a in ages: IN[(d,a)]+=1; OUT[(o,a)]+=1
    out=os.path.join(CACHE,f"mdis_age_{year}.csv")
    with open(out,"w",newline="",encoding="utf-8-sig") as fo:
        w=csv.writer(fo); w.writerow(["panel_code","age","in_ext","out_ext"])
        for key in sorted(set(IN)|set(OUT)):
            w.writerow([key[0],key[1],IN.get(key,0),OUT.get(key,0)])
    print(f"{year}: households {nrec:,} | persons {npers:,} | within-municipality {selfm:,} | unmapped {sum(unk.values()):,}")

if __name__=="__main__":
    run(int(sys.argv[1]))
