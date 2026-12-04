---
title: Khôi phục bibliography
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
numbering("2.6")  # Hình/Bảng 2.6.n
```

Trang này trình bày cách nhóm xử lý các Version có trích dẫn mà corpus M1 không có file bibliography để đọc.
Nếu bỏ qua, bảng `bibtex` mất phần lớn entry của khoảng một phần sáu số Version. Thầy đã trả lời hai câu về
trường hợp này: với `.bbl`, nhóm thử chuyển ngược về BibTeX, không được thì ghi chú lại (hỏi đáp M1, câu 18);
entry chuyển được ghi thẳng vào bảng `bibtex`, còn file không chuyển được thì ghi các cách đã thử vào Book
(tab Book, câu 2). Nhóm làm theo hướng đó, và làm thêm hai việc: kiểm SHA-256 của archive tải lại với receipt
của M1, và để `.bib/.bbl` ở thư mục sidecar riêng thay vì sửa `raw/`. Với bài tác giả gõ References bằng tay
(hỏi đáp M1, câu 25), thầy dặn thử xử lý rồi ghi lại hướng đã thử và kết quả; phần này ở mục
[Version không có bibliography](#version-khong-co-bibliography).

## Vấn đề

Đề Crawling yêu cầu chỉ giữ file `.tex` và `.bib` của mỗi Version. Nhưng arXiv biên dịch bằng file
`.bbl` đã dịch sẵn, nên nhiều tác giả chỉ nộp `.bbl`, hoặc nộp `.bib` mang tên khác với tên khai báo.
Những Version này vẫn có `\cite`, còn corpus M1 không có danh mục tham khảo nào để đọc. Key được cite
khi đó không có entry. Bước BibTeX ghi các key này vào `unresolved_keys` với lý do `missing_entry`
(hợp đồng dữ liệu mục 4.2), thay vì tạo entry giả.

Phân tích 985 key `missing_entry` trên bộ mẫu 100 Publication: 980 key nằm ở Version khai báo
`.bib`/`.bbl` mà corpus không có, 5 key là lỗi của tác giả, không key nào do Parser đọc sót.

## Cách làm

1. **Chỉ tải lại phần cần.** `scripts/recover_bibtex_sources.py --all` chạy bộ gom file của Parser trên
   từng Version. Chỉ Version có đường biên dịch khai báo bibliography mà thiếu file mới được tải lại
   archive gốc từ `export.arxiv.org` (cùng quy tắc lịch sự của M1).
2. **Kiểm chứng với M1.** Mọi file `.tex/.bib` trong receipt `source.json` của M1 phải khớp SHA-256 với
   archive tải lại. Archive đã đổi thì Version bị ghi `archive_mismatch`, không dùng.
3. **Sidecar, không sửa corpus.** Chỉ `.bib/.bbl` được chép ra thư mục riêng, kèm `manifest.json`
   (SHA-256 của receipt, archive và từng file). `raw/` của M1 giữ nguyên đúng như đề yêu cầu.
4. **Parser kiểm lại trước khi đọc.** `parse_range.py --supplement-dir` kiểm manifest, rồi mới bổ sung
   bibliography. Digest của sidecar nằm trong khóa checkpoint, nên kết quả có và không có sidecar không
   lẫn vào nhau; Version dùng sidecar mang mã `bibliography_recovered` trong log.
5. **Chạy được cả Range.** Có resume; Version lỗi (HTTP, mạng, archive không phải tar, Source/Structure
   từ chối) được ghi trạng thái rồi chạy tiếp, không dừng cả Range.

## Kết quả

Phân loại mọi Version TeX theo nguồn bibliography, bằng quét tĩnh bỏ qua comment
(`scripts/measure_bib_coverage.py`). "Khai báo nhưng thiếu" là Version có `\bibliography`,
`\addbibresource` hoặc `\input{….bbl}` mà không có `.bib` hay `\bibitem` nào trong corpus.

```{code-cell} python
:tags: [remove-input]
rows, tot = [], {"tex": 0, "missing": 0, "recovered": 0}
for m in MEMBER_ORDER:
    c = BIBCOV.get(m)
    if c is None:
        continue
    v = c["versions"]
    tot["tex"] += c["tex_versions"]; tot["missing"] += v["declared_missing"]
    tot["recovered"] += c["declared_missing_recovered"]
    rows.append({
        "Range": MEMBER_NAME[m],
        "Version TeX": so(c["tex_versions"]),
        "Khai báo nhưng thiếu": pt(v["declared_missing"], c["tex_versions"]),
        "Đã khôi phục": f"{so(c['declared_missing_recovered'])} ({pt(c['declared_missing_recovered'], v['declared_missing'])})",
    })
