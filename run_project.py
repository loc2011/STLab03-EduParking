"""Reproduce EduParking v1 -> reports/v1 -> fix -> v2 -> regression -> mutants."""
from __future__ import annotations
import csv
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from test_report import build_report
from mutant_runner import run_mutants


def write_comparison(v1, v2):
    rows = [
        {"metric": "Executed tests", "v1": v1["executed"], "v2": v2["executed"]},
        {"metric": "PASS", "v1": v1["passed"], "v2": v2["passed"]},
        {"metric": "FAIL", "v1": v1["failed"], "v2": v2["failed"]},
        {"metric": "BLOCKED", "v1": v1["blocked"], "v2": v2["blocked"]},
        {"metric": "Pass rate (%)", "v1": v1["pass_rate_%"], "v2": v2["pass_rate_%"]},
        {"metric": "Requirement coverage", "v1": v1["req_covered"], "v2": v2["req_covered"]},
        {"metric": "Line coverage (%)", "v1": v1["line_cov_%"], "v2": v2["line_cov_%"]},
        {"metric": "Branch coverage (%)", "v1": v1["branch_cov_%"], "v2": v2["branch_cov_%"]},
    ]
    out = ROOT / "reports" / "v1_v2_comparison.csv"
    with out.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=["metric", "v1", "v2"])
        writer.writeheader(); writer.writerows(rows)
    return rows


def write_execution_matrix(rows):
    out = ROOT / "reports" / "traceability_execution_matrix.csv"
    with out.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=["test_id", "requirement", "type", "test_class", "test_name", "status", "time_s", "message"])
        writer.writeheader(); writer.writerows(rows)


def main():
    for folder in [ROOT / "reports" / "v1", ROOT / "reports" / "v2", ROOT / "reports" / "mutants"]:
        if folder.exists():
            shutil.rmtree(folder)
    (ROOT / "reports").mkdir(exist_ok=True)

    # STEP 1-4: use the untouched v1 application and produce its first test report.
    shutil.copyfile(ROOT / "parking_app_v1.py", ROOT / "parking_app.py")
    rows_v1, summary_v1, trace_v1, coverage_v1 = build_report(
        "EduParking v1 - Original application", "parking_app", ["test_parking.py"], "reports/v1")
    if len(rows_v1) < 36 or len(trace_v1) != 12:
        raise RuntimeError("v1 test suite does not meet minimum test count or 12-requirement traceability")
    if summary_v1["req_covered"] != "12/12":
        raise RuntimeError("Unmapped / uncovered requirements in v1")

    # STEP 5-6: preserve v1 evidence, then switch to the separately documented v2 source.
    shutil.copyfile(ROOT / "parking_app_v2.py", ROOT / "parking_app.py")
    rows_v2, summary_v2, trace_v2, coverage_v2 = build_report(
        "EduParking v2 - Fixed application", "parking_app", ["test_parking.py"], "reports/v2")
    if summary_v2["failed"] != 0 or summary_v2["blocked"] != 0:
        raise RuntimeError("Regression is not clean: v2 must have 0 FAIL and 0 BLOCKED")
    if coverage_v2["line_percent"] < 95 or coverage_v2["branch_percent"] < 90:
        raise RuntimeError("v2 coverage is below assignment thresholds")

    write_comparison(summary_v1, summary_v2)
    write_execution_matrix(rows_v2)
    mutants = run_mutants()

    # v2 is the active source for a clean checkout after the full run.
    shutil.copyfile(ROOT / "parking_app_v2.py", ROOT / "parking_app.py")
    print("\nCompleted: v1 and v2 reports, 12/12 traceability, coverage, regression and mutants.")
    print(f"v1: {summary_v1['passed']} PASS / {summary_v1['failed']} FAIL / {summary_v1['blocked']} BLOCKED")
    print(f"v2: {summary_v2['passed']} PASS / {summary_v2['failed']} FAIL / {summary_v2['blocked']} BLOCKED")
    print(f"Mutants killed: {sum(x['outcome']=='KILLED' for x in mutants)}/{len(mutants)}")


if __name__ == "__main__":
    main()
