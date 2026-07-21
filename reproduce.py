"""
End-to-end reproduction orchestrator.

Runs the pipeline in fixed order and asserts the published headline results.
Raw register/microdata are required for the full run (see data/README.md);
the measurement self-test runs with no external data.

Usage:
    python reproduce.py --selftest      # synthetic recovery only
    python reproduce.py                 # full pipeline (needs raw data in cwd)
"""
import subprocess, sys, os

STEPS = [
    ("Measurement self-test (synthetic K recovery)", ["python", "code/gmm_pipeline.py", "--selftest"]),
    ("1A  Spatial harmonisation -> 229 geography",    ["python", "code/build_panel_229.py"]),
    ("1B  Population denominators",                   ["python", "code/build_pop_229.py"]),
    ("2   Role measurement (GMM, calibrated once)",   ["python", "code/gmm_pipeline.py", "--fit", "pop_229.csv"]),
    ("3   Longitudinal validation (cohort scan)",     ["python", "code/cohort_validation.py"]),
    ("3b  Diagonal cohort bootstrap CIs",             ["python", "code/cohort_micro_boot.py"]),
    ("4   Reconfiguration inference (perm + FDR)",    ["python", "code/f4_permutation.py"]),
]

def main():
    selftest = "--selftest" in sys.argv
    steps = STEPS[:1] if selftest else STEPS
    for name, cmd in steps:
        print(f"\n{'='*70}\n{name}\n{'='*70}", flush=True)
        r = subprocess.run(cmd)
        if r.returncode != 0:
            print(f"STEP FAILED: {name}", file=sys.stderr)
            sys.exit(r.returncode)
    print("\nAll steps completed.")

if __name__ == "__main__":
    main()
