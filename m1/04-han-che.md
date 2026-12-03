---
title: Lỗi còn lại và hạn chế
kernelspec:
  name: python3
  display_name: Python 3
---

```{code-cell} python
:tags: [remove-cell]
import sys
from pathlib import Path
sys.path.insert(0, str(next(p for p in [Path.cwd(), *Path.cwd().parents] if (p / "myst.yml").exists()) / "m1"))
from m1data import *
numbering("1.4")  # Hình/Bảng 1.4.n
```

## Tác vụ chưa thành công

Mỗi tác vụ lỗi được ghi kèm ID, loại tác vụ, trạng thái và mã HTTP. Mã 404
chỉ phản ánh kết quả tại thời điểm crawl, không chứng minh source đã mất vĩnh
viễn. Vì vậy nó được ghi là `unavailable`/`error`, không bao giờ đổi thành
`non_tex` hay danh sách Reference rỗng. Riêng trường hợp Semantic Scholar không có bài
(mục dưới), file references rỗng mang nhãn `s2_status: "not_found"` để không lẫn với
"S2 có bài nhưng 0 trích dẫn".

```{code-cell} python
:tags: [remove-input]
failures = pd.DataFrame([{"Range": name(m), **f} for m, s in SNAPSHOTS.items() for f in s["failures"]])
if failures.empty:
    md("Không có tác vụ lỗi trong các snapshot hiện có.")
else:
    kinds = {"discovery": "Discovery", "source": "Source fetch", "references": "References"}
    summary = (failures.assign(kind=failures["kind"].map(kinds), http_status=failures["http_status"].fillna("—"))
               .groupby(["Range", "kind", "status", "http_status"]).size().reset_index(name="Số tác vụ")
               .rename(columns={"kind": "Stage", "status": "Trạng thái", "http_status": "HTTP"}))
    table(summary, "Tác vụ chưa thành công theo Stage", **{"Số tác vụ": so})
```

```{code-cell} python
:tags: [remove-input]
for m, s in SNAPSHOTS.items():
    t = s.get("retry_trial")
    if t:
        src = ", ".join(f"{k}: {so(v)}" for k, v in t["source_outcomes"].items())
        ref = ", ".join(f"{k}: {so(v)}" for k, v in t["reference_outcomes"].items())
        md(f"Đã thử lại riêng {so(t['requested'])} Publication còn thiếu của {name(m)} "
           f"(mất {so(t['elapsed_seconds'], 1)} giây). Kết quả: source ({src}), Reference ({ref}); "
           f"phục hồi thêm được **{so(t['recovered_publications'])} Publication**.")
```

## Trường hợp thực tế gặp khi crawl

Engine ghi mọi request và mọi tác vụ (Discovery, Source fetch, References) kèm mã HTTP vào
Manifest và log request, nên lỗi phía nguồn dữ liệu hiện ra thành số đếm được, không bị nuốt
thành dữ liệu rỗng. Hai lượt chạy thử trên Colab ngày 15/11/2026 (Range 2508.02872–2508.07871) gặp các trường hợp
sau:

| Nguồn | Hiện tượng | Số lần | Engine xử lý |
|---|---|---|---|
| arXiv API `/api/query` | HTTP 429 (giới hạn tần suất) | 43/55 request (lượt 1) | Chờ lùi, thử lại cả lô; sau đó bỏ API, lấy metadata từ snapshot arXiv |
| arXiv `/src/` | HTTP 404 cho một số Version | 12 Version của 11 Publication (lượt 2, 978 bài đầu) | Ghi `unavailable`, thử lại ở lượt sau |
| Semantic Scholar | HTTP 429 | 5/16 request lô (lượt 2) | Chờ lùi ở luồng nền, luồng arXiv không phải chờ |
| Semantic Scholar | **HTTP 404: S2 không có bài** | 1 Publication (`2508.03220`) | Ghi `s2_status: "not_found"`, không hỏi lại |

Nguồn số liệu: lượt 1 `2026-11-15T035527Z_b60f3b6`, lượt 2 `2026-11-15T064334Z_5f66486`
(file `run.json`, Manifest và log trong checkpoint của từng lượt).

### Semantic Scholar không có bài

Ở lượt 2, validator báo `2508.03220` không có file references. Tra Manifest thấy cả hai lần
hỏi Semantic Scholar đều trả HTTP 404. Hỏi lại trực tiếp
`GET /graph/v1/paper/arXiv:2508.03220` ngày 15/11/2026 vẫn nhận
`Paper with id arXiv:2508.03220 not found`. Bài vẫn tồn tại trên arXiv (một Version, chỉ có
PDF), nên đây là **lỗ hổng dữ liệu của Semantic Scholar**, không phải lỗi của crawler.

Hỏi lại không thay đổi kết quả, nên từ 15/11 Engine:

- ghi file references rỗng với `s2_status: "not_found"`, task `references` là `unavailable`
  (HTTP 404), giống cách ghi một Version mà arXiv trả 404;
- giữ Publication là hoàn chỉnh: có dòng `papers`, không có dòng `references`;
- đếm riêng trường hợp này trong validator, thống kê và snapshot báo cáo, và không tính nó vào
  trung bình số trích dẫn mỗi bài.

