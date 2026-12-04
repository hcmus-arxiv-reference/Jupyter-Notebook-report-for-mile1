"""Đọc số liệu Milestone 2 cho các trang báo cáo.

Chỉ đọc file trong ``data/m2/``; không gọi mạng, không đọc corpus. File chưa có thì
giá trị là ``None`` và trang ghi "chưa có số liệu" thay vì lỗi build.

- ``source_range_bao.json``: trạng thái M2.1 và Structure trên Range của Bảo qua các lượt đo
  trong lúc phát triển.
- ``bibtex_sample.json``: số liệu BibTeX trên bộ mẫu 100 Publication, đo trong lúc phát triển.
- ``metrics/<gói>.json``: số liệu nghiệm thu do lệnh đo của từng gói ghi ra
  (``export.json``: ``scripts/parse_range.py`` trên bộ mẫu 100 Publication).
- ``bib_coverage/<member>.json``: nguồn bibliography của từng Version TeX trước/sau khôi phục
  (``scripts/measure_bib_coverage.py``); ``bib_coverage/sample_before.json`` là metrics export của
  bộ mẫu khi chưa dùng sidecar, để so với ``metrics/export.json``.
- ``no_bibliography/<member>.json``: Version TeX không có bibliography, chia nhóm và tách danh sách gõ tay
  thành entry (``scripts/classify_no_bibliography.py``, repo code #107).
- ``bbl_conversion/<member>.json``: số record của mọi file ``.bbl`` trong sidecar mà bộ đọc của Parser chuyển
  thành entry (``scripts/measure_bbl_conversion.py``, repo code #107); ``rows`` chỉ giữ file chưa chuyển đủ.
- ``sentence_cases.json``: bộ tách câu và cách tách ngây thơ chấm trên 40 câu khó
  (``scripts/sentence_cases.py``).
- ``ranges/<member>.json``: metrics của ``scripts/parse_range.py --member`` trên toàn Range (có sidecar
  và root đã review), thêm ``version_status`` và ``failed_version_issues`` đếm từ ``log/versions.jsonl``.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = next(p for p in [Path.cwd(), *Path.cwd().parents] if (p / "myst.yml").exists())
sys.path.insert(0, str(ROOT / "m1"))
from m1data import ALL_RANGES, range_menu_traces, range_menu_views, RANGE_LABELS, COLOR_BASE, COLOR_MAIN, COLOR_SECOND, _load, details, figure_caption, md, numbering, pd, pt, sample_table, show, so, table  # noqa: E402,F401  (dùng lại định dạng của M1)

DATA2 = ROOT / "data" / "m2"


def load(name):
    """Nội dung ``data/m2/<name>`` hoặc ``None`` khi file chưa có."""
    path = DATA2 / name
    return _load(path) if path.exists() else None


SOURCE = load("source_range_bao.json")
LEAVES = load("leaves_ranges.json")
BIBTEX = load("bibtex_sample.json")
SENTENCE_CASES = load("sentence_cases.json")
# Số Element theo kind trong bảng elements (sau khử trùng lặp) của lượt parse cuối, mỗi Range một mục.
ELEMENT_KINDS = load("element_kinds.json")
METRICS = {p.stem: _load(p) for p in sorted((DATA2 / "metrics").glob("*.json"))}
BIBCOV = {p.stem: _load(p) for p in sorted((DATA2 / "bib_coverage").glob("*.json"))}
NOBIB = {p.stem: _load(p) for p in sorted((DATA2 / "no_bibliography").glob("*.json"))}
BBLCONV = {p.stem: _load(p) for p in sorted((DATA2 / "bbl_conversion").glob("*.json"))}
MEMBER_ORDER = ["bao", "minh", "nghiem", "hai", "lieu"]
# Báo cáo gọi Range theo tên thành viên phụ trách (cùng nhãn với chương M1).
MEMBER_NAME = dict(RANGE_LABELS)
RANGES = {m: _load(DATA2 / "ranges" / f"{m}.json") for m in MEMBER_ORDER
          if (DATA2 / "ranges" / f"{m}.json").exists()}
# Lượt đo M2 trên Google Colab CPU cho Range của Minh (bản tải về từ dataset nhóm,
# thư mục benchmarks-m2/minh/<thời điểm>/): summary, metrics, cách đo RAM, file nhập được khôi phục.
COLAB = load("colab/minh.json")
ISSUE_LABEL = {
    "ambiguous_root": "nhiều file gốc, chưa chọn được",
    "parse_error": "lỗi khi dựng cây",
    "include_error": "`\\input` không đọc được (tên động, ra ngoài thư mục, vòng lặp)",
    "missing_content": "thiếu file mục sau `\\begin{document}`",
    "root_selected_by_title": "file gốc chọn theo tiêu đề (kèm lỗi khác)",
    "unsupported_conditional": "lệnh điều kiện chưa hỗ trợ",
    "unclosed_conditional": "lệnh điều kiện không đóng",
    "invalid_syntax": "cú pháp TeX hỏng",
    "publication_error": "lỗi cấp Publication",
    "missing_root": "không có file gốc",
}


def tex_versions(run):
    """Mẫu số của tỉ lệ ``ready``: Version có TeX (không tính ``empty_non_tex``)."""
    return run["ready"] + run["needs_review"] + run["error"]


def pending(path):
    """Câu báo thiếu file số liệu ``data/m2/<path>``."""
    md(f"*Chưa có `data/m2/{path}`. Phần này sẽ sinh bảng và hình khi file có mặt.*")