if rows:
    if len(rows) == len(MEMBER_ORDER):
        rows.append({"Range": "**Tổng**", "Version TeX": so(tot["tex"]),
                     "Khai báo nhưng thiếu": pt(tot["missing"], tot["tex"]),
                     "Đã khôi phục": f"{so(tot['recovered'])} ({pt(tot['recovered'], tot['missing'])})"})
    table(pd.DataFrame(rows), "Version khai báo bibliography nhưng thiếu file, và số đã khôi phục")
else:
    md("*Chưa có `data/m2/bib_coverage/<member>.json`.*")
```

Trên bộ mẫu 100 Publication, cùng code Parser, chỉ khác có hay không có sidecar:

```{code-cell} python
:tags: [remove-input]
before, after = BIBCOV.get("sample_before"), METRICS.get("export")
if before is not None and after is not None and after.get("bibliography_supplement"):
    def row(label, key):
        return {"Chỉ số": label, "Không có sidecar": so(before[key]), "Có sidecar": so(after[key])}
    table(pd.DataFrame([
        row("Key cite không có entry (`missing_entry`)", "bibtex_unresolved_keys"),
        row("Entry trong bảng `bibtex`", "bibtex_entries_after_dedup"),
        row("Publication parse đủ mọi Version", "publications_succeeded"),
        row("Version lỗi", "versions_failed"),
    ]), "Bộ mẫu 100 Publication không có và có sidecar")
    md(f"Có {so(after['versions_bibliography_recovered'])} Version của bộ mẫu được bổ sung từ sidecar.")
else:
    md("*Chưa có số đo bộ mẫu có sidecar.*")
```

```{code-cell} python
:tags: [remove-input]
if RANGES:
    rec = sum(r["versions_bibliography_recovered"] for r in RANGES.values())
    keys = sum(r["bibtex_unresolved_keys"] for r in RANGES.values())
    md(f"Trên toàn bộ 5 Range, {so(rec)} Version đọc bibliography từ sidecar. Số này lớn hơn cột "
       "\"Đã khôi phục\" ở bảng trên vì bảng chỉ xét Version không có `.bib` nào, còn pipeline bổ sung "
       "cả Version có `.bib` nhưng thiếu đúng file được khai báo. Sau khôi phục còn "
       f"{so(keys)} key `missing_entry`, gồm key tác giả cite mà không khai báo và key của các Version "
       "không khôi phục được (mục dưới).")
