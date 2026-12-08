"""EduParking report builder: pytest -> JUnit XML/coverage -> CSV/XLSX/HTML/chart."""
from __future__ import annotations
import csv
import html
import json
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from datetime import datetime
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent
REQUIREMENTS = {
    "REQ-01": "Biển số đúng mẫu NNL-NNNNN",
    "REQ-02": "Làm tròn giờ gửi lên; tối thiểu 1 giờ; thời gian hợp lệ",
    "REQ-03": "Phí MOTORBIKE theo gói đầu, giờ thêm và mức trần",
    "REQ-04": "Phí CAR và từ chối loại xe không hỗ trợ",
    "REQ-05": "Tính tỷ lệ lấp đầy; từ chối sức chứa không hợp lệ",
    "REQ-06": "Điều kiện vào: biển hợp lệ, không blacklist, nợ dưới 100.000đ",
    "REQ-07": "Check-in thành công ghi nhận xe và tăng occupied",
    "REQ-08": "Bãi đầy bị từ chối và không đổi state",
    "REQ-09": "Xe đã ở trong bãi không được check-in lần nữa",
    "REQ-10": "Check-out trả phí, xóa xe, giảm occupied và cộng dồn doanh thu",
    "REQ-11": "Check-out xe không ở trong bãi bị từ chối",
    "REQ-12": "Mất vé cộng 50.000đ vào phí và doanh thu",
}


def run_pytest(out: Path, module: str = "parking_app", tests=None):
    out.mkdir(parents=True, exist_ok=True)
    tests = tests or ["test_parking.py"]
    cmd = [sys.executable, "-m", "pytest", *tests, "-q", "--tb=short", "-p", "no:cacheprovider",
           f"--junitxml={out / 'junit.xml'}",
           f"--cov={module}", "--cov-branch", f"--cov-report=json:{out / 'coverage.json'}"]
    env = dict(__import__("os").environ)
    env["PYTHONPATH"] = str(ROOT) + __import__("os").pathsep + env.get("PYTHONPATH", "")
    done = subprocess.run(cmd, cwd=ROOT, env=env, capture_output=True, text=True)
    (out / "pytest_log.txt").write_text(done.stdout + done.stderr, encoding="utf-8")
    if done.returncode not in (0, 1):
        raise RuntimeError(done.stdout + done.stderr)
    return done.returncode


def read_results(junit_file: Path):
    rows = []
    root = ET.parse(junit_file).getroot()
    cases = list(root.iter("testcase"))
    for index, case in enumerate(cases, start=1):
        failure = case.find("failure")
        error = case.find("error")
        skipped = case.find("skipped")
        status = "FAIL" if failure is not None else "BLOCKED" if error is not None or skipped is not None else "PASS"
        node = failure if failure is not None else error if error is not None else skipped
        class_name = case.get("classname", "").split(".")[-1]
        req_match = re.match(r"TestReq(\d+)", class_name)
        kind_match = re.match(r"test_(positive|negative|edge)_", case.get("name", ""))
        rows.append({
            "test_id": f"TC-{index:03d}",
            "requirement": f"REQ-{int(req_match.group(1)):02d}" if req_match else "UNMAPPED",
            "type": kind_match.group(1) if kind_match else "other",
            "test_class": class_name,
            "test_name": case.get("name", ""),
            "status": status,
            "time_s": float(case.get("time", 0.0) or 0.0),
            "message": (node.get("message") or (node.text or "")).replace("\n", " ")[:400] if node is not None else "",
        })
    return rows


def csv_write(path: Path, rows, columns=None):
    if columns is None:
        columns = list(rows[0].keys()) if rows else []
    with path.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def write_excel(summary, trace, rows, coverage, out_file):
    # Excel generation uses artifact_tool to keep the workbook reproducible and styled.
    from artifact_tool import SpreadsheetFile, Workbook
    wb = Workbook.create()

    def add_table(name, headers, data, widths=None):
        sh = wb.worksheets.add(name)
        matrix = [headers] + [[r.get(h, "") for h in headers] if isinstance(r, dict) else list(r) for r in data]
        sh.get_range_by_indexes(0, 0, len(matrix), len(headers)).values = matrix
        sh.get_range_by_indexes(0, 0, 1, len(headers)).format = {
            "fill": "#173B57", "font": {"bold": True, "color": "#FFFFFF"},
            "horizontal_alignment": "center", "vertical_alignment": "center", "wrap_text": True,
        }
        if len(matrix) > 1:
            sh.get_range_by_indexes(1, 0, len(matrix)-1, len(headers)).format.wrap_text = True
        sh.freeze_panes.freeze_rows(1)
        if widths:
            for col, width in enumerate(widths):
                sh.get_range_by_indexes(0, col, len(matrix), 1).format.column_width = width
        return sh

    summary_rows = [summary]
    add_table("Summary", list(summary.keys()), summary_rows, [16, 12, 12, 12, 15, 15, 14, 15, 14, 14, 14, 14])
    add_table("Traceability", ["requirement", "description", "PASS", "FAIL", "BLOCKED", "total", "result"], trace,
              [14, 56, 10, 10, 12, 10, 15])
    add_table("Execution", ["test_id", "requirement", "type", "test_class", "test_name", "status", "time_s", "message"], rows,
              [12, 13, 12, 26, 52, 12, 12, 60])
    failed = [r for r in rows if r["status"] != "PASS"]
    add_table("Failures", ["test_id", "requirement", "type", "test_name", "status", "message"], failed,
              [12, 13, 12, 52, 12, 60])
    cov_rows = [{"file": "parking_app.py", **coverage}]
    add_table("Coverage", ["file", "statements", "missing", "excluded", "covered_lines", "line_percent",
                            "branches", "missing_branches", "covered_branches", "branch_percent"], cov_rows,
              [24, 13, 12, 12, 15, 14, 12, 16, 18, 15])
    SpreadsheetFile.export_xlsx(wb).save(str(out_file))


