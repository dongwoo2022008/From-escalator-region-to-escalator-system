"""
Runs the pipeline stages in fixed order from the current working directory.

A stage runs when its inputs are present and is reported as skipped otherwise, so the
stages that need restricted microdata do not block the rest. The checks sit in the
stage scripts (assertions on node counts, flow totals, coverage, the 4,118 region-years,
the Appendix A4 membership statistics, and the Table 3 / Figure 5 transition counts).

Inputs expected in the working directory (see data/README.md):
  od_json/                 origin-destination edge lists, flow-all__sgg__<year>__<age>__ALL.json
  kosis_population*.csv    KOSIS DT_1B04006 long table(s); if absent, data/pop_229.csv is used
  *.zip                    MDIS household microdata archives, one member per year named <year>_... (restricted access)

Usage:
    python reproduce.py --selftest      # synthetic recovery only, no data needed
    python reproduce.py
"""
import glob, os, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.abspath(__file__))
code = lambda f: os.path.join(ROOT, "code", f)
sup = lambda f: os.path.join(ROOT, "code", "supplementary", f)
have = lambda *p: all(glob.glob(x) for x in p)

def run(name, cmd, needs=()):
    print(f"\n{'='*70}\n{name}\n{'='*70}", flush=True)
    missing = [n for n in needs if not glob.glob(n)]
    if missing:
        print(f"SKIPPED - missing input: {', '.join(missing)}"); return False
    r = subprocess.run([sys.executable] + cmd)
    if r.returncode != 0:
        print(f"STEP FAILED: {name}", file=sys.stderr); sys.exit(r.returncode)
    return True

def main():
    run("Measurement self-test (synthetic recovery)", [code("gmm_pipeline.py"), "--selftest"])
    if "--selftest" in sys.argv: return
    run("0   Pre-check: age-band slices sum to the all-age slice", [code("reproduce_precheck.py"), "od_json"], ["od_json/flow-all__sgg__*__ALL__ALL.json"])
    run("1A  Spatial harmonization -> 229 geography", [code("build_panel_229.py"), "od_json"], ["od_json/flow-all__sgg__*__ALL.json"])
    pops = sorted(glob.glob("kosis_population*.csv"))
    if pops: run("1B  Population denominators (KOSIS DT_1B04006)", [code("build_pop_229.py")] + pops)
    else:
        shutil.copy(os.path.join(ROOT, "data", "pop_229.csv"), "pop_229.csv")
        print("\n1B  Population denominators: using data/pop_229.csv")
    if have("*.zip", "panel_229_flows.csv"):
        shutil.copy(os.path.join(ROOT, "data", "sgg_harmonize_map.csv"), "sgg_harmonize_map.csv") if not os.path.exists("sgg_harmonize_map.csv") else None
        for y in range(2001, 2026): run(f"1C  MDIS single-age aggregation, {y}", [code("mdis_parse.py"), str(y)])
    else: print("\n1C  MDIS single-age aggregation: SKIPPED - no MDIS archives (*.zip) in the working directory")
    run("1C  MDIS single-age panel", [code("build_mdis_panel.py")], ["mdis_age_[0-9]*.csv"])
    run("2   Role measurement (GMM, calibrated once)", [code("gmm_pipeline.py"), "--fit", "pop_229.csv"], ["panel_229_flows.csv"])
    run("2b  W-corrected membership scoring", [code("membership_scoring_W.py")], ["gmm_model.npz"])
    run("3   Aggregate cohort benchmark", [code("cohort_validation.py")], ["panel_229_flows.csv"])
    run("3b  Diagonal cohort design, ages 25 and 28", [code("cohort_micro_boot.py")], ["mdis_age_panel.csv"])
    run("3c  Diagonal cohort design, arrival-age grid", [code("cohort_micro_boot.py"), "--grid"], ["mdis_age_panel.csv"])
    run("3d  Diagonal cohort design, age-by-horizon surface", [code("cohort_micro_boot.py"), "--surface"], ["mdis_age_panel.csv"])
    run("4   Reconfiguration inference (permutation + FDR)", [code("f4_permutation.py")], ["memberships_corrected.csv"])
    if have("od_json/flow-all__sgg__*__ALL.json"):
        os.environ.setdefault("ESC_RAW_JSON", "od_json")
        for s in ["s1_build", "s2_roles", "s3_flows", "s4_marg", "s5_relative", "s7_tables", "s6_fig", "s8_fig_seoul", "s9_fig_trajectories", "r1_robustness"]:
            run(f"5-7 {s}", [sup(s + ".py")])
    print("\nAll available stages completed.")

if __name__ == "__main__":
    main()
