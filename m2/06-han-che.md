---
title: Hạn chế và việc còn mở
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
numbering("2.8")  # Hình/Bảng 2.8.n
import plotly.express as px
```

## Hạn chế đã biết

Số đếm dưới đây cộng trên 5 Range, lấy từ log của lượt chạy cuối (xem [Tích hợp](05-tich-hop.md)).
Một Version lỗi có thể mang nhiều mã.

```{code-cell} python
:tags: [remove-input]
from collections import Counter
by = Counter()
for r in RANGES.values():
    by.update(r["failed_version_issues"])
failed = sum(r["versions_failed"] for r in RANGES.values())
md(f"- **Điều kiện chỉ biết khi biên dịch.** {so(by['unsupported_conditional'] + by['unclosed_conditional'])} "
   "Version dùng lệnh điều kiện mà bộ gom chưa đánh giá được hoặc không đóng; Parser đọc tĩnh, không chạy TeX.\n"
   f"- **Thiếu file mục.** {so(by['missing_content'])} Version gọi một file mục sau `\\begin{{document}}` "
   "mà file không có trong source; Parser báo lỗi thay vì parse thiếu mục.\n"
   f"- **`\\input` không đọc được.** {so(by['include_error'])} Version có tên file động, đường dẫn ra ngoài "
   "thư mục Version hoặc vòng lặp include.\n"
   f"- **Nhiều ứng viên file gốc.** {so(by['ambiguous_root'])} Version còn nhiều file `\\documentclass` sau "
   "luật chọn theo tiêu đề và tên file.\n"
   f"- **Lỗi khi dựng cây hoặc cú pháp TeX hỏng.** {so(by['parse_error'] + by['invalid_syntax'])} Version.\n\n"
   f"Tổng cộng {so(failed)} Version lỗi, mỗi Version có một dòng log kèm mã lý do.")
```

Parser không parse được 100% Version TeX trên dữ liệu thật. Không Version nào bị bỏ qua im lặng.

## Bibliography sau khôi phục

Phần bibliography mà M1 lọc mất đã được khôi phục có kiểm chứng (xem
[Khôi phục bibliography](055-khoi-phuc-bibliography.md)).

```{code-cell} python
:tags: [remove-input]
cov = [c for m, c in BIBCOV.items() if m in MEMBER_ORDER]
missing = sum(c["versions"]["declared_missing"] for c in cov)
recovered = sum(c["declared_missing_recovered"] for c in cov)
md(f"Trong số Version \"khai báo nhưng thiếu\", còn {pt(missing - recovered, missing)} không khôi phục "
   "được, cùng các key tác giả cite "
   "mà không có trong `.bib`.")
