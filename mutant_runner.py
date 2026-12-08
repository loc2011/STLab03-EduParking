"""Run small, isolated source mutations against the v2 unit-test suite."""
from __future__ import annotations
import csv
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent

MUTANTS = [
    ("M1", "Debt boundary uses <= instead of <", "self.debts.get(plate, 0) < DEBT_LIMIT", "self.debts.get(plate, 0) <= DEBT_LIMIT"),
    ("M2", "Exact 60 minutes is rounded to the next hour", "max(1, (minutes + 59) // 60)", "minutes // 60 + 1"),
    ("M3", "Remove motorcycle/car maximum fee cap", "return min(fee, cap)", "return fee"),
    ("M4", "Increment occupied before duplicate-plate rejection", '''        if plate in self.inside:\n            raise ValueError("ALREADY_INSIDE")\n        self.occupied += 1''', '''        self.occupied += 1\n        if plate in self.inside:\n            raise ValueError("ALREADY_INSIDE")'''),
    ("M5", "Lost-ticket surcharge is omitted from revenue", '''        if lost_ticket:\n            fee += LOST_TICKET\n        self.revenue += fee''', '''        self.revenue += fee\n        if lost_ticket:\n            fee += LOST_TICKET'''),
]


def run_mutants():
    source = (ROOT / "parking_app_v2.py").read_text(encoding="utf-8")
    results = []
    for mutant_id, description, original, replacement in MUTANTS:
        count = source.count(original)
        if count != 1:
            raise AssertionError(f"{mutant_id}: mutation source must occur exactly once, found {count}")
        mutated = source.replace(original, replacement)
        with tempfile.TemporaryDirectory(prefix=f"stlab03_{mutant_id}_") as tmp:
            tmp_path = Path(tmp)
            (tmp_path / "parking_app.py").write_text(mutated, encoding="utf-8")
            shutil.copy2(ROOT / "test_parking.py", tmp_path / "test_parking.py")
            cmd = [sys.executable, "-m", "pytest", "test_parking.py", "-q", "--tb=line", "-p", "no:cacheprovider"]
            completed = subprocess.run(cmd, cwd=tmp_path, capture_output=True, text=True)
            output = completed.stdout + completed.stderr
            if completed.returncode == 1:
                outcome = "KILLED"
            elif completed.returncode == 0:
                outcome = "SURVIVED"
            else:
                outcome = "ERROR"
            tail = " | ".join(line.strip() for line in output.splitlines()[-3:])[:500]
            results.append({"mutant_id": mutant_id, "description": description, "outcome": outcome,
                            "pytest_exit_code": completed.returncode, "evidence": tail})
    out = ROOT / "reports" / "mutants"
    out.mkdir(parents=True, exist_ok=True)
    with (out / "mutant_results.csv").open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=list(results[0].keys()))
        writer.writeheader()
        writer.writerows(results)
    print("Mutants:", ", ".join(f"{r['mutant_id']}={r['outcome']}" for r in results))
    if not all(r["outcome"] == "KILLED" for r in results):
        raise SystemExit("At least one mutant survived or produced execution error")
    return results


if __name__ == "__main__":
    run_mutants()
