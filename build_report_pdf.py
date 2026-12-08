from pathlib import Path
import csv, json, os, re
from datetime import datetime
from xml.sax.saxutils import escape
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, PageBreak, Table, TableStyle,
    Image, Preformatted, HRFlowable, KeepTogether
)

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "MSSV_HoTenSinhVien_STLab03.pdf"

# Vietnamese-capable Unicode fonts.
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
FONT_MONO_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
for name, path in [("DV", FONT), ("DV-Bold", FONT_BOLD), ("DV-Mono", FONT_MONO), ("DV-Mono-Bold", FONT_MONO_BOLD)]:
    pdfmetrics.registerFont(TTFont(name, path))
pdfmetrics.registerFontFamily("DV", normal="DV", bold="DV-Bold", italic="DV", boldItalic="DV-Bold")

NAVY = colors.HexColor("#173B57")
BLUE = colors.HexColor("#2F6B91")
PALE = colors.HexColor("#EAF1F6")
LIGHT = colors.HexColor("#F5F7F9")
MID = colors.HexColor("#D2DDE5")
DARK = colors.HexColor("#263746")
MUTED = colors.HexColor("#5C6D79")
RED = colors.HexColor("#A83333")
GREEN = colors.HexColor("#26734D")
GOLD = colors.HexColor("#986A1C")

styles = getSampleStyleSheet()
styles.add(ParagraphStyle(name="CoverOver", fontName="DV-Bold", fontSize=10, leading=14, textColor=BLUE, alignment=TA_CENTER, spaceAfter=9))
styles.add(ParagraphStyle(name="CoverTitleV", fontName="DV-Bold", fontSize=25, leading=31, textColor=NAVY, alignment=TA_CENTER, spaceAfter=12))
styles.add(ParagraphStyle(name="CoverSubV", fontName="DV", fontSize=12, leading=18, textColor=BLUE, alignment=TA_CENTER, spaceAfter=8))
styles.add(ParagraphStyle(name="H1V", fontName="DV-Bold", fontSize=15, leading=19, textColor=NAVY, spaceBefore=4, spaceAfter=8, keepWithNext=True))
styles.add(ParagraphStyle(name="H2V", fontName="DV-Bold", fontSize=11.4, leading=15, textColor=BLUE, spaceBefore=8, spaceAfter=5, keepWithNext=True))
styles.add(ParagraphStyle(name="H3V", fontName="DV-Bold", fontSize=9.4, leading=12.5, textColor=DARK, spaceBefore=6, spaceAfter=3, keepWithNext=True))
styles.add(ParagraphStyle(name="BodyV", fontName="DV", fontSize=8.35, leading=11.7, textColor=DARK, spaceAfter=5))
styles.add(ParagraphStyle(name="SmallV", fontName="DV", fontSize=7.4, leading=9.6, textColor=DARK, spaceAfter=3))
styles.add(ParagraphStyle(name="TinyV", fontName="DV", fontSize=6.5, leading=8.1, textColor=DARK))
styles.add(ParagraphStyle(name="CellV", fontName="DV", fontSize=6.85, leading=8.7, textColor=DARK))
styles.add(ParagraphStyle(name="CellSmallV", fontName="DV", fontSize=6.15, leading=7.8, textColor=DARK))
styles.add(ParagraphStyle(name="CellHeadV", fontName="DV-Bold", fontSize=6.7, leading=8.4, textColor=colors.white))
styles.add(ParagraphStyle(name="CalloutV", fontName="DV", fontSize=8, leading=11, textColor=DARK, leftIndent=7, rightIndent=7, spaceBefore=3, spaceAfter=3))
styles.add(ParagraphStyle(name="CodeCaptionV", fontName="DV", fontSize=7.2, leading=9.4, textColor=MUTED, alignment=TA_CENTER, spaceBefore=2, spaceAfter=5))
styles.add(ParagraphStyle(name="CenterV", fontName="DV", fontSize=8.2, leading=11.4, textColor=DARK, alignment=TA_CENTER))
styles.add(ParagraphStyle(name="BulletV", fontName="DV", fontSize=8.1, leading=11.3, textColor=DARK, leftIndent=11, firstLineIndent=-7, spaceAfter=3))
styles.add(ParagraphStyle(name="MiniH", fontName="DV-Bold", fontSize=8.4, leading=10.8, textColor=NAVY, spaceBefore=4, spaceAfter=2, keepWithNext=True))

story = []

def para(text, style="BodyV"):
    story.append(Paragraph(escape(str(text)), styles[style]))

def rich(text, style="BodyV"):
    story.append(Paragraph(text, styles[style]))

def bullet(text):
    story.append(Paragraph("• " + escape(str(text)), styles["BulletV"]))

def heading(text, level=1):
    style = {1:"H1V",2:"H2V",3:"H3V"}[level]
    story.append(Paragraph(escape(text), styles[style]))

def page_section(title, intro=None):
    story.append(PageBreak())
    heading(title, 1)
    if intro:
        para(intro)

def callout(text, fill=PALE, border=MID):
    t = Table([[Paragraph(escape(text), styles["CalloutV"])]], colWidths=[17.4*cm])
    t.setStyle(TableStyle([
        ("BACKGROUND",(0,0),(-1,-1),fill), ("BOX",(0,0),(-1,-1),0.55,border),
        ("LEFTPADDING",(0,0),(-1,-1),6), ("RIGHTPADDING",(0,0),(-1,-1),6),
        ("TOPPADDING",(0,0),(-1,-1),5), ("BOTTOMPADDING",(0,0),(-1,-1),5),
    ]))
    story.append(t); story.append(Spacer(1,5))

def make_table(headers, rows, widths, small=False, repeat=1, aligns=None):
    sty = "CellSmallV" if small else "CellV"
    data = [[Paragraph(escape(str(h)), styles["CellHeadV"]) for h in headers]]
    for row in rows:
        cells = []
        for val in row:
            cells.append(Paragraph(escape(str(val)).replace("\n", "<br/>"), styles[sty]))
        data.append(cells)
    t = Table(data, colWidths=widths, repeatRows=repeat, hAlign="LEFT")
    ts = [
        ("BACKGROUND",(0,0),(-1,0),NAVY),
        ("GRID",(0,0),(-1,-1),0.35,MID),
        ("VALIGN",(0,0),(-1,-1),"TOP"),
        ("LEFTPADDING",(0,0),(-1,-1),3.6), ("RIGHTPADDING",(0,0),(-1,-1),3.6),
        ("TOPPADDING",(0,0),(-1,-1),3.2), ("BOTTOMPADDING",(0,0),(-1,-1),3.2),
        ("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white,LIGHT]),
    ]
    if aligns:
        for col, align in enumerate(aligns):
            ts.append(("ALIGN",(col,1),(col,-1),align))
    t.setStyle(TableStyle(ts))
    story.append(t); story.append(Spacer(1,6))
    return t

def code_block(text, caption=None, font_size=7.1, width=17.4*cm):
    style = ParagraphStyle("CodeTmp", fontName="DV-Mono", fontSize=font_size, leading=font_size*1.35, textColor=DARK)
    pre = Preformatted(text.rstrip(), style, maxLineLength=120)
    t = Table([[pre]], colWidths=[width])
    t.setStyle(TableStyle([
        ("BACKGROUND",(0,0),(-1,-1),PALE), ("BOX",(0,0),(-1,-1),0.45,MID),
        ("LEFTPADDING",(0,0),(-1,-1),7), ("RIGHTPADDING",(0,0),(-1,-1),7),
        ("TOPPADDING",(0,0),(-1,-1),6), ("BOTTOMPADDING",(0,0),(-1,-1),6),
    ]))
    story.append(t)
    if caption:
        story.append(Paragraph(escape(caption), styles["CodeCaptionV"]))
    story.append(Spacer(1,5))

def add_image(path, width=16.7*cm, caption=None, max_height=9.0*cm):
    im = Image(str(path))
    scale = min(width / im.imageWidth, max_height / im.imageHeight, 1.0)
    im.drawWidth = im.imageWidth * scale
    im.drawHeight = im.imageHeight * scale
    story.append(im)
    if caption:
        story.append(Paragraph(escape(caption), styles["CodeCaptionV"]))
    story.append(Spacer(1,5))

def read_csv(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))