```

## Chuyển `.bbl` về BibTeX

Parser đọc `.bbl` của sidecar bằng hai bộ đọc trong `src/parse/bibtex_input.py`, không chạy TeX:

- **`.bbl` của biblatex** (record `\entry{key}{type}`): lấy nguyên văn các trường `\field` (tiêu đề, năm,
  DOI, URL, tạp chí) và `\name{author}`, ghép thành một record BibTeX rồi đi qua bộ đọc BibTeX thường.
- **`.bbl` của BibTeX** (record `\bibitem`): bộ đọc bibliography của Structure gom từng item, rồi
  `_bibitem_candidate` lấy key, tiêu đề, tác giả, năm, DOI, URL từ văn bản đã định dạng (tiêu đề trong
  ngoặc kép, khối `\newblock`, `\bibinfo{title}`).

Để biết phần nào chưa chuyển được, `scripts/measure_bbl_conversion.py` chạy đúng hai bộ đọc này trên
mọi file `.bbl` trong sidecar của 5 Range và đếm số record trong file, số record thành entry có key, và số
entry có tiêu đề, là trường mà M3 dùng để ghép. Số đo là khả năng của bộ đọc trên toàn bộ file `.bbl`;
Version nào đã có `.bib` đúng tên khai báo thì pipeline đọc `.bib` và bỏ qua `.bbl`.

```{code-cell} python
:tags: [remove-input]
conv = [BBLCONV[m] for m in MEMBER_ORDER if m in BBLCONV]
if conv:
    tot = {k: sum(c[k] for c in conv) for k in ("files", "records", "converted", "with_title")}
    outcome = {k: sum(c["by_outcome"][k] for c in conv) for k in ("full", "partial", "none", "empty")}
    rows = [{"Range": MEMBER_NAME[c["member"]], "File `.bbl`": so(c["files"]), "Record": so(c["records"]),
             "Thành entry có key": pt(c["converted"], c["records"]),
             "Entry có tiêu đề": pt(c["with_title"], c["records"])} for c in conv]
    if len(conv) == len(MEMBER_ORDER):
        rows.append({"Range": "**Tổng**", "File `.bbl`": so(tot["files"]), "Record": so(tot["records"]),
                     "Thành entry có key": pt(tot["converted"], tot["records"]),
                     "Entry có tiêu đề": pt(tot["with_title"], tot["records"])})
    table(pd.DataFrame(rows), "Record trong file `.bbl` của sidecar mà bộ đọc của Parser chuyển thành entry")
    md(f"Theo file: {pt(outcome['full'], tot['files'])} file chuyển đủ (mọi record có entry kèm tiêu đề), "
       f"{pt(outcome['partial'], tot['files'])} chuyển một phần, {so(outcome['none'])} file có record nhưng "
       f"không entry nào có tiêu đề, và {so(outcome['empty'])} file không có record `\\bibitem` hay `\\entry` nào.")
else:
    pending("bbl_conversion/<member>.json")
```

Các file chưa chuyển được, theo style của `.bbl` (nhận theo macro đặc trưng trong file):

```{code-cell} python
:tags: [remove-input]
from collections import Counter
if conv:
    style = {k: Counter() for k in ("none", "empty", "partial")}
    for c in conv:
        for k in style:
            style[k].update(c["style_by_outcome"].get(k, {}))
    label = {"acm": "ACM (`\\showarticletitle`)", "springer": "Springer (`\\begin{barticle}`, `\\batitle`)",
             "revtex": "REVTeX (`\\BibitemOpen`)", "amsrefs": "amsrefs (`\\bib{key}{type}{…}`)",
             "harvard": "Harvard (`\\harvarditem`)", "biblatex": "biblatex", "other": "khác"}
    names = sorted(set().union(*style.values()), key=lambda n: -(style["none"][n] + style["empty"][n]))
    table(pd.DataFrame([{"Style": label.get(n, n), "Không entry nào có tiêu đề": so(style["none"][n]),
                         "Không có record": so(style["empty"][n]), "Chuyển một phần": so(style["partial"][n])}
                        for n in names]), "File `.bbl` chưa chuyển đủ, theo style")