def draw_chart(trace, rows, name, path: Path):
    reqs = [r["requirement"] for r in trace]
    passed = [r["PASS"] for r in trace]
    not_passed = [r["FAIL"] + r["BLOCKED"] for r in trace]
    kinds = Counter(r["type"] for r in rows)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4.6), gridspec_kw={"width_ratios": [2.2, 1]})
    ax1.bar(reqs, passed, label="PASS", color="#2E8B57")
    ax1.bar(reqs, not_passed, bottom=passed, label="FAIL / BLOCKED", color="#C94C4C")
    ax1.set_title(f"{name} - Test result by requirement")
    ax1.set_ylabel("Number of tests")
    ax1.tick_params(axis="x", rotation=45)
    ax1.legend()
    labels = [k for k in ["positive", "negative", "edge", "other"] if kinds.get(k, 0)]
    values = [kinds[k] for k in labels]
    bars = ax2.bar(labels, values, color="#3C78A8")
    ax2.bar_label(bars, padding=3)
    ax2.set_title("Test types")
    ax2.set_ylabel("Number of tests")
    fig.tight_layout()
    fig.savefig(path, dpi=160, bbox_inches="tight")
    plt.close(fig)


def write_dashboard(name, summary, trace, rows, path: Path):
    def table(headers, data):
        head = "".join(f"<th>{html.escape(str(h))}</th>" for h in headers)
        body = []
        for row in data:
            body.append("<tr>" + "".join(f"<td>{html.escape(str(row.get(h, '')))}</td>" for h in headers) + "</tr>")
        return f"<table><thead><tr>{head}</tr></thead><tbody>{''.join(body)}</tbody></table>"
    cards = "".join(f"<div class='card'><b>{html.escape(str(v))}</b><span>{html.escape(k)}</span></div>" for k, v in summary.items())
    trace_html = table(["requirement", "description", "PASS", "FAIL", "BLOCKED", "total", "result"], trace)
    exec_html = table(["test_id", "requirement", "type", "test_name", "status", "time_s", "message"], rows)
    path.write_text(f"""<!doctype html><html lang='vi'><head><meta charset='utf-8'><title>{html.escape(name)}</title>
<style>body{{font:14px Arial,sans-serif;margin:30px;color:#243746}}h1,h2{{color:#173B57}}.card{{display:inline-flex;flex-direction:column;background:#edf3f7;border:1px solid #d3dee6;border-radius:8px;padding:12px 18px;margin:6px;min-width:90px}}.card b{{font-size:22px}}.card span{{font-size:12px;color:#526575}}table{{border-collapse:collapse;width:100%;margin:12px 0 24px}}td,th{{border:1px solid #d5dfe7;padding:7px;text-align:left;vertical-align:top}}th{{background:#173B57;color:white}}tr:nth-child(even){{background:#f6f8fa}}img{{max-width:100%;height:auto}}</style></head><body>
<h1>{html.escape(name)}</h1><p>Generated: {datetime.now().astimezone().isoformat(timespec='seconds')}</p>{cards}<h2>Requirement traceability</h2>{trace_html}<h2>Execution chart</h2><img src='chart.png' alt='Execution chart'><h2>Execution details</h2>{exec_html}</body></html>""", encoding="utf-8")



def write_pytest_html(name, rows, path: Path):
    def esc(value):
        return html.escape(str(value))
    records = []
    for row in rows:
        records.append(
            "<tr>"
            f"<td>{esc(row['test_id'])}</td><td>{esc(row['requirement'])}</td>"
            f"<td>{esc(row['test_name'])}</td><td class='{esc(row['status'])}'>{esc(row['status'])}</td>"
            f"<td>{esc(row['time_s'])}</td><td><pre>{esc(row['message'])}</pre></td></tr>"
        )
    counts = Counter(row['status'] for row in rows)
    path.write_text(f"""<!doctype html><html lang='vi'><head><meta charset='utf-8'><title>{esc(name)} - Pytest Detail</title>
<style>body{{font:14px Arial,sans-serif;margin:28px;color:#263746}}h1{{color:#173B57}}table{{border-collapse:collapse;width:100%}}th,td{{border:1px solid #d5dfe7;padding:7px;text-align:left;vertical-align:top}}th{{background:#173B57;color:white}}tr:nth-child(even){{background:#f6f8fa}}.FAIL{{color:#b91c1c;font-weight:bold}}.PASS{{color:#15803d;font-weight:bold}}.BLOCKED{{color:#a16207;font-weight:bold}}pre{{white-space:pre-wrap;max-width:540px}}.meta{{padding:10px;background:#edf3f7;border-radius:6px;margin:10px 0}}</style></head><body>
<h1>{esc(name)} - Pytest Test Report</h1><div class='meta'>Total: {len(rows)} | PASS: {counts['PASS']} | FAIL: {counts['FAIL']} | BLOCKED: {counts['BLOCKED']}</div>
<table><thead><tr><th>Test ID</th><th>Requirement</th><th>Test name</th><th>Status</th><th>Time (s)</th><th>Failure message</th></tr></thead><tbody>{''.join(records)}</tbody></table></body></html>""", encoding='utf-8')