# Load actual run data
v1_summary = read_csv(ROOT/"reports/v1/coverage_summary.csv")[0]
v2_summary = read_csv(ROOT/"reports/v2/coverage_summary.csv")[0]
v1_exec = read_csv(ROOT/"reports/v1/test_execution.csv")
v2_exec = read_csv(ROOT/"reports/v2/test_execution.csv")
v1_trace = read_csv(ROOT/"reports/v1/traceability.csv")
v2_trace = read_csv(ROOT/"reports/v2/traceability.csv")
test_data = read_csv(ROOT/"test_data.csv")
req_analysis = read_csv(ROOT/"requirement_analysis.csv")
cond_scen = read_csv(ROOT/"test_conditions_scenarios.csv")
mutants = read_csv(ROOT/"reports/mutants/mutant_results.csv")
comparison = read_csv(ROOT/"reports/v1_v2_comparison.csv")

# Cover
story.append(Spacer(1,1.15*cm))
story.append(Paragraph("SOFTWARE TESTING • ASSIGNMENT", styles["CoverOver"]))
story.append(Paragraph("STLab03", styles["CoverTitleV"]))
story.append(Paragraph("UNIT TESTING & ASSERTIONS", styles["CoverTitleV"]))
story.append(Paragraph("EduParking", styles["CoverSubV"]))
story.append(Paragraph("Requirement → Unit Test → Test Report → Defect → Regression", styles["CoverSubV"]))
story.append(Spacer(1,0.25*cm))
story.append(HRFlowable(width="74%", thickness=1.5, color=BLUE, hAlign="CENTER", spaceBefore=4, spaceAfter=16))
story.append(Paragraph("BÁO CÁO BÀI THỰC HÀNH", styles["CoverTitleV"]))
story.append(Paragraph("Môn học: Software Testing • Python / pytest • Unit Testing", styles["CoverSubV"]))
story.append(Spacer(1,0.6*cm))
cover_rows = [
    ["MSSV", "........................................................................"],
    ["Họ và tên", "........................................................................"],
    ["Lớp", "........................................................................"],
    ["GitHub URL", "CHƯA PUBLISH - điền URL thật sau khi tạo repository"],
    ["Ứng dụng", "EduParking - quản lý check-in / check-out xe"],
    ["Phạm vi", "12 requirements (REQ-01 đến REQ-12)"],
]
cover_data = [[Paragraph(escape(a),styles["CellV"]),Paragraph(escape(b),styles["CellV"])] for a,b in cover_rows]
ct = Table(cover_data, colWidths=[3.7*cm,12.6*cm], hAlign="CENTER")
ct.setStyle(TableStyle([
    ("GRID",(0,0),(-1,-1),0.45,MID), ("BACKGROUND",(0,0),(0,-1),PALE),
    ("VALIGN",(0,0),(-1,-1),"MIDDLE"), ("LEFTPADDING",(0,0),(-1,-1),8),
    ("TOPPADDING",(0,0),(-1,-1),7), ("BOTTOMPADDING",(0,0),(-1,-1),7),
]))
story.append(ct); story.append(Spacer(1,0.8*cm))
callout("Nguyên tắc làm bài: expected được suy ra từ acceptance criteria trong Assignment; không sửa expected để làm test PASS. parking_app_v1.py được giữ nguyên để chạy Test Report lần 1; chỉ sau khi ghi nhận v1 mới áp dụng các sửa lỗi cho v2.")
para("Phiên bản báo cáo này dùng các trường MSSV, họ tên, lớp và GitHub URL để trống vì thông tin đó chưa được cung cấp. Kết quả chạy được thực hiện trong môi trường Python cục bộ, không ghi giả là đã chạy trên tài khoản Google Colab hay đã có GitHub repository công khai.", "SmallV")
story.append(PageBreak())

# Contents
heading("MỤC LỤC",1)
for item in [
    "1. Thông tin sinh viên, GitHub URL và phạm vi REQ",
    "2. Tổng quan EduParking và 12 requirements",
    "3. Bảng test data positive / negative / edge",
    "4. Giải thích code test: AAA, assertion, setup/teardown, parametrize",
    "5. Test Report v1",
    "6. Defect report và root-cause analysis",
    "7. Fix & Regression - Test Report v2 và so sánh",
    "8. Coverage và mutation testing",
    "9. Problem Solving (8 tình huống)",
    "10. Interview Questions và Code Review Cases",
    "11. Tự đánh giá và checklist trước khi nộp",
    "Phụ lục evidence E01-E12 và cấu trúc repository",
]: bullet(item)
callout("Thứ tự 11 mục trong report bám theo đúng thứ tự tại mục 8 - Gợi ý cấu trúc Report PDF của Assignment STLab03.")

# 1. Information and scope
page_section("1. THÔNG TIN SINH VIÊN, GITHUB URL VÀ PHẠM VI REQ")
make_table(["Trường", "Nội dung"],[
    ["MSSV", "Điền trước khi nộp"],
    ["Họ tên", "Điền trước khi nộp"],
    ["Lớp", "Điền trước khi nộp"],
    ["GitHub URL", "Chưa publish. Sau khi tạo repository, dán URL thật dạng https://github.com/<username>/<repo>"],
    ["Tên repository đề xuất", "stlab03-unit-testing-eduparking"],
    ["Ứng dụng", "EduParking - mô phỏng bãi xe trong bộ nhớ"],
    ["Phạm vi test", "Đầy đủ 12 REQ-01 đến REQ-12; 52 test invocation"],
    ["Ngoài phạm vi", "Không database / network / UI; không dùng mock và pytest.fixture; không mô phỏng concurrency thực tế."],
], [4.0*cm,13.4*cm])
heading("1.1. Mục tiêu thực hiện",2)
para("Bài làm chuyển 12 acceptance criteria thành test data và unit test có expected độc lập, chạy bằng pytest, xuất báo cáo v1, xác nhận lỗi ứng dụng, sửa thành v2 và chạy lại toàn bộ test để kiểm tra regression. Bộ test gồm các hàm thuần và lớp ParkingLot có state.")
heading("1.2. Cách thực hiện",2)
make_table(["Bước", "Thực hiện", "Artifact"],[
    ["1", "Đọc 12 requirements; lập test data và test conditions.", "requirement_analysis.csv; test_data.csv; test_conditions_scenarios.csv"],
    ["2", "Viết unit test theo AAA; setup/teardown và parametrize.", "test_parking.py"],
    ["3", "Chạy source gốc, giữ expected và ghi kết quả v1.", "parking_app_v1.py; reports/v1"],
    ["4", "Phân tích bốn root causes, tạo defect reports.", "DEF-01 đến DEF-04"],
    ["5", "Sửa source v2, chạy lại toàn bộ suite và mutant.", "parking_app_v2.py; reports/v2; reports/mutants"],
], [1.0*cm,7.2*cm,9.2*cm])

