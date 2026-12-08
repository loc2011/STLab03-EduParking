# STLab03 - Unit Testing & Assertions (EduParking)

Bài làm STLab03 theo Assignment EduParking. Bộ test dùng `pytest`, AAA, `setup_method`/`teardown_method`, `parametrize`, assertion equality/boolean/approx/raises và kiểm tra state.

## Phạm vi

- Kiểm thử đủ 12 requirement REQ-01 ... REQ-12.
- 52 test invocation; test type: positive, negative, edge.
- Không dùng mock và không dùng `pytest.fixture`.
- `parking_app_v1.py` là source gốc theo Assignment. `parking_app_v2.py` chứa bốn sửa lỗi đã được test v1 phát hiện.
- `parking_app.py` là phiên bản v2 sau khi chạy pipeline.

## Cấu trúc

```text
STLab03_EduParking/
├── parking_app.py
├── parking_app_v1.py
├── parking_app_v2.py
├── test_parking.py
├── test_report.py
├── mutant_runner.py
├── run_project.py
├── test_data.csv
├── requirement_analysis.csv
├── test_conditions_scenarios.csv
├── 23110098_VoDoanNguyenLoc_STLab03.ipynb
├── requirements.txt
├── README.md
└── reports/
    ├── v1/             # report từ source gốc, giữ nguyên FAIL
    ├── v2/             # regression sau sửa
    ├── mutants/        # kết quả mutation testing
    ├── v1_v2_comparison.csv
    └── traceability_execution_matrix.csv
```

## Chạy từ môi trường mới

Dùng Python 3.10+ (đã xác nhận trên Python 3.13.5), sau đó:

```bash
python -m venv .venv
# Windows PowerShell: .venv\\Scripts\\Activate.ps1
# macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
python run_project.py
```

`run_project.py` thực hiện đúng thứ tự: khôi phục source v1 → chạy test và xuất `reports/v1` → chuyển sang source v2 → chạy regression và xuất `reports/v2` → chạy mutants. Nếu chạy thành công, cuối cùng `parking_app.py` là bản v2.

### Mở notebook

Mở `23110098_VoDoanNguyenLoc_STLab03.ipynb` bằng Jupyter/Google Colab. Nếu dùng Colab, tải toàn bộ repository lên runtime hoặc clone repository trước khi chạy notebook. Notebook gọi `run_project.py`, vì vậy các file `.py`, `.csv` và thư mục `reports/` phải nằm cùng project.

## Kết quả tham chiếu của lần chạy đã đóng gói

- v1: 52 executed, 45 PASS, 7 FAIL, 0 BLOCKED; line coverage 98.2%; branch coverage 95.0%; traceability 12/12.
- v2: 52 executed, 52 PASS, 0 FAIL, 0 BLOCKED; line coverage 100%; branch coverage 100%; traceability 12/12.
- Mutation testing: 5/5 mutants KILLED.

Kết quả được sinh trong môi trường Linux/Python 3.13.5 tại thời điểm tạo artifact. Chạy lại trên môi trường khác có thể thay đổi thời gian thực thi và timestamp, nhưng expected/status cần giữ theo cùng source/test.

## File report

Mỗi thư mục `reports/v1` và `reports/v2` có:

- `test_report.xlsx`: Summary, Traceability, Execution, Failures, Coverage.
- `test_execution.csv` và `traceability.csv`.
- `junit.xml`, `coverage.json`, `coverage_summary.csv`, `pytest_log.txt`.
- `pytest_report.html`, `dashboard.html`, `chart.png`.
- `reports/defect_reports.csv` ghi 4 root-cause đã xác nhận từ v1.

`test_report.py` phân loại JUnit failure thành FAIL; error/skipped thành BLOCKED; không có failure/error/skipped là PASS. Excel được sinh bằng `artifact_tool` trong môi trường đóng gói. Nếu runtime bên ngoài không có `artifact_tool`, các report CSV/XML/HTML/chart vẫn chạy được sau khi cài requirements, còn file Excel đã có sẵn trong repository.

## Lưu ý học thuật

Expected được suy ra từ acceptance criteria trong Assignment, không lấy từ output của ứng dụng. Không sửa expected để biến FAIL thành PASS. `parking_app_v1.py` được giữ nguyên làm bằng chứng; bốn thay đổi chỉ nằm trong v2. Các test không khẳng định thao tác `check_in()` có return value cụ thể vì requirement chỉ quy định state sau check-in.
