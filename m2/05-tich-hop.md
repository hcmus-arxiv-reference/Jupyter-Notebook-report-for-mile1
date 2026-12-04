---
title: Tích hợp và số liệu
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
numbering("2.5")  # Hình/Bảng 2.5.n
import plotly.express as px
```

## Thứ tự xử lý một Publication

1. Với từng Version, đổi `\cite{k}` theo `key_map` của Version đó.
2. Chuẩn hóa từng nút bằng `normalize`.
3. **Băm từ lá lên gốc:** lá băm theo `(kind, content)`; nút cấu trúc băm theo
   `(kind, content, danh sách id con theo thứ tự)`. `element_id = <publication key>#<kind>-<16 hex đầu sha256>`.
4. **Khử trùng lặp giữa các Version:** hợp Element của mọi Version, mỗi `element_id` một dòng.
   Hai cây con giống hệt sau chuẩn hóa nhận cùng `element_id`.
5. Sinh cạnh `hierarchy`: một dòng cho mỗi cạnh nút → cha của một Version.

Thứ tự anh em không nằm trong bảng; nó được giữ ở dữ liệu trung gian của M2.

## Log, checkpoint, bất biến

- **Log Version:** mỗi Version theo metadata có đúng một dòng, trạng thái `parsed`,
  `empty_non_tex` (chỉ có PDF/docx), `empty_unavailable` (arXiv trả 404/410), `failed` hoặc
  `missing` (chưa có source đã xác minh). Version không có TeX vẫn có bản ghi rỗng.
- **Checkpoint:** bỏ qua Publication khi sha256 của input và phiên bản mọi module không đổi.
- **Bất biến trước khi ghi bảng:** mọi `parent_id` trỏ tới `element_id` có thật, mọi key trích
  dẫn có trong `key_map`, ba bảng qua `validate()` của schema chung.

## Bộ mẫu phát triển

Plan 100 Publication lấy ngẫu nhiên có seed, kèm lệnh tải từ Hugging Face. Mọi gói đo
`metrics/<gói>.json` trên cùng bộ mẫu này để số liệu so sánh được.

## Số liệu đề yêu cầu trên 5 Range

Chạy `scripts/parse_range.py --member <m> --supplement-dir … --roots configs/m2-reviewed-roots.json`
trên toàn bộ corpus M1 của từng Range, có sidecar bibliography (xem
[Khôi phục bibliography](055-khoi-phuc-bibliography.md)) và các file gốc đã review.

```{code-cell} python
:tags: [remove-input]
if RANGES:
    rows, tot = [], {}
    keys = ["publications_total", "publications_succeeded", "versions_total_metadata", "versions_parsed",
            "versions_empty_non_tex", "versions_failed", "elements_before_dedup", "elements_after_dedup",
            "bibtex_entries_before_dedup", "bibtex_entries_after_dedup", "elapsed_seconds", "output_dir_size_mb"]
    for m, r in RANGES.items():
        for k in keys:
            tot[k] = tot.get(k, 0) + r[k]
        tot["peak_rss_mb"] = max(tot.get("peak_rss_mb", 0), r["peak_rss_mb"])
        tot["peak_rss_children_mb"] = max(tot.get("peak_rss_children_mb", 0), r.get("peak_rss_children_mb", 0))
    def row(name, r):
        tex = r["versions_parsed"] + r["versions_failed"]
        return {
            "Range": name,
            "Publication parse đủ": pt(r["publications_succeeded"], r["publications_total"]),
            "Version TeX parse được": pt(r["versions_parsed"], tex),
            "Element trước → sau khử trùng lặp": f"{so(r['elements_before_dedup'])} → {so(r['elements_after_dedup'])}",
            "BibTeX entry trước → sau": f"{so(r['bibtex_entries_before_dedup'])} → {so(r['bibtex_entries_after_dedup'])}",
            "Thời gian (phút)": so(r["elapsed_seconds"] / 60),
            "RAM đỉnh tiến trình chính (MiB)": so(r["peak_rss_mb"]),
            "RAM đỉnh một tiến trình con (MiB)": so(r.get("peak_rss_children_mb", 0)),
            "Đầu ra (MiB)": so(r["output_dir_size_mb"]),
        }
    rows = [row(MEMBER_NAME[m], r) for m, r in RANGES.items()]
    if len(RANGES) == len(MEMBER_ORDER):
        rows.append(row("Tổng", tot))
    table(pd.DataFrame(rows), "Số liệu đề yêu cầu trên từng Range")
    md(f"Độ phủ Version: mọi Version trong metadata đều có một dòng log; "
       f"{so(tot['versions_empty_non_tex'])} Version không có TeX được ghi bản ghi rỗng. "
       f"Thời gian tổng là tổng thời gian chạy của các Range, cùng cách tính với M1. "
       f"Trung bình {so(tot['elapsed_seconds'] / tot['publications_total'], 2)} giây mỗi Publication.")
    short = {MEMBER_NAME[m]: r["publications_total"] for m, r in RANGES.items() if r["publications_total"] < 5000}
    if short:
        md("Mẫu số Publication là số Publication có file metadata trong corpus M1 của Range "
           "(`parse_range.py --member` chỉ lấy ID có metadata), nên có Range dưới 5.000: "
           + "; ".join(f"{k}: {so(v)}" for k, v in short.items()) + ".")
else:
    pending("ranges/<member>.json")
```