# 2. App overview / requirements
page_section("2. TỔNG QUAN EDUPARKING VÀ 12 REQUIREMENTS")
para("EduParking quản lý quy trình xe vào bãi (check-in), xe ra (check-out) và tính phí theo số giờ gửi. Bãi có sức chứa cố định. Biển số không hợp lệ, xe thuộc blacklist hoặc còn nợ không dưới ngưỡng cho phép sẽ bị từ chối. Thời gian vào/ra được truyền trực tiếp vào hàm để kết quả unit test ổn định.")
make_table(["Thành phần", "Hàm / phương thức", "Loại dữ liệu"],[
    ["Hàm thuần", "is_valid_plate(plate); parked_hours(time_in, time_out); parking_fee(vehicle, hours); occupancy_rate(occupied, capacity)", "Không giữ state"],
    ["ParkingLot", "can_enter(plate); check_in(plate, vehicle, time_in); check_out(plate, time_out, lost_ticket=False)", "Có state"],
    ["State cần theo dõi", "occupied; inside; debts; blacklist; revenue", "Phải kiểm trước/sau thao tác"],
], [3.2*cm,8.2*cm,6.0*cm], small=True)
heading("2.1. Danh mục 12 requirements",2)
req_rows = [
["REQ-01","Biển số đúng dạng NNL-NNNNN (2 số, 1 chữ hoa, gạch nối, 5 số), ví dụ 59A-12345."],
["REQ-02","Giờ gửi làm tròn LÊN theo giờ, tối thiểu 1 giờ; đúng 60 phút tính 1 giờ; giờ ra trước giờ vào báo INVALID_TIME."],
["REQ-03","MOTORBIKE: 5.000đ cho 4 giờ đầu, thêm 2.000đ/giờ, tối đa 30.000đ; số giờ < 1 báo INVALID_HOURS."],
["REQ-04","CAR: 20.000đ cho 2 giờ đầu, thêm 10.000đ/giờ, tối đa 200.000đ; loại xe khác báo INVALID_VEHICLE (cả khi check-in)."],
["REQ-05","Tỉ lệ lấp đầy = số xe / sức chứa × 100; sức chứa ≤ 0 báo INVALID_CAPACITY."],
["REQ-06","Được vào khi: biển số hợp lệ, không trong danh sách đen, nợ DƯỚI 100.000đ; ngược lại check-in báo NOT_ALLOWED."],
["REQ-07","Check-in thành công: ghi nhận xe, số xe trong bãi tăng 1."],
["REQ-08","Bãi đầy báo LOT_FULL; dữ liệu không đổi."],
["REQ-09","Xe đang ở trong bãi check-in lại báo ALREADY_INSIDE; số xe không đổi."],
["REQ-10","Check-out: trả về phí, số xe giảm 1, xóa xe khỏi bãi, doanh thu CỘNG DỒN."],
["REQ-11","Check-out xe không có trong bãi báo NOT_INSIDE."],
["REQ-12","Mất vé: cộng phụ thu 50.000đ vào phí VÀ vào doanh thu."],
]
make_table(["REQ ID","Acceptance criterion"],req_rows,[2.0*cm,15.4*cm],small=True)
callout("Thứ tự kiểm tra check-in theo Assignment: (1) đủ điều kiện vào → (2) loại xe hợp lệ → (3) bãi còn chỗ → (4) xe chưa ở trong bãi. Test REQ-08/09 được thiết kế để xác minh thứ tự này bằng dữ liệu có thể phân biệt các lỗi.")
add_image(ROOT/"evidence/E01_project_structure.png",width=16.0*cm,caption="Evidence E01 - Cấu trúc project local đã chuẩn bị. Đây chưa phải ảnh chụp GitHub công khai.",max_height=5.2*cm)

# 3. Test data
page_section("3. BẢNG TEST DATA POSITIVE / NEGATIVE / EDGE")
para("Bảng dữ liệu gồm 36 dòng, bảo đảm mỗi requirement có ít nhất một positive, một negative và một edge case. Expected được tính trực tiếp từ acceptance rule, không dùng kết quả code v1 làm oracle. Bộ test thực thi mở rộng thành 52 invocation nhờ parametrize.")
data_rows = [[r["requirement_id"],r["test_type"],r["input"],r["expected"],r["derivation_from_requirement"],r["assertion"]] for r in test_data]
make_table(["REQ","Loại","Input","Expected","Suy ra từ requirement","Assertion"],data_rows,
           [1.2*cm,1.35*cm,3.1*cm,2.5*cm,5.0*cm,3.25*cm],small=True)
add_image(ROOT/"evidence/E02_testdata_coverage.png",width=16.0*cm,caption="Evidence E02 - Phân loại positive / negative / edge cho toàn bộ 12 REQ.",max_height=4.8*cm)
heading("3.1. Test Condition và Test Scenario Matrix",2)
para("Mỗi REQ được chia thành ít nhất hai condition/scenario nhằm tách nhánh hợp lệ, từ chối và giá trị biên. Các mã COND và TS được lưu trong test_conditions_scenarios.csv; mapping test thực thi sang REQ/loại/status được lưu tại reports/traceability_execution_matrix.csv.")
cond_rows = [[r["requirement_id"],r["condition_id"],r["scenario_id"],r["condition_or_scenario"],r["test_classification"]] for r in cond_scen]
make_table(["REQ","Condition","Scenario","Điều kiện / tình huống","Nhóm"],cond_rows,
           [1.2*cm,2.0*cm,1.7*cm,8.9*cm,2.6*cm],small=True)

# 4. Code explanation
page_section("4. GIẢI THÍCH CODE TEST: AAA, ASSERTION, SETUP VÀ PARAMETRIZE")
heading("4.1. Arrange - Act - Assert",2)
para("Một test case tập trung vào một hành vi chính: Arrange chuẩn bị dữ liệu/state; Act gọi hàm đang kiểm thử; Assert xác minh kết quả hoặc state theo requirement. Ví dụ check-in thành công không đoán giá trị return vì Requirement chỉ nêu state sau thao tác.")
code_block("""class TestReq07SuccessfulCheckin:
    def setup_method(self):
        self.lot = ParkingLot(3)          # Arrange - state mới

    def test_positive_checkin_records_vehicle_and_increments_occupied(self):
        self.lot.check_in("59A-12345", "CAR", IN)  # Act
        assert self.lot.occupied == 1                # Assert
        assert self.lot.inside["59A-12345"] == ("CAR", IN)""",
           "Evidence E03 - Test REQ-07 minh họa AAA.")
add_image(ROOT/"evidence/E03_AAA_code.png",width=16.0*cm,caption="E03 - Code snapshot cho AAA, nội dung trích từ test_parking.py.",max_height=4.5*cm)
heading("4.2. Bốn kiểu assertion được sử dụng",2)
make_table(["Assertion", "Ví dụ", "Mục đích"],[
    ["Equality", "assert parking_fee('MOTORBIKE', 4) == 5_000", "So sánh kết quả phí với expected tính từ bảng giá."],
    ["Boolean", "assert is_valid_plate('59A-12345') is True", "Xác minh điều kiện đúng/sai."],
    ["pytest.approx", "assert occupancy_rate(1, 4) == pytest.approx(25.0)", "So sánh số thực có sai số nhỏ hợp lý."],
    ["pytest.raises(match=...)", "with pytest.raises(ValueError, match='INVALID_TIME'):", "Xác minh đúng exception và đúng mã lỗi."],
], [3.1*cm,7.0*cm,7.3*cm], small=True)
code_block("""assert parking_fee("MOTORBIKE", 4) == 5_000
assert is_valid_plate("59A-12345") is True
assert occupancy_rate(1, 4) == pytest.approx(25.0)
with pytest.raises(ValueError, match="INVALID_TIME"):
    parked_hours(IN, IN - timedelta(seconds=1))""",
           "Evidence E04 - Các assertion trong test suite.")
add_image(ROOT/"evidence/E04_assertions.png",width=16.0*cm,caption="E04 - Snapshot bốn kiểu assertion.",max_height=4.0*cm)
heading("4.3. setup_method / teardown_method và test isolation",2)
para("Các class có state từ TestReq06 đến TestReq12 tạo ParkingLot mới trong setup_method() và dọn reference trong teardown_method(). Theo pytest, setup/teardown chạy cho từng test invocation (kể cả từng bộ dữ liệu được parametrize), vì vậy không dùng chung inside, debts, blacklist hay revenue giữa các test.")
make_table(["Chỉ số", "Kết quả đo được", "Giải thích"],[
    ["Tổng test invocation", "52", "Mỗi testcase parametrize được pytest thu thập thành invocation riêng."],
    ["Stateful invocations", "20", "Các class REQ-06 đến REQ-12 có setup_method/teardown_method."],
    ["setup_method", "20 lần", "Đếm theo fixture setup do pytest tạo cho các class TestReq06...TestReq12."],
    ["teardown_method", "20 lần", "Một teardown cho mỗi invocation stateful."],
], [4.0*cm,3.0*cm,10.4*cm])
add_image(ROOT/"evidence/E05_setup_method_output.png",width=16.0*cm,caption="Evidence E05 - Output pytest --setup-show; đã lọc đúng fixture setup/teardown của bảy class stateful.",max_height=5.2*cm)
heading("4.4. Parametrize và test naming",2)
para("Trong test_parking.py có 9 hàm test dùng @pytest.mark.parametrize. Cách này tái sử dụng cùng một logic test nhưng mỗi bộ input được pytest tính là một test invocation độc lập. Tên lớp TestReqNN giúp report suy ra requirement; tiền tố test_positive_, test_negative_ và test_edge_ giúp phân loại test.")
code_block("""@pytest.mark.parametrize("minutes, expected", [(0, 1), (60, 1), (120, 2)])
def test_edge_minimum_and_exact_hour_boundaries(self, minutes, expected):
    assert parked_hours(IN, IN + timedelta(minutes=minutes)) == expected

@pytest.mark.parametrize("debt, expected", [(99_999, True), (100_000, False), (100_001, False)])
def test_edge_debt_must_be_strictly_below_limit(self, debt, expected):
    self.lot.debts[PLATE] = debt
    assert self.lot.can_enter(PLATE) is expected""",
           "Evidence E06 - Giá trị biên chính xác theo acceptance criteria.")