```

## Việc còn mở

- Lệnh điều kiện không tính được khi đọc tĩnh (`\if1\blind`, `\ifdefined`) giữ văn bản của cả hai
  nhánh, nên một số câu chứa văn bản mà bản PDF không in. Chỉ nhánh chắc chắn tắt (`\iffalse`, `\ifnum`
  với hai số cụ thể) được bỏ.
- Các Version `ambiguous_root` còn lại là trường hợp luật chọn file gốc không cho kết quả duy nhất,
  ví dụ `Manuscript1.tex` với `Manuscript2.tex`.
- Chỉ Range của Minh được đo trên Google Colab CPU (1 tiến trình, khoảng 2 giờ 54 phút);
  bốn Range còn lại chỉ có số đo trên MacBook, với 6 tiến trình.
- Ổ đĩa macOS mặc định không phân biệt hoa thường, nên Version có hai file chỉ khác hoa thường (6 Version, ví dụ
  `Complexity.tex` và `complexity.tex` của 2409.19550 v1) bị ghi `missing` ở lượt 30/11. Bảng nộp đã chạy lại trên ổ
  phân biệt hoa thường (mục [Đo trên Google Colab CPU](05-tich-hop.md#do-tren-colab)); số trên các trang M2 vẫn là
  của lượt 30/11, thiếu 6 Version này.
- Độ đúng cấp mục mới đo trên 30 Version duyệt tay trước ADR 0005 (98,3% heading, trang
  [Source và Structure](02-source-structure.md)), chưa đo lại. Chưa có nhãn tay để đo ranh giới câu.
- Bảng `bibtex` chỉ giữ entry được cite (C12, chốt 20/11; xem [Normalize và BibTeX](04-normalize-bibtex.md)).
- **Bibliography chưa đọc được.** File `.bbl` style ACM, Springer (tiêu đề trong macro riêng), amsrefs và
  `\harvarditem`, cùng các danh sách có cấu trúc hoặc gõ tay trong Version không có bibliography, chưa vào bảng
  `bibtex`; số đo và cách đã thử ở [Khôi phục bibliography](055-khoi-phuc-bibliography.md).
- **Môi trường ngoài danh sách được gom thành một Sentence.** Môi trường định lý do tác giả đặt tên
  (`prop`, `lem`, `defn`, …), `algorithm`, `widetext`, `frontmatter`, `minipage`, `tcolorbox` được giữ nguyên
  thành một lá `sentence`; câu bên trong không được tách, công thức khối và danh sách bên trong không thành
  `formula`/`itemize`, heading bên trong không vào cây. Không mất chữ. Dấu hiệu trên bảng nộp (một Sentence
  có thể thuộc nhiều nhóm): 10.804 Sentence dài hơn 2.000 ký tự, 17.108 chứa toán khối, 2.821 chứa lệnh
  heading, 13.063 chứa `\item`.
- **Danh sách chữ viết tắt của bộ tách câu hẹp.** Bộ tách câu bảo vệ các trường hợp đề nêu (`i.e.`, `e.g.`,
  `et al.`, `Fig.`, `Eq.`, số thập phân, URL), nhưng còn tách sai sau `No.`, `resp.`, `U.S.`, `Ref.` hoặc chữ cái
  đầu tên; `et al.` ở cuối câu thì không tách. Khoảng 0,41% Sentence (31.922) có dấu hiệu tách sai.
- **`\label{…}` ở đầu câu được giữ** (242.337 Sentence), vì `\label` là đích của `\ref`; nhóm chưa bỏ lệnh này.
- **Chữ đứng trước `\item` đầu tiên của một danh sách bị bỏ** và phép kiểm "không mất chữ" chưa kiểm Block
  danh sách. Rà bằng regex 17.892 danh sách (chỉ `v1`) của Range 2508.02872 cho 35 ca nghi; xem tay 5 ca đầu đều
  là định nghĩa macro, chưa xem hết 35 ca và các Version khác. Đây là lỗ hổng của phép kiểm hơn là lượng chữ mất đã đo.
- **Chẩn đoán của bước gộp BibTeX không vào output.** Bước gộp tính xung đột trường, entry trùng tiêu đề và năm, va chạm
  khóa chuẩn và `\bibitem` không đọc được, nhưng `export.json` chỉ giữ số entry và số khóa chưa resolve. Vì vậy chưa đếm
  được từ output số entry bị gộp nhầm hay bị giữ tách.
- **Khóa checkpoint không phủ hết code ảnh hưởng tới output.** Khóa resume gồm phiên bản các gói Source, Structure,
  Leaves, Normalize, BibTeX và Export, nhưng chưa gồm phiên bản bộ tách câu và hai module lọc nhiễu, đánh dấu lá.
  Sửa các phần này mà không tăng số phiên bản thì lượt resume có thể dùng lại kết quả cũ. Bảng nộp không bị ảnh hưởng: mọi
  checkpoint đều do cùng commit `2ff0e3d` ghi (lượt 30/11 chạy `--no-resume`, lượt 4/12 resume trên checkpoint của
  chính commit này).

Nhóm chốt code Parser ở commit `2ff0e3d` trước hạn nộp và không sửa các hạn chế trên: mỗi sửa đổi đổi bảng của cả
5 Range, nên phải parse lại toàn bộ, dựng lại dataset và chạy lại M3 trên bảng mới. Hướng sửa: đưa môi trường định lý vào danh sách
khối có cấu trúc, mở rộng danh sách chữ viết tắt kèm test, giữ chữ trước `\item` đầu tiên thành một lá và cho phép kiểm
"không mất chữ" xét cả Block danh sách, ghi chẩn đoán gộp BibTeX vào `export.json`, thêm các module còn thiếu vào khóa
checkpoint.