```{code-cell} python
:tags: [remove-input]
if len(RANGES) == len(MEMBER_ORDER):
    import plotly.graph_objects as go
    pairs = [("Element", "elements_before_dedup", "elements_after_dedup"),
             ("BibTeX entry", "bibtex_entries_before_dedup", "bibtex_entries_after_dedup")]
    kinds = [k for k, _, _ in pairs]
    before = [sum(r[b] for r in RANGES.values()) / 1e6 for _, b, _ in pairs]
    after = [sum(r[a] for r in RANGES.values()) / 1e6 for _, _, a in pairs]
    fig = go.Figure([
        go.Bar(name="Trước khử trùng lặp (mọi Version)", x=kinds, y=before, marker_color=COLOR_BASE,
               text=[f"{so(v, 2)} triệu" for v in before], textposition="outside",
               hovertemplate="%{x}<br>Trước: %{y:.2f} triệu dòng<extra></extra>"),
        go.Bar(name="Sau khử trùng lặp", x=kinds, y=after, marker_color=COLOR_MAIN,
               text=[f"{so(a, 2)} triệu<br>−{so(100 * (1 - a / b))}%" for a, b in zip(after, before)],
               textposition="outside", hovertemplate="%{x}<br>Sau: %{y:.2f} triệu dòng<extra></extra>")])
    fig.update_layout(barmode="group", bargap=0.35, bargroupgap=0.08,
                      title=(f"Khử trùng lặp giữa các Version bỏ {so(100 * (1 - after[0] / before[0]))}% Element "
                             f"và {so(100 * (1 - after[1] / before[1]))}% BibTeX entry (5 Range)"),
                      yaxis_title="Triệu dòng", legend=dict(orientation="h", y=-0.12), height=420)
    fig.update_yaxes(range=[0, max(before) * 1.2])
    show(fig)
    md("Element giảm vì phần lớn nội dung giữ nguyên giữa các Version nên dùng chung `element_id`. "
       "BibTeX entry giảm mạnh hơn vì ngoài việc gộp giữa các Version, bảng `bibtex` chỉ giữ entry "
       "được cite (C12), trong khi số *trước* đếm mọi entry đọc được từ các file `.bib` dùng chung.")
```

### Đối soát số

Mỗi dòng kiểm các phép cộng của một Range ngay lúc build, trên đúng các file số liệu mà những bảng
khác trong báo cáo đọc.

```{code-cell} python
:tags: [remove-input]
from summary import reconcile
if RANGES:
    reconcile()
```

### Bảng `elements` gồm những loại nút nào