add_image(ROOT/"evidence/E06_parametrize.png",width=16.0*cm,caption="E06 - Parametrize được dùng cho boundary và negative input.",max_height=4.6*cm)
heading("4.5. Kiến trúc test_report.py",2)
make_table(["Hàm", "Vai trò trong pipeline"],[
    ["run_pytest", "Gọi pytest bằng đúng sys.executable; sinh junit.xml, coverage.json và pytest_log.txt. Return code 0: không có fail; 1: có fail; code khác: lỗi cấu hình cần dừng."],
    ["read_results", "Đọc từng <testcase> trong JUnit XML. <failure> → FAIL; <error> hoặc <skipped> → BLOCKED; không có node lỗi → PASS. Lớp TestReqNN map sang REQ-NN; tên test map sang positive/negative/edge."],
    ["build_report", "Tính executed, passed, failed, blocked, pass rate, req_covered, line coverage và branch coverage; tạo traceability."],
    ["draw_chart / write_dashboard", "Tạo chart.png và dashboard.html gồm traceability, kết quả và danh sách test."],
    ["write_excel", "Tạo test_report.xlsx gồm Summary, Traceability, Execution, Failures và Coverage."],
], [3.4*cm,14.0*cm], small=True)
para("Pass rate = PASS / executed × 100. req_covered = số requirement có ít nhất một test đã map / 12. Một report có pass rate cao nhưng req_covered thấp vẫn chưa thể kết luận đầy đủ coverage nghiệp vụ.")

# 5. v1
page_section("5. TEST REPORT V1 - SOURCE GỐC CHƯA SỬA")
para("Đúng thứ tự bắt buộc, source gốc được copy vào parking_app.py trước khi chạy lần đầu. Không sửa bất kỳ logic ứng dụng nào trước khi có reports/v1. Suite thu thập 52 test invocation trên 12 requirement.")
make_table(["Metric", "Kết quả v1", "Đánh giá"],[
    ["Executed", "52", "Đủ hơn mức tối thiểu 36."],
    ["PASS / FAIL / BLOCKED", "45 / 7 / 0", "7 FAIL đều có expected theo requirement và reproduced trong test."],
    ["Pass rate", "86.5%", "45 / 52 × 100."],
    ["Requirement coverage", "12/12", "Không có UNMAPPED; đủ 12 REQ."],
    ["Positive / Negative / Edge", "13 / 20 / 19", "Cả ba nhóm đều vượt ngưỡng 10."],
    ["Line / Branch coverage", "98.2% / 95.0%", "Đều vượt 95% / 90% theo Assignment."],
], [4.0*cm,3.0*cm,10.4*cm])
add_image(ROOT/"evidence/E07_v1_output.png",width=16.8*cm,caption="Evidence E07 - Console output của lần test v1; 7 failed, 45 passed.",max_height=5.3*cm)
heading("5.1. Traceability và kết quả theo requirement",2)
trace_rows = [[r["requirement"],r["description"],r["PASS"],r["FAIL"],r["BLOCKED"],r["total"],r["result"]] for r in v1_trace]
make_table(["REQ","Mô tả","PASS","FAIL","BLOCKED","Total","Result"],trace_rows,
           [1.25*cm,7.35*cm,1.0*cm,1.0*cm,1.35*cm,1.0*cm,1.45*cm],small=True)
add_image(ROOT/"reports/v1/chart.png",width=16.4*cm,caption="Evidence E08 - Biểu đồ kết quả v1 theo requirement và phân loại test.",max_height=7.1*cm)
heading("5.2. Bảy test invocation FAIL",2)
fail_rows = [[r["test_id"],r["requirement"],r["test_name"],r["message"][:180]] for r in v1_exec if r["status"]=="FAIL"]
make_table(["Test ID","REQ","Test name","Observed failure"],fail_rows,
           [1.35*cm,1.2*cm,7.5*cm,7.3*cm],small=True)
callout("Đối với mỗi FAIL, đã kiểm tra lại expected, chạy độc lập trên state mới và đối chiếu source. Bảy FAIL gom thành bốn root causes; không sửa expected để tăng số PASS.")

# 6 Defects
page_section("6. DEFECT REPORT VÀ ROOT-CAUSE ANALYSIS")
para("Bốn defect được xác nhận từ v1. Test ID, expected/actual, file, dòng code và state đều được ghi lại. Các lỗi không phải do test setup vì chạy riêng từng case vẫn tái hiện và expected khớp acceptance criterion.")
heading("DEF-01 - Làm tròn sai khi thời gian là bội số chính xác của 60 phút",2)
make_table(["Field","Nội dung"],[
    ["Trace","REQ-02; TC-013 và TC-014; TestReq02ParkedHours.test_edge_minimum_and_exact_hour_boundaries"],
    ["Reproduce","time_in=08:00; time_out=09:00 và 10:00. Chạy parked_hours(time_in, time_out)."],
    ["Expected","60 phút → 1 giờ; 120 phút → 2 giờ theo REQ-02."],
    ["Actual","60 phút → 2 giờ; 120 phút → 3 giờ."],
    ["Root cause","parking_app_v1.py:20 dùng `minutes // 60 + 1`; cộng thêm 1 kể cả khi chia hết cho 60."],
    ["Severity / Priority","Major / P1 - số giờ tính thừa có thể làm tăng phí gửi xe ở mốc đúng giờ."],
    ["Fix & Regression","Dùng `max(1, (minutes + 59) // 60)`; regression TC-013/014 và toàn bộ REQ-02/REQ-03/REQ-04/REQ-10/REQ-12."],
], [3.1*cm,14.3*cm], small=True)
code_block("""# v1 - sai ở mốc chia hết 60
return minutes // 60 + 1

# v2 - ceiling, nhưng vẫn tối thiểu 1 giờ
return max(1, (minutes + 59) // 60)""", "DEF-01: parking_app_v1.py:20 → parking_app_v2.py:20")
heading("DEF-02 - Nợ đúng 100.000đ vẫn được vào",2)
make_table(["Field","Nội dung"],[
    ["Trace","REQ-06; TC-035 và TC-039; TestReq06EntryEligibility"],
    ["Reproduce","Đặt debts['59A-12345']=100000; gọi can_enter() và check_in()."],
    ["Expected","False; check_in báo NOT_ALLOWED; state occupied/inside/revenue không đổi. Rule là nợ DƯỚI 100.000đ."],
    ["Actual","can_enter trả True; check_in không ném NOT_ALLOWED và có thể cho xe vào."],
    ["Root cause","parking_app_v1.py:52 dùng `<= DEBT_LIMIT`; cần bất đẳng thức nghiêm `<`."],
    ["Severity / Priority","Major / P1 - xe ở ngưỡng nợ bị cấm vẫn có thể vào bãi."],
    ["Fix & Regression","Đổi `<=` thành `<`; chạy lại các ca debt=99.999, 100.000, 100.001 và cả check-in bị từ chối."],
], [3.1*cm,14.3*cm], small=True)
code_block("""# v1
and self.debts.get(plate, 0) <= DEBT_LIMIT

# v2
and self.debts.get(plate, 0) < DEBT_LIMIT""", "DEF-02: parking_app_v1.py:52 → parking_app_v2.py:52")
heading("DEF-03 - Check-in trùng làm tăng occupied dù báo ALREADY_INSIDE",2)
make_table(["Field","Nội dung"],[
    ["Trace","REQ-09; TC-044; TestReq09AlreadyInside.test_negative_duplicate_checkin_raises_and_keeps_occupied_unchanged"],
    ["Reproduce","Capacity=3; check-in 59A-12345 một lần (occupied=1); check-in lại cùng plate."],
    ["Expected","ALREADY_INSIDE; occupied vẫn 1; inside không đổi."],
    ["Actual","Exception ALREADY_INSIDE được ném nhưng occupied tăng từ 1 lên 2."],
    ["Root cause","parking_app_v1.py:61 tăng occupied trước khi kiểm tra plate đã có trong inside ở dòng 62-63."],
    ["Severity / Priority","Critical / P0 - số lượng xe trong bãi lệch với danh sách xe thực tế, có thể làm bãi bị báo đầy giả."],
    ["Fix & Regression","Chuyển duplicate guard lên trước `occupied += 1`, vẫn sau kiểm tra capacity theo thứ tự được Assignment quy định."],
], [3.1*cm,14.3*cm], small=True)
heading("DEF-04 - Phụ thu mất vé không được cộng vào doanh thu",2)
make_table(["Field","Nội dung"],[
    ["Trace","REQ-12; TC-051 và TC-052; TestReq12LostTicket"],
    ["Reproduce","Check-in MOTORBIKE; check-out với lost_ticket=True."],
    ["Expected","Fee = base fee + 50.000đ; revenue tăng bằng toàn bộ fee đó."],
    ["Actual","Fee trả về 55.000đ nhưng revenue chỉ tăng 5.000đ."],
    ["Root cause","parking_app_v1.py:71 cộng revenue trước, sau đó dòng 73 mới cộng LOST_TICKET vào fee."],
    ["Severity / Priority","Major / P1 - doanh thu ghi nhận thấp hơn số tiền cần thu."],
    ["Fix & Regression","Cộng surcharge vào fee trước, sau đó `self.revenue += fee`; chạy lại ca mất vé và không mất vé."],
], [3.1*cm,14.3*cm], small=True)
code_block("""# v1
self.revenue += fee
if lost_ticket:
    fee += LOST_TICKET

# v2
if lost_ticket:
    fee += LOST_TICKET
self.revenue += fee""", "DEF-04: parking_app_v1.py:71-73 → parking_app_v2.py:71-73")
add_image(ROOT/"evidence/E09_defect_source.png",width=16.2*cm,caption="Evidence E09 - Các đoạn source v1 tương ứng với bốn root causes.",max_height=6.0*cm)

