---
title: Báo cáo arXiv Reference Matching
kernelspec:
  name: python3
  display_name: Python 3
---

```{code-cell} python
:tags: [remove-cell]
import sys
from pathlib import Path
sys.path.insert(0, str(next(p for p in [Path.cwd(), *Path.cwd().parents] if (p / "myst.yml").exists()) / "m2"))
from m2data import *
from summary import *
```

Báo cáo của nhóm 3 KHDL24 cho đồ án Nhập môn Khoa học Dữ liệu (HCMUS). Phần
**Milestone 1** trình bày cách nhóm thu thập source LaTeX, metadata và
Reference của các bài arXiv trong Range được giao. Phần này gồm thống kê dữ liệu
và hiệu năng crawler, đúng các yêu cầu trong
[đề Crawling](https://hcmus-cs-ta.github.io/lab-book/intro-ds/statement/crawling/).

- Code: <https://github.com/hcmus-arxiv-reference/arxiv-reference-matching>
- Mã nguồn của báo cáo: <https://github.com/hcmus-arxiv-reference/Jupyter-Notebook-report-for-mile1>

Mọi bảng, hình và con số trong báo cáo được tính lúc build từ số liệu tổng hợp
trong `data/`. Báo cáo không chứa thông tin đăng nhập, và quá trình build không gọi mạng. Nội dung
bài báo chỉ xuất hiện ở vài dòng mẫu của các bảng dữ liệu, mỗi chuỗi cắt còn tối đa 90 ký tự, để
minh họa định dạng.

Biểu đồ là hình Plotly tương tác: rê chuột để xem số chi tiết (kèm tử số và mẫu số ở các biểu đồ tỉ lệ),
và các biểu đồ theo Range có menu **chọn Range** ở góc trên bên trái để xem riêng từng Range. Menu chạy
ngay trong trình duyệt, không cần kernel.

Phần **Milestone 2** trình bày Parser: cấu trúc chương trình, phương pháp của từng bước, số liệu
trên cả 5 Range và hiệu năng, theo các yêu cầu trong
[đề Parsing](https://hcmus-cs-ta.github.io/lab-book/intro-ds/statement/parsing/).

## Kết quả chính

```{code-cell} python
:tags: [remove-input]
headline()
```

## Đối chiếu yêu cầu của đề

Mỗi dòng là một số liệu mà đề
[Crawling](https://hcmus-cs-ta.github.io/lab-book/intro-ds/statement/crawling/) hoặc
[Parsing](https://hcmus-cs-ta.github.io/lab-book/intro-ds/statement/parsing/) yêu cầu báo cáo,
kèm kết quả cộng trên 5 Range và trang trình bày chi tiết.

```{code-cell} python
:tags: [remove-input]
requirements()
```

Các số M2 trong bảng trên và trong chương M2 là của lượt chạy ngày 30/11 (commit Parser `2ff0e3d`). Ngày 4/12
nhóm chạy lại ba Range (Minh, Liệu, Nghiêm) trên ổ phân biệt hoa thường, cùng commit, để lấy lại 6 Version mà ổ
macOS làm thiếu file. Bảng nộp trên Hugging Face (dataset public commit `4bb9919`) vì vậy có 36.554 / 38.291
Version TeX parse được (95,5%), 9.861.013 Element, 14.294.407 cạnh `hierarchy` và 1.086.705 BibTeX entry; xem
[Tích hợp và số liệu](m2/05-tich-hop.md) và [Hạn chế](m2/06-han-che.md). Ở M1, bảng `papers` có 24.977 dòng
trên 25.000 ID được giao; lý do ở [Kết quả thu thập](m1/02-ket-qua.md).

## Luồng dữ liệu

```{code-cell} python
:tags: [remove-input]
figure_caption("Luồng dữ liệu từ M1 đến M3")
```

![Sơ đồ luồng dữ liệu: arXiv và Semantic Scholar vào Engine crawl, tạo corpus thô và bảng papers, references; Parser M2 tạo elements, hierarchy, bibtex; mô hình Matching tạo predictions; sáu bảng của năm Range được gộp thành dataset Hugging Face.](images/pipeline-m1-m3.svg)

Mỗi thành viên chạy cùng codebase trên Range của mình; bước cuối gộp 6 bảng của 5 Range thành dataset nộp. Sơ đồ vẽ theo code ở commit `f1972ad` của repo code.

## Tổ chức dữ liệu

```{code-cell} python
:tags: [remove-input]
figure_caption("Sáu bảng của dataset")
```

![Sơ đồ quan hệ sáu bảng: references, elements, hierarchy, bibtex trỏ về papers qua arxiv_id; hierarchy trỏ hai lần vào elements qua element_id và parent_id; predictions ứng với một dòng bibtex qua (arxiv_id, citation_key) và lấy cand_1..cand_5 từ references.ref_arxiv_id.](images/erd-six-tables.svg)

Sơ đồ vẽ theo `src/common/schema.py` ở commit `f1972ad` của repo code. `papers` là bảng trung tâm;
`predictions` ứng với từng BibTeX entry và chọn ứng viên trong `references` của cùng bài.

## Thành viên

| Thành viên | GitHub | Range được giao | Phần phụ trách chính |
|---|---|---|---|
| Nguyễn Thành Bảo (nhóm trưởng) | `NTBao-coder` | 2508.02872–2508.07871 | Engine crawler chung, tích hợp Parser, khôi phục bibliography, dataset Hugging Face, Jupyter Book |
| Võ Nhật Liệu | `langtucod0n` | 2410.08025–2410.13024 | Parser: gom source và khung mục; mô hình xếp hạng M3 |
| Hồ Hữu Nghiêm | `hohuunghiem` | 2409.08594–2409.13593 | Parser: tách lá (câu, công thức, hình); matcher tự động và chia tập M3 |
| Đỗ Ngọc Hải | `ngochai06` | 2412.08848–2412.13847 | Parser: chuẩn hóa và BibTeX |
| Ngô Hoàng Minh | `nhminh107` | 2409.18594–2410.03024 | Parser: kiểu dữ liệu giữa các bước, xuất bảng, batch; đặc trưng hierarchy M3 |

Ở Milestone 1, mỗi thành viên tự xây một pipeline và crawl Range của mình, rồi nhóm ghép các
cách làm tốt nhất vào một Engine chung (trang *So sánh pipeline của các thành viên*). Các trang
sau gọi mỗi Range theo tên thành viên phụ trách; bảng trên cho biết dải arXiv ID của từng Range.
