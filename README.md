# Báo cáo arXiv Reference Matching (Jupyter Book 2)

Báo cáo của nhóm 3 KHDL24, build bằng [MyST / Jupyter Book 2](https://mystmd.org).
Code của dự án: <https://github.com/hcmus-arxiv-reference/arxiv-reference-matching>.

## Cấu trúc

```text
myst.yml                 # cấu hình sách và mục lục
index.md                 # trang đầu
m1/                      # Milestone 1
  01-phuong-phap.md      # nguồn dữ liệu, thiết kế crawler (chỉ văn bản)
  02-ket-qua.md          # thống kê corpus (code-cell)
  03-hieu-nang.md        # benchmark Colab (code-cell)
  04-han-che.md          # lỗi còn lại, hạn chế (code-cell)
  05-so-sanh-pipeline.md # pipeline ban đầu của từng thành viên (code-cell)
  m1data.py              # đọc data/m1/ và hàm định dạng dùng chung
m2/                      # Milestone 2 (bản sơ lược)
  01-tong-quan.md … 06-han-che.md   # mỗi bước Parser một trang, người viết gói đó hoàn thiện
  m2data.py              # đọc data/m2/, dùng lại hàm định dạng của m1data
  summary.py             # số tổng ở trang đầu (kết quả chính, đối chiếu yêu cầu đề) và đối soát số
data/table_samples.json  # vài dòng mẫu của 5 bảng cho một Publication, sinh bằng scripts/table_samples.py
data/m2/
  source_range_bao.json  # trạng thái M2.1 và Structure trên Range Bảo qua các lượt đo
  bibtex_sample.json     # số liệu BibTeX trên bộ mẫu (tự báo cáo)
  progress.json          # trạng thái từng gói
  metrics/<gói>.json     # số nghiệm thu của từng gói (chép từ repo code khi có)
  element_kinds.json     # số Element theo kind của mỗi Range, sinh bằng scripts/element_kinds.py
  sentence_cases.json    # bộ tách câu và cách tách ngây thơ trên 40 câu khó, scripts/sentence_cases.py
data/m1/
  snapshots/<member>.json                     # scripts/report_m1.py, mỗi Range một file (Engine chung)
  benchmark/<member>/benchmark_total.json     # src/merge_benchmarks.py của lượt Colab cùng Range
  benchmark/<member>/benchmark_samples_all.csv
  members/<github-username>.json              # tự báo cáo pipeline ban đầu, chỉ trang So sánh đọc
  arxiv_versions.json                         # số Version trên arXiv của từng Range, để đối chiếu
  machines.json                               # máy Colab của từng phiên benchmark, scripts/m1_machines.py
```

`<member>` là khóa trong `MEMBER_NAMES` của `m1/m1data.py` (`bao`, `minh`, `nghiem`,
`hai`, `lieu`), trùng tham số `MEMBER` của notebook Colab.

Trang có code là MyST Markdown notebook: các `{code-cell}` được chạy lúc build.
Mọi bảng, hình (Plotly, tương tác) và con số trong câu văn đều sinh từ `data/m1/`.

## Quy tắc

1. Chỉ commit số liệu tổng hợp nhỏ. Không commit `.tex`, `.bib`, archive, Parquet hay bí mật.
2. Build không gọi mạng; notebook chỉ đọc `data/m1/`.
3. Không gõ tay con số kết quả vào văn bản; viết trong code-cell.
4. Tỉ lệ luôn ghi kèm tử số và mẫu số (hàm `pt()`).
5. Mỗi trang gọi `numbering("<chương>.<trang>")` ở ô đầu; hình (`show()`) và bảng (`table(df, "chú
   thích")`, `details()`) tự được đánh số "Hình 1.3.2", "Bảng 2.5.1" theo thứ tự chạy.
6. RAM và dung lượng đĩa ghi theo MiB/GiB (2²⁰, 2³⁰ byte); kích thước source ghi theo MB (10⁶ byte).

## Cập nhật số liệu

Từ repo code:

```sh
# Thống kê corpus của một Range
python -m scripts.report_m1 --cache data/crawl-smoke \
  --output ../Jupyter-Notebook-report-for-mile1/data/m1/snapshots/<member>.json
```

Sau lượt benchmark trên Colab, notebook `notebooks/colab_m1_selftest.ipynb` xuất thư mục
`report/` đúng layout `data/m1/` ở trên (snapshot kèm khối `benchmark`, và
`benchmark/<member>/`). Chép nguyên `report/*` của từng Range vào `data/m1/`. Notebook ở tag `m1-bench-v2` chưa
ghi kích thước theo Version; muốn có bảng này, giải nén checkpoint rồi chạy lại
`scripts.report_m1` từ `main` (kèm `--member`, `--ids-file`, `--benchmark`) để ghi đè
`snapshots/<member>.json`.

Các file số liệu khác có script sinh riêng trong `scripts/`; cách chạy ghi ở docstring đầu mỗi
script (`element_kinds.py`, `hf_tables.py`, `leaves_ranges.py`, `m1_machines.py`,
`sentence_cases.py`, `table_samples.py`).

## Build cục bộ

```sh
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
myst start --execute          # xem trực tiếp tại http://localhost:3000
myst build --html --execute   # ra _build/html/
```

Workflow `.github/workflows/deploy-book.yml` build lại ở mọi pull request và
deploy lên GitHub Pages khi push vào `main`. Trong repo Settings → Pages, chọn
nguồn là **GitHub Actions**.