```{code-cell} python
:tags: [remove-input]
if ELEMENT_KINDS:
    import plotly.graph_objects as go
    from collections import Counter
    KIND_LABEL = {"sentence": "Câu (sentence)", "formula": "Công thức khối (formula)",
                  "figure": "Hình, bảng (figure)", "item": "Mục danh sách (item)",
                  "itemize": "Danh sách (itemize)", "section": "Section", "subsection": "Subsection",
                  "subsubsection": "Subsubsection", "paragraph": "Paragraph", "chapter": "Chapter",
                  "document": "Gốc Version (document)"}
    count = Counter()
    for r in ELEMENT_KINDS["ranges"].values():
        count.update(r["kinds"])
    total = sum(count.values())
    pairs = sorted(count.items(), key=lambda kv: kv[1])
    fig = go.Figure(go.Bar(
        x=[n / 1e6 for _, n in pairs], y=[KIND_LABEL.get(k, k) for k, _ in pairs], orientation="h",
        marker_color=COLOR_MAIN,
        text=[f"{so(n)} · {so(100 * n / total, 1)}%" for _, n in pairs], textposition="outside",
        customdata=[so(n) for _, n in pairs],
        hovertemplate="%{y}<br>%{customdata} Element<extra></extra>"))
    lead, second = count.most_common(2)
    fig.update_layout(
        title=(f"{KIND_LABEL[lead[0]]} chiếm {so(100 * lead[1] / total, 1)}% Element; "
               f"{KIND_LABEL[second[0]].lower()} đứng thứ hai với {so(100 * second[1] / total, 1)}%"),
        xaxis_title="Triệu Element (sau khử trùng lặp)", height=460, showlegend=False)
    fig.update_xaxes(range=[0, pairs[-1][1] / 1e6 * 1.35])
    # Chọn một Range: cùng thứ tự loại nút, số và tỉ lệ của Range đó (trục ngang tự co giãn).
    def kind_view(counts):
        n = sum(counts.values()) or 1
        return [dict(x=[counts.get(k, 0) / 1e6 for k, _ in pairs],
                     text=[f"{so(counts.get(k, 0))} · {so(100 * counts.get(k, 0) / n, 1)}%" for k, _ in pairs],
                     customdata=[so(counts.get(k, 0)) for k, _ in pairs])]
    views = [(ALL_RANGES, kind_view(count))]
    views += [(MEMBER_NAME[m], kind_view(ELEMENT_KINDS["ranges"][m]["kinds"]))
              for m in MEMBER_ORDER if m in ELEMENT_KINDS["ranges"]]
    range_menu_views(fig, views)
    fig.update_xaxes(autorange=True, range=None)
    show(fig, top=80)
    structure = sum(count[k] for k in ("chapter", "section", "subsection", "subsubsection", "paragraph"))
    md(f"Tổng {so(total)} Element, khớp số sau khử trùng lặp ở trên. Nút khung mục (chapter tới paragraph) "
       f"chỉ chiếm {pt(structure, total)}; phần lớn bảng là lá (câu, công thức, hình).")
else:
    pending("element_kinds.json")
```