```

Đã thử và kết quả:

- **Tiêu đề nằm trong macro riêng của style.** ACM để tiêu đề trong `\showarticletitle{…}`, Springer trong
  `\batitle{…}` của khối `barticle`. Bộ đọc vẫn tạo được entry có key, tác giả, năm, nhưng không nhận ra
  tiêu đề, nên các entry này không có tiêu đề.
- **`.bbl` không dùng `\bibitem`.** File amsrefs viết `\bib{key}{type}{author=…, title=…}` và file Harvard
  dùng `\harvarditem`, nên bộ đọc không thấy record nào. Kiểu amsrefs đã có sẵn tên trường, nên có thể
  đổi thẳng sang BibTeX.
- **Chuyển một phần.** Trong 25 file chuyển một phần lấy ngẫu nhiên, phần lớn entry thiếu tiêu đề thuộc
  REVTeX hoặc ACM. Nhiều record REVTeX không có tiêu đề ngay trong file (style của APS mặc định không in tiêu
  đề bài báo), nên không có gì để lấy; record ACM vướng `\showarticletitle` như trên.

Hướng sửa là thêm bộ đọc cho `\showarticletitle`, `\batitle`, `\bib{…}{…}{…}` và `\harvarditem`. Nhóm chưa
làm vì code Parser đã chốt ở commit `2ff0e3d` (xem [Hạn chế](06-han-che.md)).

(version-khong-co-bibliography)=
## Version không có bibliography

Bảng phân loại ở mục Kết quả còn nhóm Version TeX không có `.bib`, không có `\bibitem` và không khai báo
bibliography. `scripts/classify_no_bibliography.py` quét tĩnh các Version này (bỏ comment, không chạy TeX)
và xếp mỗi Version vào một nhóm, xét theo thứ tự:

- **Bibliography có cấu trúc:** entry viết bằng amsrefs `\bib{key}{type}{…}` hoặc AMS-TeX
  (`\Bibitem{key} \by … \paper …`, `\Refs … \endref`), có key và tên trường.
- **Khai báo theo cú pháp khác:** `\input main.bbl` không có ngoặc, `\printbibliography`,
  `\begin{bibliography}{file}`, amsrefs `\bibselect{file}`, … mà không có file đi kèm, tức cùng loại với
  "khai báo nhưng thiếu" nhưng bộ đếm ở mục Kết quả không nhận ra cú pháp.
- **Gõ tay:** tiêu đề References/Bibliography kèm danh sách, môi trường `thebibliography`, `references`
  hoặc `CSLReferences` không có `\bibitem`, hoặc một loạt dòng bắt đầu bằng `[n]`.
- **Có `\cite` mà không có danh sách**, ví dụ phần phụ lục bổ sung trích danh sách của bài chính.
- **Không trích dẫn:** không có `\cite` lẫn danh sách.

```{code-cell} python
:tags: [remove-input]
nb = [NOBIB[m] for m in MEMBER_ORDER if m in NOBIB]
CLS = [("structured", "Có cấu trúc"), ("declared_other", "Khai báo kiểu khác"), ("handwritten", "Gõ tay"),
       ("cite_without_list", "Chỉ có `\\cite`"), ("no_citation", "Không trích dẫn")]
if nb:
    rows = [{"Range": MEMBER_NAME[c["member"]], "Version": so(c["versions"]),
             **{lab: so(c["by_class"][k]) for k, lab in CLS}} for c in nb]
    total = {k: sum(c["by_class"][k] for c in nb) for k, _ in CLS}
    n = sum(c["versions"] for c in nb)
    if len(nb) == len(MEMBER_ORDER):
        rows.append({"Range": "**Tổng**", "Version": so(n), **{lab: so(total[k]) for k, lab in CLS}})
    table(pd.DataFrame(rows), "Version TeX không có bibliography, theo nhóm")
else:
    pending("no_bibliography/<member>.json")
