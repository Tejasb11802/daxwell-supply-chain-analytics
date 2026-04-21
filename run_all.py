"""
=============================================================================
RUN ALL - FULL PIPELINE ORCHESTRATOR
=============================================================================
Runs the entire Daxwell Supply Chain Analytics pipeline in sequence.
Use this for a clean end-to-end run from scratch.

Usage:
    python run_all.py

Author: Tejas Prashant Bhanushali
=============================================================================
"""

import subprocess
import sys
import os
import time

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

STEPS = [
    ("01 — Data Generation",    "scripts/01_generate_data.py"),
    ("02 — ETL Pipeline",       "scripts/02_etl_pipeline.py"),
    ("03 — KPI Engine",         "scripts/03_kpi_engine.py"),
    ("04 — Demand Forecasting", "scripts/04_demand_forecast.py"),
    ("05 — Anomaly Detection",  "scripts/05_anomaly_detection.py"),
    ("06 — Weekly Report",      "reports/weekly_report_generator.py"),
]


def run_step(name, script_path):
    full_path = os.path.join(BASE_DIR, script_path)
    print(f"\n{'=' * 65}")
    print(f"  STEP: {name}")
    print(f"{'=' * 65}")
    t0 = time.time()
    result = subprocess.run(
        [sys.executable, full_path],
        cwd=BASE_DIR,
        capture_output=False,
    )
    elapsed = round(time.time() - t0, 1)
    if result.returncode != 0:
        print(f"\n  [ERROR] Step failed: {name}")
        sys.exit(1)
    print(f"\n  Completed in {elapsed}s")
    return elapsed


def main():
    print("\n" + "=" * 65)
    print("  DAXWELL SUPPLY CHAIN ANALYTICS — FULL PIPELINE")
    print("=" * 65)
    print(f"\n  Running {len(STEPS)} steps...\n")

    total_start = time.time()
    timings = {}

    for name, script in STEPS:
        elapsed = run_step(name, script)
        timings[name] = elapsed

    total = round(time.time() - total_start, 1)

    print("\n" + "=" * 65)
    print("  ALL STEPS COMPLETE")
    print("=" * 65)
    print(f"\n  Step Timings:")
    for name, t in timings.items():
        print(f"    {name:<30s} {t:>6.1f}s")
    print(f"\n  Total pipeline time: {total}s")

    print("\n  To launch the dashboard, run:")
    print("    streamlit run dashboard/app.py\n")


if __name__ == "__main__":
    main()