Số hiệu năng ở trên đo trên MacBook (Apple silicon, 10 nhân CPU, 24 GB RAM) ngày 30/11, commit `2ff0e3d`, chạy song song
6 tiến trình (`--workers 6`, xem [Xử lý tăng dần và mở rộng](07-tang-dan-mo-rong.md)). Số đo trên Google
Colab CPU, máy đề quy định cho benchmark, ở mục [Đo trên Google Colab CPU](#do-tren-colab). Lượt chạy đầu của ngày 30/11
trùng lúc máy bận việc khác, nên ba Range 2508.02872, 2412.08848, 2410.08025 được chạy lại từ đầu
(`--no-resume`) khi máy rảnh để lấy thời gian; bảng của lượt chạy lại giống hệt từng byte bảng của lượt đầu. Tiến trình chính giữ kết quả của
mọi Publication để ghi bảng, nên RAM của nó lớn hơn RAM của từng tiến trình con parse Publication.
RAM và dung lượng ở chương này tính theo hệ nhị phân (1 MiB = 2²⁰ byte), cùng đơn vị với trang
Hiệu năng của M1.

(do-tren-colab)=
### Đo trên Google Colab CPU

Range của Minh được chạy lại trên Google Colab CPU ngày 30/11, cùng commit `2ff0e3d`,
cùng sidecar bibliography và root đã review như lượt chính thức. Colab chỉ có 2 vCPU nên lượt này
chạy một tiến trình (`--workers 1`); RAM đo bằng `getrusage` của tiến trình chạy parse. Số liệu và log
nằm ở thư mục `benchmarks-m2/minh/2026-11-30T162255258402Z/` trên dataset nhóm.

```{code-cell} python
:tags: [remove-input]
if COLAB and "minh" in RANGES:
    s, c, mac = COLAB["summary"], COLAB["metrics"], RANGES["minh"]
    hm = lambda sec: f"{int(sec // 3600)} giờ {so((sec % 3600) / 60, 1)} phút" if sec >= 3600 else f"{so(sec / 60, 1)} phút"
    rows = [
        ("Máy", f"{s['testbed']}, {s['machine']['cpus']} vCPU, {so(s['machine']['ram_gib'], 1)} GiB RAM",
         "MacBook (Apple silicon), 10 nhân CPU, 24 GB RAM"),
        ("Số tiến trình parse", so(c["workers"]), so(mac["workers"])),
        ("Thời gian parse cả Range", hm(c["elapsed_seconds"]), hm(mac["elapsed_seconds"])),
        ("Thời gian trung bình mỗi Publication", f"{so(c['avg_seconds_per_publication'], 2)} giây",
         f"{so(mac['avg_seconds_per_publication'], 2)} giây"),
        ("End-to-end (gồm tải dữ liệu, cài đặt)", hm(s["end_to_end_seconds"]), "—"),
        ("RAM lớn nhất", f"{so(c['peak_rss_mb'])} MiB", f"{so(mac['peak_rss_mb'])} MiB (tiến trình chính)"),
        ("Dung lượng đầu ra / bảng Parquet", f"{so(c['output_dir_size_mb'])} / {so(c['tables_dir_size_mb'], 1)} MiB",
         f"{so(mac['output_dir_size_mb'])} / {so(mac['tables_dir_size_mb'], 1)} MiB"),
        ("Version parse được", so(c["versions_parsed"]), so(mac["versions_parsed"])),
        ("Element sau khử trùng lặp", so(c["elements_after_dedup"]), so(mac["elements_after_dedup"])),
        ("BibTeX entry sau khử trùng lặp", so(c["bibtex_entries_after_dedup"]), so(mac["bibtex_entries_after_dedup"])),
    ]
    table(pd.DataFrame(rows, columns=["", "Colab CPU", "MacBook"]), "Range của Minh trên Colab CPU và trên MacBook")
    md(f"Trên Colab, thời gian parse gấp {so(c['elapsed_seconds'] / mac['elapsed_seconds'], 1)} lần MacBook; "
       "hai lượt khác cả loại máy lẫn số tiến trình (1 so với 6), nên tỉ số này không phải tốc độ của riêng một máy.")
else:
    pending("colab/minh.json")
```

Hai lượt khác nhau đúng một Version: 2409.19550 v1. Source của Version này có hai file
`Table/Complexity.tex` và `Table/complexity.tex`. Ổ đĩa macOS không phân biệt hoa thường nên một file đè
file kia, danh sách file không khớp receipt `source.json`, và lượt MacBook ghi Version này là `missing`.
Trên Colab (Linux, phân biệt hoa thường), notebook khôi phục file còn thiếu từ `raw/` trên dataset nhóm
và Version parse bình thường. Các số còn lại lệch đúng phần của Version này (+1 Version, +502 Element,
+99 BibTeX entry).

Rà lại cả 5 Range thấy thêm 5 Version cùng nguyên nhân: 2410.09132 v2 (Range của Liệu) và 2409.09586 v1,
2409.09813 v1, 2409.10672 v1, v2 (Range của Nghiêm). Ngày 4/12, ba Range bị ảnh hưởng được chạy lại trên một ổ
phân biệt hoa thường, cùng commit `2ff0e3d`, với file còn thiếu khôi phục từ `raw/`. Bảng mới chỉ khác bảng ngày
30/11 ở 4 Publication chứa 6 Version này: +6 Version, +2.115 Element, +2.313 cạnh `hierarchy`, +314 BibTeX entry;
không Version nào khác đổi trạng thái và số Version lỗi không đổi. Dataset nhóm (commit `4bb9919`) dùng bảng này.
Số đếm và số hiệu năng trên trang này vẫn là của lượt 30/11.

### Độ phủ Version của từng Publication

Độ phủ của một Publication là số Version đã xử lý chia cho số Version trong metadata. Version
"đã xử lý" là Version parse được, hoặc Version không có TeX nên được ghi bản ghi rỗng. Version
lỗi và Version không có source (`missing`) không được tính.

```{code-cell} python
:tags: [remove-input]
if RANGES:
    order = ["100%", "50–99%", "1–49%", "0%"]
    cov = pd.DataFrame([{"Range": MEMBER_NAME[m], "Độ phủ": k, "Số Publication": n}
                        for m, r in RANGES.items() for k, n in r["publication_coverage"].items()])
    cov["Tổng"] = cov.groupby("Range")["Số Publication"].transform("sum")
    cov["Tỉ lệ"] = 100 * cov["Số Publication"] / cov["Tổng"]
    fig = px.bar(cov, x="Range", y="Số Publication", color="Độ phủ", custom_data=["Tổng", "Tỉ lệ"],
                 category_orders={"Độ phủ": order}, title="Độ phủ Version của từng Publication")
    fig.update_traces(hovertemplate="%{x} · độ phủ %{fullData.name}<br>%{y:,} / %{customdata[0]:,} Publication "
                                    "(%{customdata[1]:.1f}%)<extra></extra>")
    fig.update_layout(separators=",.")
    views = [(ALL_RANGES, [dict(x=t.x, y=t.y, customdata=t.customdata) for t in fig.data])]
    for r in cov["Range"].unique():
        views.append((r, [dict(x=[x for x in t.x if x == r], y=[y for x, y in zip(t.x, t.y) if x == r],
                               customdata=[c for x, c in zip(t.x, t.customdata) if x == r]) for t in fig.data]))
    show(range_menu_views(fig, views), top=90)
    pubs = sum(r["publications_total"] for r in RANGES.values())
    count = {k: sum(r["publication_coverage"][k] for r in RANGES.values()) for k in order}
    md(f"{pt(count['100%'], pubs)} Publication có mọi Version được xử lý; {so(count['50–99%'] + count['1–49%'])} Publication được xử lý một "
       f"phần; {so(count['0%'])} Publication không có Version nào xử lý được.")
    rows = []
    for k in ["1", "2", "3", "4", "5"]:
        n = sum(r["coverage_by_versions"].get(k, {}).get("publications", 0) for r in RANGES.values())
        full = sum(r["coverage_by_versions"].get(k, {}).get("full", 0) for r in RANGES.values())
        rows.append({"Số Version": "5 trở lên" if k == "5" else k, "Publication": so(n),
                     "Độ phủ 100%": pt(full, n)})
    table(pd.DataFrame(rows), "Publication có độ phủ 100% theo số Version")
    md("Publication càng nhiều Version thì càng ít đạt độ phủ 100%, vì chỉ cần một Version lỗi là "
       "Publication không còn được tính là đủ.")
```

### Version lỗi theo lý do

Một Version lỗi có thể mang nhiều mã. Bảng đếm số Version có mỗi mã, cộng 5 Range.

```{code-cell} python
:tags: [remove-input]
if RANGES:
    from collections import Counter
    total = Counter()
    for r in RANGES.values():
        total.update(r["failed_version_issues"])
    failed = sum(r["versions_failed"] for r in RANGES.values())
    top = total.most_common(8)
    import plotly.graph_objects as go
    fig = go.Figure(go.Bar(
        y=[code for code, _ in top][::-1], x=[n for _, n in top][::-1], orientation="h",
        marker_color=COLOR_MAIN, text=[so(n) for _, n in top][::-1], textposition="outside",
        customdata=[ISSUE_LABEL.get(code, "") for code, _ in top][::-1],
        hovertemplate="%{y}: %{x} Version<br>%{customdata}<extra></extra>"))
    lead = top[0]
    fig.update_layout(title=(f"{so(failed)} Version lỗi; nhiều nhất là {lead[0]} "
                             f"({so(100 * lead[1] / failed)}% số Version lỗi)"),
                      xaxis_title="Số Version có mã này (một Version có thể mang nhiều mã)",
                      height=380, bargap=0.3)
    fig.update_xaxes(range=[0, lead[1] * 1.15])
    # Chọn một Range: cùng 8 mã, số Version lỗi mang mã đó trong Range.
    codes = [code for code, _ in top][::-1]
    def issue_view(counts):
        return [dict(x=[counts.get(c, 0) for c in codes], text=[so(counts.get(c, 0)) for c in codes])]
    views = [(ALL_RANGES, issue_view(dict(total)))]
    views += [(MEMBER_NAME[m], issue_view(RANGES[m]["failed_version_issues"])) for m in MEMBER_ORDER if m in RANGES]
    range_menu_views(fig, views)
    fig.update_xaxes(autorange=True, range=None)
    show(fig, top=80)
    details("Ý nghĩa từng mã", pd.DataFrame([{"Mã": f"`{code}`", "Ý nghĩa": ISSUE_LABEL.get(code, ""),
                                             "Version": so(n), "Tỉ lệ trên Version lỗi": pt(n, failed)}
                                            for code, n in top]))
```

Trước ADR 0005, `ambiguous_root` là nhóm lớn nhất với 1.963 Version. Luật chọn file gốc theo tiêu đề
metadata, rồi theo tên file (`docs/adr/0005-mot-van-ban-chinh-moi-version.md` trong repo code) giải
được 1.373 Version và còn lại 590 Version trong lượt ngày 24/11. Mỗi lựa chọn theo luật được ghi `root_selected_by_title`
hoặc `root_selected_by_name` trong log nên kiểm tra lại được. Bảng trên Hugging Face được sinh từ
commit `2ff0e3d` của repo code, ngày 30/11.

So với lượt ngày 24/11 (commit `c813d20`), lượt này sửa ba nhóm lỗi tìm ra khi chạy lại riêng các
Version lỗi và đọc traceback:

- Các bước cùng đọc LaTeX nhưng mỗi bước tự xác định vùng có hiệu lực, nên lệch nhau. Ví dụ, một cite
  key có khoảng trắng bên trong được bước dựng cây coi là một key, nhưng bước BibTeX lại tách khác.
  Bộ kiểm tra giữa các bước chặn cứng các chỗ lệch này và loại cả Version. Nay vùng có hiệu lực đi
  chung một nguồn; cite key không có entry được ghi là chưa giải được thay vì loại Publication.
- Văn bản trong nhánh chắc chắn tắt (`\iffalse … \fi`) vẫn vào `elements`, kèm các `\cite` trong đó.
  Nay nhánh này được bỏ như comment.
- `\input` tới file không có (file của bản phân phối TeX như `epsf`, hình TikZ/PGF mà M1 không giữ)
  làm lỗi cả Version. Nay chỉ là cảnh báo. Riêng file mục được đọc sau `\begin{document}` mà
  không có thì vẫn là lỗi `missing_content`, để Version thiếu nguyên một mục không bị tính là parse được.

Kết quả: số Version parse được tăng từ 34.933 lên 36.256, số Version lỗi giảm từ 3.354 xuống 2.029.

### Các bản sửa ngày 30/11

Lượt ngày 30/11 (commit `2ff0e3d`) thêm ba bản sửa, tìm ra khi rà bảng `elements` và review lại pipeline:

- **Lệnh định dạng và khối tiêu đề thành Sentence** (#98 của repo code). Bảng của lượt 27/11 có
  91.467 Sentence chỉ gồm lệnh (`\maketitle`, `\newpage`, `\bibliographystyle{…}`, dấu ngoặc lẻ, chuỗi rỗng)
  hoặc là khối `\title{…} \author{…}` trước heading đầu tiên. Bước tạo lá nay bỏ các đoạn này và ghi
  vào `dropped` (lý do `formatting`, `front_matter`), phép kiểm "không mất chữ" tính các đoạn đó. Còn
  lại 1.274 Sentence như vậy, ví dụ khối `\author{` có dòng trống bên trong bị bộ tách câu cắt giữa chừng,
  hoặc dấu `\\` lẻ.
- **Validator loại nhầm cả Version** (#100). `%` trong code (`lstlisting` nằm trong `figure`, `minted` trong
  `listing`) hoặc môi trường `comment` lồng trong môi trường khác bị coi là comment chưa xóa, làm
  256 Version bị loại. Nay vùng literal được nhận theo bộ quét của bước gom source, và môi trường
  `comment` lồng bị bỏ khỏi văn bản (trước đây nếu không có dòng `%` thì chữ trong đó lọt vào `elements`).
  247 Version được phục hồi.
- **Gộp nhầm entry BibTeX theo DOI chung** (#101). DOI có thể là của cả tuyển tập, hoặc bị chép nhầm
  giữa các entry, nên hai bài khác nhau bị gộp và `\cite` của bài này trỏ sang bài kia. Hai entry `.bib`
  chung DOI/arXiv ID nay chỉ gộp khi tiêu đề tương thích.

Không Version nào parse được ở lượt trước mà lỗi ở lượt này. Số Version parse được tăng lên 36.548,
số Version lỗi giảm xuống 1.737. Các nhóm còn lại là giới hạn của cách đọc tĩnh, xem
[Hạn chế](06-han-che.md).