```

Với hai nhóm có danh sách, nhóm thử tách danh sách thành entry. Danh sách có cấu trúc tách theo mỗi lệnh
`\bib`/`\Bibitem`/`\ref`. Danh sách gõ tay lấy đoạn từ tiêu đề hoặc môi trường tới ranh giới kế tiếp
(`\end{…}`, `\appendix`, mục mới), rồi tách theo `\item`, theo nhãn `\hypertarget{ref-…}` của Pandoc, theo dòng
bắt đầu bằng `[n]` hoặc `n.`, nếu không có thì theo đoạn văn. Entry được tính là có năm, DOI hoặc arXiv ID
khi văn bản của nó chứa các mẫu đó.

```{code-cell} python
:tags: [remove-input]
if nb:
    s = {k: {f: sum(c["split"][k][f] for c in nb) for f in nb[0]["split"][k] if f != "median_entries"}
         for k in ("structured", "handwritten")}
    hw_cite = sum(r["cite_keys"] > 0 for c in nb for r in c["rows"] if r["class"] == "handwritten")
    rows = []
    for k, lab in (("structured", "Có cấu trúc"), ("handwritten", "Gõ tay")):
        e = s[k]["entries"]
        rows.append({"Nhóm": lab, "Version": so(total[k]), "Version tách được": so(s[k]["versions_with_entries"]),
                     "Entry": so(e), "Có năm": pt(s[k]["with_year"], e), "Có DOI": pt(s[k]["with_doi"], e),
                     "Có arXiv ID": pt(s[k]["with_arxiv_id"], e)})
    table(pd.DataFrame(rows), "Kết quả tách danh sách thành entry")
    st = s["structured"]
    md(f"Ở nhóm có cấu trúc, {pt(st['with_title'], st['entries'])} entry có trường tiêu đề, và "
       f"{pt(st['cite_keys_resolved'], st['cite_keys'])} key `\\cite` của bài tìm thấy trong các entry này, nên "
       "chúng có thể nối với văn bản như entry `.bib`. "
       f"Ở nhóm gõ tay, chỉ {so(hw_cite)}/{so(total['handwritten'])} Version dùng `\\cite`; tác giả tự gõ số "
       "`[1]` trong văn bản, nên entry tách được không có key để nối với chỗ trích dẫn.")
```

Số entry của danh sách gõ tay là ước lượng: đã đối chiếu tay một số Version có đánh số (số entry tách được
bằng số thứ tự cuối danh sách), nhưng chưa kiểm hết 80 Version. Khi danh sách không có dấu tách rõ, đoạn cuối
có thể dính thêm nội dung sau danh sách (hình, bảng), hoặc bị đếm thiếu.

Các entry này **chưa vào bảng `bibtex`**: bảng nộp sinh từ code Parser chốt ở `2ff0e3d`, và đưa thêm entry
nghĩa là phải parse lại 5 Range, dựng lại dataset và chạy lại M3. Hướng làm tiếp: nhóm có cấu trúc đổi thẳng
sang BibTeX theo tên trường (giống `.bbl` amsrefs ở mục trên); nhóm gõ tay chỉ dùng được làm entry không key
(tiêu đề, năm) cho M3; 37 Version "khai báo kiểu khác" cần sửa bộ đếm để bước khôi phục xét tới (8 trong số
đó đã có sidecar).

## Giới hạn

- **Archive không khôi phục được.** arXiv trả lỗi, archive tải lại không còn khớp receipt M1, hoặc là
  nguồn một file (gzip, không có `.bbl`). Các Version này giữ nguyên kết quả không có sidecar.
- **Version mà Source/Structure đã từ chối** (`source_failed`), ví dụ không có hoặc có nhiều file gốc
  chưa review. Script không tải lại archive cho chúng, vì Parser vẫn ghi lỗi dù có bibliography.
- **Lỗi của tác giả.** Key được cite nhưng không có trong `.bib` đã nộp; đây là dữ liệu đúng như nguồn.
- **Chưa đo `missing_entry` trên toàn Range khi không có sidecar**; mức giảm trên toàn Range chỉ suy ra
  từ số Version khôi phục, còn số trước/sau đo trực tiếp chỉ có trên bộ mẫu.

Vì đề chỉ cho giữ `.tex/.bib`, `raw/` trên Hugging Face không đổi. Sidecar là dữ liệu đầu vào riêng
của M2, có provenance tới từng archive gốc.
