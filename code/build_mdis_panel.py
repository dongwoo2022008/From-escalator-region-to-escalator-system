"""
Stage 1C (second step): stack the per-year files written by mdis_parse.py
(mdis_age_<year>.csv: panel_code, age, in_ext, out_ext) into the single-age panel
read by the cohort scripts.

Output: mdis_age_panel.csv (panel_code, year, age, in_ext, out_ext)
Usage: python build_mdis_panel.py [<directory holding mdis_age_<year>.csv>]
"""
import csv, glob, os, re, sys

D = sys.argv[1] if len(sys.argv) > 1 else "."
files = sorted(glob.glob(os.path.join(D, "mdis_age_[0-9][0-9][0-9][0-9].csv")))
assert files, f"no mdis_age_<year>.csv files in {D}"
n = 0
with open("mdis_age_panel.csv", "w", newline="", encoding="utf-8-sig") as fo:
    w = csv.writer(fo); w.writerow(["panel_code", "year", "age", "in_ext", "out_ext"])
    for f in files:
        year = int(re.search(r"mdis_age_(\d{4})\.csv$", f).group(1))
        for r in csv.DictReader(open(f, encoding="utf-8-sig")):
            w.writerow([r["panel_code"], year, r["age"], r["in_ext"], r["out_ext"]]); n += 1
years = [int(re.search(r"(\d{4})\.csv$", f).group(1)) for f in files]
print(f"wrote mdis_age_panel.csv: {n:,} rows, {min(years)}-{max(years)} ({len(files)} years)")