# 7 Fix and v2
page_section("7. FIX & REGRESSION - TEST REPORT V2 VÀ SO SÁNH")
para("Sau khi xác nhận defect, source được sửa riêng trong parking_app_v2.py. parking_app_v1.py vẫn giữ nguyên làm bằng chứng lần chạy đầu. Expected trong test_parking.py không thay đổi. run_project.py khôi phục v1, chạy report, rồi copy v2 và chạy lại toàn bộ 52 test.")
make_table(["Defect","Sửa trong v2","REQ bị regression"],[
    ["DEF-01","Tính ceiling số phút / 60 và đảm bảo tối thiểu 1 giờ.","REQ-02,03,04,10,12"],
    ["DEF-02","Điều kiện nợ đổi từ `<=` sang `< DEBT_LIMIT`.","REQ-06,07,08,09"],
    ["DEF-03","Kiểm tra plate duplicate trước khi tăng occupied.","REQ-07,08,09"],
    ["DEF-04","Tính surcharge trước khi ghi nhận revenue.","REQ-10,12"],
], [2.2*cm,8.4*cm,6.8*cm])
heading("7.1. Kết quả v2",2)
make_table(["Metric","v1","v2","Thay đổi"],[
    ["Executed","52","52","Chạy lại toàn bộ suite"],
    ["PASS","45","52","+7"],
    ["FAIL","7","0","Tất cả defect được sửa"],
    ["BLOCKED","0","0","Không có test bị skip/error"],
    ["Pass rate","86.5%","100%","Tăng 13.5 điểm phần trăm"],
    ["REQ covered","12/12","12/12","Giữ đầy đủ traceability"],
    ["Line coverage","98.2%","100%","Tăng 1.8 điểm phần trăm"],
    ["Branch coverage","95.0%","100%","Tăng 5 điểm phần trăm"],
], [3.6*cm,2.5*cm,2.5*cm,8.8*cm])
add_image(ROOT/"evidence/E10_v2_output.png",width=16.5*cm,caption="Evidence E10 - Kết quả regression v2, 52 passed.",max_height=3.6*cm)
add_image(ROOT/"reports/v2/chart.png",width=16.4*cm,caption="Biểu đồ Test Report v2: 12/12 requirements không còn FAIL/BLOCKED.",max_height=7.0*cm)
callout("Regression được chạy toàn bộ 52 test invocation, không chỉ chạy lại bảy test đã FAIL. Kết quả reports/v2 là 52 PASS / 0 FAIL / 0 BLOCKED.", fill=colors.HexColor("#EAF4EE"), border=colors.HexColor("#B7D7C2"))

# 8 coverage and mutants
page_section("8. COVERAGE VÀ MUTATION TESTING")
heading("8.1. Coverage",2)
para("Coverage đo mức độ dòng lệnh và nhánh đã được test thực thi. Assignment đặt ngưỡng Line ≥ 95% và Branch ≥ 90% trên parking_app.py. v1 có line 98.2% / branch 95.0%; v2 có line 100% / branch 100%.")
make_table(["Version","Statements","Covered lines","Line %","Branches","Covered branches","Branch %","Đạt ngưỡng"],[
    ["v1","56","55","98.2%","20","19","95.0%","Có"],
    ["v2","56","56","100%","20","20","100%","Có"],
], [1.4*cm,1.8*cm,2.2*cm,1.6*cm,1.8*cm,2.8*cm,1.8*cm,2.0*cm],small=True)
para("Coverage không chứng minh expected đã đúng hoặc nghiệp vụ không còn lỗi. Ví dụ một test có thể gọi hàm parking_fee() ở các giá trị dưới mức trần, làm dòng return được cover nhưng không xác minh hành vi chạm trần. Vì vậy cần thêm boundary test và mutation testing.")
heading("8.2. Mutation testing trên v2",2)
make_table(["Mutant","Thay đổi giả lập","Kết quả","Test phát hiện"],[
    ["M1","Đổi debt `<` thành `<=`.","KILLED","REQ-06 - debt = 100.000đ"],
    ["M2","Trở lại công thức làm tròn `minutes // 60 + 1`.","KILLED","REQ-02 - đúng 60 / 120 phút"],
    ["M3","Bỏ mức trần phí (`return fee`).","KILLED","REQ-03 / REQ-04 - giờ 17 / 21"],
    ["M4","Tăng occupied trước duplicate guard.","KILLED","REQ-09 - state snapshot sau duplicate check-in"],
    ["M5","Ghi revenue trước khi cộng phụ thu mất vé.","KILLED","REQ-12 - lost_ticket fee vs revenue"],
], [1.5*cm,6.6*cm,1.8*cm,6.7*cm],small=True)
add_image(ROOT/"evidence/E11_mutants.png",width=16.0*cm,caption="Evidence E11 - 5/5 mutants bị bộ test v2 phát hiện.",max_height=4.0*cm)
callout("Mutant KILLED nghĩa là test suite phát hiện được thay đổi sai. Không có mutant sống trong năm phép thử này; điều đó chưa có nghĩa là mọi biến thể lỗi có thể có đều đã được kiểm tra.")