def build_report(name: str, module: str, tests, out_dir):
    out = Path(out_dir)
    if not out.is_absolute():
        out = ROOT / out
    out.mkdir(parents=True, exist_ok=True)
    run_pytest(out, module, tests)
    rows = read_results(out / "junit.xml")
    cov_json = json.loads((out / "coverage.json").read_text(encoding="utf-8"))
    totals = cov_json["totals"]
    statements = int(totals.get("num_statements", 0))
    covered_lines = int(totals.get("covered_lines", 0))
    branches = int(totals.get("num_branches", 0))
    covered_branches = int(totals.get("covered_branches", 0))
    line_pct = round(covered_lines / statements * 100, 1) if statements else 100.0
    branch_pct = round(covered_branches / branches * 100, 1) if branches else 100.0
    count = Counter(r["status"] for r in rows)
    req_covered = len({r["requirement"] for r in rows if r["requirement"] in REQUIREMENTS})
    summary = {
        "executed": len(rows), "passed": count["PASS"], "failed": count["FAIL"], "blocked": count["BLOCKED"],
        "pass_rate_%": round(count["PASS"] / len(rows) * 100, 1) if rows else 0.0,
        "req_covered": f"{req_covered}/{len(REQUIREMENTS)}", "positive": sum(r["type"] == "positive" for r in rows),
        "negative": sum(r["type"] == "negative" for r in rows), "edge": sum(r["type"] == "edge" for r in rows),
        "line_cov_%": line_pct, "branch_cov_%": branch_pct,
        "setup_method_calls": sum(r["test_class"] in {"TestReq06EntryEligibility", "TestReq07SuccessfulCheckin", "TestReq08FullLot", "TestReq09AlreadyInside", "TestReq10Checkout", "TestReq11NotInside", "TestReq12LostTicket"} for r in rows),
        "teardown_method_calls": sum(r["test_class"] in {"TestReq06EntryEligibility", "TestReq07SuccessfulCheckin", "TestReq08FullLot", "TestReq09AlreadyInside", "TestReq10Checkout", "TestReq11NotInside", "TestReq12LostTicket"} for r in rows),
        "generated_at": "Local run: " + datetime.now().astimezone().strftime("%d/%m/%Y %H:%M:%S %z"),
    }
    trace = []
    for req, desc in REQUIREMENTS.items():
        req_rows = [r for r in rows if r["requirement"] == req]
        c = Counter(r["status"] for r in req_rows)
        trace.append({"requirement": req, "description": desc, "PASS": c["PASS"], "FAIL": c["FAIL"],
                      "BLOCKED": c["BLOCKED"], "total": len(req_rows),
                      "result": "NOT TESTED" if not req_rows else "PASS" if not c["FAIL"] and not c["BLOCKED"] else "FAIL"})
    csv_write(out / "test_execution.csv", rows)
    csv_write(out / "traceability.csv", trace)
    coverage = {
        "statements": statements, "missing": int(totals.get("missing_lines", 0)), "excluded": int(totals.get("excluded_lines", 0)),
        "covered_lines": covered_lines, "line_percent": line_pct, "branches": branches,
        "missing_branches": int(totals.get("missing_branches", 0)), "covered_branches": covered_branches, "branch_percent": branch_pct,
    }
    csv_write(out / "coverage_summary.csv", [coverage])
    write_pytest_html(name, rows, out / "pytest_report.html")
    draw_chart(trace, rows, name, out / "chart.png")
    write_dashboard(name, summary, trace, rows, out / "dashboard.html")
    try:
        write_excel(summary, trace, rows, coverage, out / "test_report.xlsx")
    except ImportError:
        print("artifact_tool is not available; keeping the committed Excel report and writing CSV/HTML/XML/chart outputs.")
    print(f"{name}: executed {len(rows)} | PASS {count['PASS']} | FAIL {count['FAIL']} | BLOCKED {count['BLOCKED']} | line {line_pct}% | branch {branch_pct}% | req {req_covered}/12")
    return rows, summary, trace, coverage


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--name", default="EduParking v1")
    parser.add_argument("--module", default="parking_app")
    parser.add_argument("--out", default="reports/v1")
    args = parser.parse_args()
    build_report(args.name, args.module, ["test_parking.py"], args.out)