Quy tắc này là mục C10 của hợp đồng dữ liệu (`docs/data-contract.md` mục 3.3 trong repo code).
Các lỗi S2 khác (429, 5xx, mất mạng) vẫn là `error` và được thử lại.

```{code-cell} python
:tags: [remove-input]
s2_missing = {name(m): s["counts"]["s2_not_found"] for m, s in SNAPSHOTS.items()
              if "s2_not_found" in s.get("counts", {})}
older = {name(m): s["counts"]["discovered"] - s["counts"]["references_success"] for m, s in SNAPSHOTS.items()
         if "s2_not_found" not in s.get("counts", {})}
if s2_missing:
    md("Trong các snapshot hiện có: " + ", ".join(f"{k}: {so(v)} Publication S2 không có bài"
                                                   for k, v in s2_missing.items()) + ".")
    if older:
        md("Snapshot của Range " + ", ".join(f"{k} được tạo trước quy tắc này nên không tách riêng HTTP 404; "
                                              f"Range này có {so(v)} Publication chưa lấy được danh sách trích dẫn"
                                              for k, v in older.items()) + ".")
else:
    md("Các snapshot hiện có được tạo trước quy tắc này; số Publication S2 không có bài của từng "
       "Range sẽ hiện ở đây sau lượt benchmark chính thức.")
```

## Độ phủ Version theo thời gian

Số Version kỳ vọng là số Version arXiv báo **tại lúc crawl**. arXiv vẫn nhận
Version mới sau đó, nên số này chỉ đúng tới ngày snapshot. Bảng dưới đối chiếu
với danh sách Version tra lại trên arXiv API.

```{code-cell} python
:tags: [remove-input]
if ARXIV_VERSIONS:
    ref = ARXIV_VERSIONS["members"]
    day = ARXIV_VERSIONS["queried_at"][:10]
    rows = [{"Range": name(m), "Ngày snapshot": s["snapshot_at"][:10],
             "Version kỳ vọng lúc crawl": s["counts"]["expected_versions"],
             f"Version trên arXiv ngày {day}": ref[MEMBER_NAMES[m][0]]["versions"],
             "Chênh lệch": ref[MEMBER_NAMES[m][0]]["versions"] - s["counts"]["expected_versions"]}
            for m, s in SNAPSHOTS.items() if MEMBER_NAMES.get(m, ("",))[0] in ref]
    if rows:
        table(pd.DataFrame(rows), "Version kỳ vọng lúc crawl so với số Version hiện có trên arXiv", **{c: so for c in rows[0] if c not in ("Range", "Ngày snapshot")})
        md("Chênh lệch dương là Version arXiv nhận sau ngày crawl. Lượt crawl trên Colab "
           "(trang Hiệu năng) lấy lại danh sách Version tại thời điểm chạy.")
```

## Hạn chế

```{code-cell} python
:tags: [remove-input]
missing = N_RANGES - len(SNAPSHOTS)
items = []
if missing:
    items.append(f"Mới có snapshot của {len(SNAPSHOTS)}/{N_RANGES} Range. Các Range còn lại đang "
                 "được crawl lại bằng Engine chung trên Colab; trước đó chúng được crawl bằng "
                 "pipeline riêng của từng thành viên (trang *So sánh pipeline*), không cộng vào "
                 "số liệu nhóm.")
old = [name(m) for m, s in SNAPSHOTS.items() if not s["benchmark"].get("total_wall_seconds")]
if old:
    items.append(f"Corpus hiện có của {', '.join(old)} được tích lũy qua nhiều lượt chạy và nhiều "
                 "commit, nên thời gian crawl của nó không dùng làm benchmark.")
nosize = [name(m) for m, s in SNAPSHOTS.items() if s["storage"].get("before_extraction_bytes") is None]
if nosize:
    items.append(f"Kích thước *trước* khi bỏ hình chưa được ghi cho corpus của {', '.join(nosize)}.")
items += [
    "Trước tag `m1-bench-v2`, truy vấn lô Discovery không gửi `max_results`, nên arXiv API chỉ "
    "trả 10 entry mặc định cho lô 50 ID; 40 ID còn lại được hỏi lại từng cái (khoảng 41 request "
    "mỗi lô thay vì 1). Dữ liệu không sai, chỉ tốn thêm thời gian; corpus crawl trước đó chịu "
    "lỗi này, lượt benchmark trên Colab thì không.",
    "Thời gian một lô Discovery được tính cho Publication kích hoạt lô, nên thời gian lớn nhất "
    "mỗi Publication thường rơi vào bài đầu lô.",
    "Source được lưu riêng theo từng Version, chưa khử trùng lặp giữa các Version. Ví dụ bài "
    "lớn nhất sau khi lọc (2508.04349, 6 Version) có 4 Version đều kèm file `anthology.bib` "
    "khoảng 42 MB của template ACL. File này đúng là `.bib` nên được giữ lại theo yêu cầu đề; "
    "khử trùng lặp nội dung thuộc Milestone 2.",
    "Dung lượng đĩa là tổng kích thước logic của file, lấy mẫu mỗi 5 giây; không phải số block "
    "thực tế trên đĩa, và đỉnh giữa hai lần lấy mẫu có thể bị bỏ sót.",
]
md("\n".join(f"- {x}" for x in items))
```