# 9 Problem solving
page_section("9. PROBLEM SOLVING - TÌNH HUỐNG TỪ EDUPARKING")
heading("9.1. Miễn phí 15 phút đầu",2)
para("Đây là thay đổi mới, chưa nằm trong 12 REQ gốc. Cần BA xác nhận liệu 15 phút được miễn tính cho cả MOTORBIKE và CAR, áp dụng trước hay sau mức tối thiểu 1 giờ và có được miễn mỗi lần vào hay không. Nếu hiểu “không quá 15 phút” là miễn phí, cần phân biệt 15 phút đúng và 15 phút + 1 giây.")
make_table(["Test bổ sung","Input","Expected theo giả định cần BA xác nhận","Evidence"],[
    ["PS1-01","duration=15 phút","Fee=0 nếu quy định miễn phí bao gồm đúng 15 phút.","time_in/time_out; fee returned; revenue delta"],
    ["PS1-02","duration=15 phút 1 giây","Không còn miễn; nếu vẫn theo quy tắc làm tròn giờ thì tính ít nhất 1 giờ và áp dụng bảng giá.","Số phút đã tính; rounded hours; fee"],
    ["PS1-03","duration=16 phút và 60 phút","So sánh phí sau khi xác định ưu tiên giữa grace period và min 1 hour.","Expected do BA ký xác nhận; output + revenue"],
], [2.1*cm,3.0*cm,7.3*cm,5.2*cm],small=True)
para("Hàm bị ảnh hưởng: parked_hours() và parking_fee(), có thể check_out() nếu rule miễn phí phải đồng bộ với revenue. Rủi ro là miễn phí sai ở mốc 15 phút hoặc mức trần bị áp dụng trước/sau grace period không nhất quán.")
heading("9.2. Biển số được nhập chữ thường",2)
para("REQ-01 chỉ chấp nhận một chữ cái in hoa; requirement chưa nói hệ thống có tự chuẩn hóa input hay không. Cần hỏi BA: hệ thống từ chối `59a-12345` hay chuyển thành `59A-12345` trước khi lưu và lookup? Nếu chọn chuẩn hóa, check-in và check-out phải dùng cùng một canonical form.")
make_table(["Test","Quyết định strict validation","Quyết định normalize"],[
    ["PS2-01: check-in `59a-12345`","Expected False / NOT_ALLOWED.","Expected canonical plate `59A-12345` được lưu."],
    ["PS2-02: check-out nhập `59A-12345` sau check-in chữ thường","Không thể phát sinh entry từ lowercase; check-out trả NOT_INSIDE.","Lookup thành công vì cả hai được chuẩn hóa giống nhau."],
], [3.2*cm,7.1*cm,7.3*cm],small=True)
para("Hàm bị ảnh hưởng: is_valid_plate(), can_enter(), check_in() và check_out(). Nếu chỉ chuẩn hóa ở một điểm, inside có thể lưu key khác với key khi lookup, dẫn đến không tìm được xe.")
heading("9.3. Check-out với giờ ra sai",2)
para("parking_app_v2.py gọi parked_hours() trước khi ghi revenue, xóa plate và giảm occupied. Vì vậy khi time_out < time_in, INVALID_TIME phải được ném ra và toàn bộ state giữ nguyên: xe vẫn trong inside, occupied giữ nguyên, revenue không đổi.")
make_table(["Test","Input / setup","Expected state sau lỗi","Assertion / evidence"],[
    ["PS3-01","Đưa xe vào lúc 08:00; checkout 07:59.","INVALID_TIME; occupied=1; plate còn trong inside; revenue=0.","pytest.raises(match='INVALID_TIME') + snapshot before/after"],
    ["PS3-02","Đưa xe vào lúc 08:00; checkout 07:00.","Kết quả giống PS3-01; không xóa xe hoặc ghi nhận doanh thu.","Ghi thời gian; inside; occupied; revenue"],
], [2.0*cm,4.2*cm,6.3*cm,5.1*cm],small=True)
heading("9.4. Test phụ thuộc thứ tự",2)
para("Nguyên nhân thường gặp là dùng chung ParkingLot, dictionary hoặc set ở cấp module/class, hoặc một test thay đổi state nhưng không tạo lại dữ liệu. Cách tìm: chạy test riêng lẻ; chạy cả module; chạy lặp; so sánh thứ tự thu thập và state trước test. Cách sửa: tạo object mới trong setup_method(), tránh mutate global và dùng teardown_method() chỉ để dọn state thuộc instance.")
make_table(["Test","Cách thực hiện","Expected"],[
    ["PS4-01","Chạy TestReq09AlreadyInside riêng lẻ 3 lần.","Mỗi lần state ban đầu occupied=1 do setup; sau test teardown không ảnh hưởng lượt sau."],
    ["PS4-02","Chạy toàn bộ suite và chạy riêng từng class theo thứ tự khác.","52 test vẫn cho cùng PASS/FAIL; v2 không đổi kết quả theo thứ tự."],
], [2.1*cm,7.4*cm,8.1*cm],small=True)
heading("9.5. Đổi giá CAR thành 25.000đ cho 2 giờ đầu, trần 250.000đ",2)
para("Change impact trực tiếp là REQ-04, PRICE['CAR'], test_data.csv và các test boundary CAR. Công thức mới: 25.000đ cho 2 giờ đầu, thêm 10.000đ/giờ, trần 250.000đ. Trần mới chạm tại 25 giờ: 25.000 + 23×10.000 = 255.000, bị cap xuống 250.000; 24 giờ = 245.000.")
make_table(["Test","Input","Expected"],[
    ["PS5-01","CAR 2h","25.000đ"],
    ["PS5-02","CAR 3h","35.000đ"],
    ["PS5-03","CAR 24h / 25h / 26h","245.000đ / 250.000đ / 250.000đ"],
], [2.2*cm,5.3*cm,10.1*cm])
para("Cập nhật REQ-04, bảng test data, các test của TestReq04CarFee, source PRICE và report version mới. Regression thêm cả check_in loại xe và check_out để xác nhận sửa bảng giá không ảnh hưởng luồng trạng thái.")
heading("9.6. Gửi xe qua đêm nhiều ngày - mức trần theo lượt hay theo ngày?",2)
para("Requirement nói mức trần nhưng chưa nêu trần tính theo một lượt gửi hay từng ngày lịch. Cần hỏi BA: xe gửi liên tục 48 giờ có trả tối đa 30.000đ một lần hay áp dụng 30.000đ/ngày? Ngày lẻ được tính theo 24 giờ hay ngày lịch? Có reset giá khi qua 00:00 không?")
make_table(["Test","Nếu cap theo lượt","Nếu cap theo ngày (giả định 24h/ngày)"],[
    ["PS6-01: MOTORBIKE 48h","30.000đ (một lượt chạm cap).","60.000đ (2 ngày × 30.000đ)."],
    ["PS6-02: MOTORBIKE 25h","30.000đ (một lượt).","Cần BA xác nhận 25h tính 2 ngày hay 1 ngày + 1h; có thể là 60.000đ nếu làm tròn mỗi ngày."],
], [3.1*cm,6.4*cm,8.1*cm],small=True)
para("Hàm parking_fee() hiện nhận `hours` và cap theo mỗi lần gọi nên chưa thể đại diện rõ chính sách tính theo ngày. Có thể cần thay đổi signature hoặc tách tính phí theo từng ngày. Không tự chọn expected khi BA chưa chốt.")
heading("9.7. Report 100% PASS nhưng chỉ có 9/12 REQ covered",2)
para("Không đủ điều kiện kết luận sẵn sàng phát hành. Pass rate chỉ phản ánh test đã chạy; ba REQ không được kiểm thử vẫn là coverage gap. Summary cần phân biệt pass_rate và req_covered, đồng thời release gate yêu cầu đủ 12/12 requirement bắt buộc, không có critical/high defect mở, coverage đạt ngưỡng và phần chưa test có đánh giá rủi ro.")
make_table(["Test gate","Dữ liệu","Expected"],[
    ["PS7-01","100% PASS, req_covered=9/12.","Overall result NOT READY / BLOCKED vì thiếu 3 requirement."],
    ["PS7-02","100% PASS, req_covered=12/12, line/branch đủ ngưỡng, không còn defect critical.","Có thể chuyển sang bước review release; vẫn cần acceptance của người có thẩm quyền."],
], [3.0*cm,6.0*cm,8.6*cm],small=True)
heading("9.8. Coverage 100% nhưng mutant bỏ mức trần vẫn sống",2)
para("Line coverage 100% chỉ nói các dòng được thực thi, không chứng minh assertion đã kiểm mức trần. Nếu test chỉ dùng hours=4 hoặc 5, dòng trả fee có thể được cover dù bỏ `min(fee, cap)` không bị phát hiện. Cần kiểm boundary ngay trước và tại/sau cap.")
make_table(["Test bổ sung","Input","Expected"],[
    ["PS8-01","parking_fee('MOTORBIKE',16)","29.000đ - trước cap"],
    ["PS8-02","parking_fee('MOTORBIKE',17)","30.000đ - chạm cap; mutant bỏ cap phải FAIL"],
    ["PS8-03","parking_fee('CAR',21)","200.000đ - cap CAR"],
], [3.1*cm,6.3*cm,8.2*cm],small=True)
para("Trong bộ mutant v2 hiện tại, M3 bỏ mức trần đã bị KILLED nhờ các edge tests REQ-03 và REQ-04.")

# 10 Interview
page_section("10. INTERVIEW QUESTIONS VÀ CODE REVIEW CASES")
interviews = [
("1. Test Pyramid gồm những tầng nào? Vì sao unit test nên nhiều nhất?","Thông thường gồm Unit ở đáy, Integration/API ở giữa và UI/System end-to-end ở đỉnh. Unit test chạy nhanh, ổn định, khoanh vùng lỗi tốt nên có thể chạy nhiều; UI test tốn thời gian và dễ phụ thuộc môi trường nên nên ít hơn."),
("2. Ice-cream Cone là gì và gây hậu quả gì?","Đây là cách phân bổ ngược: quá nhiều UI/end-to-end test, ít unit test. Kết quả là suite chạy chậm, flaky, lỗi khó khoanh vùng và chi phí bảo trì cao."),
("3. Unit test khác API test và UI test thế nào?","Unit test gọi thẳng một hàm như parking_fee() hoặc check_in() trong process. API test gửi request qua interface service; UI test thao tác trên giao diện người dùng và kiểm tra cả nhiều lớp phía dưới."),
("4. Arrange-Act-Assert là gì? Vì sao một test chỉ nên có một Act?","Arrange chuẩn bị input/state, Act gọi hành vi cần kiểm, Assert so expected. Một Act chính giúp test có mục tiêu rõ và khi FAIL dễ biết thao tác nào gây ra lỗi."),
("5. Thế nào là tên test tốt? Sửa test1, test_ok.","Tên tốt nêu điều kiện và hành vi, ví dụ `test_edge_exactly_60_minutes_counts_as_one_hour` hoặc `test_negative_duplicate_checkin_keeps_occupied_unchanged`. `test1` và `test_ok` không cho biết mục đích."),
("6. Assertion FAIL thì các dòng sau trong cùng test có chạy không?","Không. Assertion raise AssertionError, pytest dừng phần còn lại của test function và ghi nhận FAIL; các test function khác vẫn tiếp tục chạy."),
("7. Vì sao không so sánh float bằng ==? Tiền nên dùng kiểu gì?","Float dùng biểu diễn nhị phân nên một số thập phân có thể không biểu diễn chính xác; dùng pytest.approx cho số đo thực. Tiền nên dùng Decimal hoặc số nguyên đơn vị nhỏ nhất (đồng) để tránh sai số."),
("8. pytest.raises có match khác gì không có match?","`pytest.raises(ValueError)` chỉ xác nhận loại exception. `match='INVALID_TIME'` còn kiểm tra nội dung message, giúp xác nhận đúng lỗi nghiệp vụ thay vì bắt nhầm ValueError khác."),
("9. assert x is True khác assert x thế nào?","`assert x` kiểm tra truthy; `assert x is True` yêu cầu đúng object boolean True. Dùng `is True` khi contract yêu cầu boolean cụ thể, không chỉ một giá trị truthy."),
("10. Setup và teardown chạy khi nào? Teardown có chạy khi test FAIL không?","setup_method chạy trước từng test method; teardown_method chạy sau khi test kết thúc, kể cả test FAIL do assertion thông thường. Nếu setup bị lỗi thì teardown có thể không được gọi cho phần setup chưa hoàn tất."),
("11. Test isolation là gì? Dấu hiệu mất isolation?","Mỗi test bắt đầu từ state độc lập và không bị ảnh hưởng bởi test khác. Dấu hiệu: chạy riêng thì PASS nhưng chạy cả suite lại FAIL, kết quả phụ thuộc thứ tự hoặc state trước test không còn như dự kiến."),
("12. Parametrize khác vòng lặp for trong test ở điểm nào?","Parametrize tạo nhiều test invocation riêng, mỗi bộ dữ liệu có ID/status/report riêng. Vòng lặp for thường gom nhiều lần kiểm tra vào một test; một assertion fail có thể làm bỏ qua các vòng sau."),
("13. Phân biệt positive, negative, edge với parking_fee.","Positive: MOTORBIKE 5h ra 7.000đ. Negative: hours=0 phải INVALID_HOURS. Edge: 16h ra 29.000đ và 17h chạm cap 30.000đ."),
("14. Boundary Value Analysis và Equivalence Partitioning giúp viết unit test ra sao?","BVA chọn giá trị ngay dưới, tại và ngay trên ranh giới, ví dụ 16/17 giờ ở cap. Equivalence Partitioning chia input thành nhóm có cùng quy tắc, ví dụ vehicle hợp lệ MOTORBIKE/CAR và nhóm không hỗ trợ."),
("15. Vì sao phải kiểm tra state khi thao tác bị từ chối?","Thông báo lỗi đúng chưa đủ. Ví dụ duplicate check-in có thể ném ALREADY_INSIDE đúng nhưng occupied vẫn tăng; nếu chỉ check exception, defect state sẽ bị bỏ sót."),
("16. Line coverage và branch coverage khác nhau thế nào?","Line coverage đo số dòng statement đã chạy; branch coverage đo các hướng quyết định như True/False đã được đi qua. Một dòng if có thể được chạy nhưng chỉ một nhánh được kiểm."),
("17. Coverage 100% có bảo đảm hết lỗi không?","Không. Coverage không xác nhận expected đúng hay assertion đủ mạnh. Mutant bỏ mức trần có thể sống nếu test chưa dùng dữ liệu vượt cap dù dòng fee đã được chạy."),
("18. Mutant bị killed nghĩa là gì? Mutant tương đương là gì?","Mutant bị killed khi test suite phát hiện thay đổi sai và có test FAIL. Mutant tương đương tạo hành vi quan sát được giống bản gốc trong mọi input liên quan nên test không thể phân biệt."),
("19. FAIL do ứng dụng và FAIL do test: phân biệt bằng cách nào?","Kiểm tra expected có căn cứ requirement không, fixture/precondition đúng không, chạy riêng có tái hiện không, rồi đối chiếu actual và state với source. Nếu expected sai hoặc setup sai thì chưa thể kết luận defect ứng dụng."),
("20. Nguyên tắc FIRST gồm gì? Bài này đáp ứng ra sao?","Fast, Independent, Repeatable, Self-validating, Timely. Suite chạy nhanh; setup_method tạo state riêng; dữ liệu thời gian cố định; assertion tự kết luận; test được viết cùng lúc phân tích requirement và sửa defect."),
]
for q,a in interviews:
    heading(q,3); para(a)
heading("10.1. Code Interview A - Test không bao giờ đỏ",2)
para("Đoạn try/except cũ có thể PASS khi `parking_fee('TRUCK',1)` không ném lỗi vì nếu không có exception thì test function kết thúc bình thường, không có assertion nào thất bại. Cách đúng là dùng pytest.raises và match đúng mã lỗi.")
code_block("""def test_negative_unknown_vehicle_is_rejected():
    with pytest.raises(ValueError, match="INVALID_VEHICLE"):
        parking_fee("TRUCK", 1)""", "A - Expected exception phải được xác minh; không tự assert True trong except.")
heading("10.2. Code Interview B - Hai lệnh trong pytest.raises",2)
para("Biển số trong đề `59A-1111` không đủ 5 chữ số nên bị NOT_ALLOWED ngay ở lần check-in đầu. Vì lệnh đầu đã ném exception trong block, lệnh thứ hai không bao giờ chạy; test chỉ xác nhận được NOT_ALLOWED chứ không xác nhận ALREADY_INSIDE. Dùng biển hợp lệ và đặt lần check-in đầu ngoài block.")
code_block("""def test_negative_same_plate_raises_already_inside():
    lot = ParkingLot(2)
    lot.check_in("59A-11111", "CAR", IN)
    before = lot.occupied
    with pytest.raises(ValueError, match="ALREADY_INSIDE"):
        lot.check_in("59A-11111", "CAR", IN)
    assert lot.occupied == before""", "B - Dữ liệu phải qua precondition trước khi kiểm tra duplicate.")
heading("10.3. Code Interview C - Expected chép lại code",2)
para("Expected không được sao chép trực tiếp công thức từ implementation vì nếu implementation sai, expected có thể sai theo và test vẫn PASS. Tính độc lập từ requirement: MOTORBIKE 6 giờ = 5.000 + (6 - 4)×2.000 = 9.000đ.")
code_block("""def test_motorbike_six_hours_costs_9000():
    # Expected tính tay từ acceptance rule, không copy formula implementation.
    assert parking_fee("MOTORBIKE", 6) == 9_000""", "C - Oracle độc lập với code được kiểm thử.")
# Keep the complete Code Review D together so the final code example is not stranded
# by itself at the top of a nearly empty page.
d_heading = Paragraph("10.4. Code Interview D - Dùng chung dữ liệu", styles["H2V"])
d_para = Paragraph(escape("Khai báo lot = ParkingLot(1) ở cấp class khiến mọi method sử dụng chung một object. Nếu test check-in chạy trước, test sau thấy occupied=1 thay vì 0. Cách sửa là tạo object mới trong setup_method()."), styles["BodyV"])
d_code = Preformatted("""class TestLot:
    def setup_method(self):
        self.lot = ParkingLot(1)

    def test_positive_check_in(self):
        self.lot.check_in("59A-12345", "CAR", IN)
        assert self.lot.occupied == 1

    def test_positive_lot_starts_empty(self):
        assert self.lot.occupied == 0""", ParagraphStyle("CodeD", fontName="DV-Mono", fontSize=7.1, leading=9.6, textColor=DARK))
d_code_table = Table([[d_code]], colWidths=[17.4*cm])
d_code_table.setStyle(TableStyle([
    ("BACKGROUND",(0,0),(-1,-1),PALE), ("BOX",(0,0),(-1,-1),0.45,MID),
    ("LEFTPADDING",(0,0),(-1,-1),7), ("RIGHTPADDING",(0,0),(-1,-1),7),
    ("TOPPADDING",(0,0),(-1,-1),6), ("BOTTOMPADDING",(0,0),(-1,-1),6),
]))
d_caption = Paragraph("D - Instance state mới được tạo cho từng test method.", styles["CodeCaptionV"])
story.append(KeepTogether([d_heading, d_para, d_code_table, d_caption, Spacer(1,5)]))

# 11 Self review continues after the code-review cases.
heading("11. TỰ ĐÁNH GIÁ VÀ CHECKLIST TRƯỚC KHI NỘP",1)
heading("11.1. Checklist theo Assignment",2)
checklist = [
("Đủ 12 REQ trong traceability, không có UNMAPPED.","Đạt - reports/v1 và reports/v2 đều 12/12."),
("Tối thiểu 36 test; ít nhất 10 positive, 10 negative, 10 edge.","Đạt - 52 test; 13 positive, 20 negative, 19 edge."),
("Không test nào thiếu assertion; test không phụ thuộc test khác.","Đạt - test có assertion; stateful tests dùng setup_method/teardown_method."),
("Có reports/v1 và reports/v2; v1 chạy trên parking_app.py chưa sửa.","Đạt - source gốc được giữ ở parking_app_v1.py."),
("Mỗi FAIL có defect report; không sửa expected để tăng PASS.","Đạt - 7 FAIL được gom thành 4 defect; expected không đổi."),
("Có bảng mutant và nhận xét.","Đạt - 5/5 mutant bị killed trên v2."),
("Trả lời đầy đủ Problem Solving và Interview.","Đạt - 8 tình huống, 20 câu hỏi, 4 code review."),
("Repository chạy được từ môi trường sạch; không chứa password/token.","Source/CSV/README/reports đã chuẩn bị; cần publish GitHub và tự xác nhận URL."),
]
make_table(["Checklist", "Kết quả / trạng thái"],checklist,[8.0*cm,9.4*cm],small=False)
heading("11.2. Tự đánh giá",2)
para("Qua bài thực hành, em nhận thấy việc viết unit test không chỉ là gọi hàm rồi so sánh kết quả trả về. Với các thao tác check-in/check-out, test cần xác minh đồng thời exception, số xe trong bãi, danh sách xe và doanh thu. Ba lỗi state quan trọng chỉ lộ ra khi có snapshot trước/sau, dù một số thông báo lỗi đã đúng.")
para("Bộ test bao phủ đủ 12 requirements và đã phát hiện bốn root causes trong source v1. Sau sửa, 52 test đều PASS và 5 mutants đều bị phát hiện. Tuy vậy, kết quả chỉ phản ánh scope unit test in-memory; chưa bao gồm concurrency, persistence/database, API/UI và hành vi khi process bị restart.")
heading("11.3. Việc cần hoàn thành trước khi gửi giảng viên",2)
for x in [
    "Điền MSSV, họ tên và lớp vào trang bìa.",
    "Tạo GitHub repository public theo GITHUB_UPLOAD_GUIDE.md, tải source, notebook, test data, reports và PDF lên.",
    "Thay dòng GitHub URL placeholder bằng URL thật và cập nhật PDF nếu cần.",
    "Mở notebook và chạy từ đầu trong môi trường mới (Jupyter/Colab) để xác nhận lại; timestamp và thời gian test có thể khác.",
    "Kiểm tra README, report và tên file theo mẫu MSSV_HoTenSinhVien_STLab03.",
]: bullet(x)
add_image(ROOT/"evidence/E12_repository_readme.png",width=16.0*cm,caption="Evidence E12 - Project tree và hướng dẫn publish; chưa phải repository URL công khai.",max_height=4.5*cm)

# Appendix: evidence mapping and repository
story.append(PageBreak())
heading("PHỤ LỤC - BẢNG ĐỐI CHIẾU EVIDENCE E01-E12",1)
evidence_rows = [
["E01","Cấu trúc source và notebook","Project tree local; đường dẫn file trong repository."],
["E02","Bảng test data 12 REQ","36 dòng test data và nhóm positive/negative/edge."],
["E03","Code AAA","Test check-in thành công: arrange / act / assert."],
["E04","Bốn kiểu assertion","Equality, boolean, pytest.approx, pytest.raises(match)."],
["E05","setup_method / teardown","20 setup và 20 teardown cho stateful class; output pytest --setup-show."],
["E06","Parametrize","9 test functions dùng parametrize; minh họa mốc 60 phút và debt boundary."],
["E07","Test Report v1 có FAIL","52 invocation: 45 PASS, 7 FAIL, 0 BLOCKED."],
["E08","Summary / Traceability / chart v1","reports/v1/test_report.xlsx, traceability.csv, chart.png."],
["E09","Expected/Actual và source defect","Bốn root causes ở parking_app_v1.py."],
["E10","Regression v2","52 PASS, 0 FAIL, 0 BLOCKED; 100% line/branch."],
["E11","Mutant table","5 mutants KILLED trên v2."],
["E12","Repository và README","Project tree local + GITHUB_UPLOAD_GUIDE; chưa public publish."],
]
make_table(["Evidence ID","Yêu cầu Assignment","Minh chứng / diễn giải"],evidence_rows,[2.0*cm,5.2*cm,10.2*cm],small=True)
heading("Cấu trúc file nộp và GitHub",2)
repo_rows = [
["parking_app.py","Phiên bản v2 đang active sau pipeline."],
["parking_app_v1.py / parking_app_v2.py","Source gốc và source sau fix để đối chiếu."],
["test_parking.py","52 test invocation; AAA, setup_method, teardown_method, parametrize."],
["test_report.py / mutant_runner.py / run_project.py","Report generator, mutation testing, pipeline tái lập."],
["test_data.csv / requirement_analysis.csv / test_conditions_scenarios.csv","Test data, phân tích requirement và traceability design."],
["MSSV_HoTenSinhVien_STLab03.ipynb","Notebook có output run đã lưu."],
["reports/v1, reports/v2, reports/mutants","Excel / CSV / HTML / XML / coverage / chart / mutant result."],
["README.md / requirements.txt / .gitignore / GITHUB_UPLOAD_GUIDE.md","Tài liệu chạy và publish repository."],
]
make_table(["File / thư mục","Vai trò"],repo_rows,[7.0*cm,10.4*cm],small=True)
para("Nguồn nội dung: STLab03 Unit Testing & Assertions (Assignment), STLab03 Unit Testing & Assertions (Instruction) - EduLibrary, notebook code đi kèm và Test Report mẫu EduLibrary. Case study và expected của báo cáo này là EduParking theo Assignment, không sao chép test của EduLibrary.","SmallV")

# Page frame

def on_page(canvas, doc):
    canvas.saveState()
    if doc.page > 1:
        canvas.setStrokeColor(MID); canvas.setLineWidth(0.45)
        canvas.line(1.55*cm, A4[1]-1.25*cm, A4[0]-1.55*cm, A4[1]-1.25*cm)
        canvas.setFont("DV-Bold",6.8); canvas.setFillColor(NAVY)
        canvas.drawString(1.55*cm, A4[1]-0.98*cm, "SOFTWARE TESTING • STLab03 - EDUPARKING / PYTEST UNIT TESTING")
        canvas.setFont("DV",6.7); canvas.setFillColor(MUTED)
        canvas.drawString(1.55*cm,0.82*cm,"STLab03 • Unit Testing & Assertions • Assignment")
        canvas.drawRightString(A4[0]-1.55*cm,0.82*cm,f"Trang {doc.page}")
        canvas.line(1.55*cm,1.05*cm,A4[0]-1.55*cm,1.05*cm)
    canvas.restoreState()

doc = SimpleDocTemplate(
    str(OUT), pagesize=A4,
    rightMargin=1.55*cm,leftMargin=1.55*cm,
    topMargin=1.55*cm,bottomMargin=1.35*cm,
    title="STLab03 - Unit Testing & Assertions - EduParking",
    author="Sinh viên",
    subject="Requirement-based Unit Testing, Test Report, Defect, Regression and Mutants"
)
doc.build(story, onFirstPage=on_page, onLaterPages=on_page)
print("Created", OUT, OUT.stat().st_size, "bytes")
