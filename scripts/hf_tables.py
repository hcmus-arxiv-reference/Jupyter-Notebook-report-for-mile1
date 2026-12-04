"""Kiểm tra bảng `papers`/`references` đúng như bản đã nộp lên Hugging Face, mỗi Range một mục.

Snapshot của một Range đếm trên bảng của lượt crawl sinh ra snapshot. Range 2409.08594 lấy
snapshot từ lượt benchmark Colab 25/11, còn bảng đã nộp là của lượt crawl trước đó, nên số dòng
lệch nhau. Trang Kết quả M1 dùng file này cho phần "Kiểm tra bảng xuất ra".

Chạy từ repo code, trên bản tải về của dataset nhóm (``tables/<member>/*.parquet``)::

    python ../Jupyter-Notebook-report-for-mile1/scripts/hf_tables.py \
        data/hf-tables-v5 9c18625 ../Jupyter-Notebook-report-for-mile1/data/m1/hf_tables.json

Đối số: thư mục chứa ``<member>/{papers,references}.parquet``, commit dataset HF tương ứng,
file JSON ra. Phép kiểm giống ``checks.tables`` của ``src/reporting/m1.py`` (repo code): số dòng,
khóa trùng, ID ngoài Range, schema. Dải Range lấy từ ``data/m1/snapshots/<member>.json``.
"""
import json
import pathlib
import sys

import pyarrow.parquet as pq

root, commit, out = pathlib.Path(sys.argv[1]), sys.argv[2], pathlib.Path(sys.argv[3])
snapshots = out.parent / "snapshots"
res = {"source": "tables/<member>/{papers,references}.parquet", "hf_commit": commit, "ranges": {}}
for m in ["bao", "minh", "nghiem", "hai", "lieu"]:
    rng = json.loads((snapshots / f"{m}.json").read_text(encoding="utf-8"))["range"]
    checks = {}
    for name, key in (("papers", ("arxiv_id",)), ("references", ("arxiv_id", "ref_arxiv_id"))):
        table = pq.read_table(root / m / f"{name}.parquet")
        ids = table["arxiv_id"].to_pylist()
        keys = list(zip(*(table[k].to_pylist() for k in key)))
        checks[name] = {
            "valid": True, "rows": table.num_rows, "duplicate_keys": len(keys) - len(set(keys)),
            "outside_range": sum(1 for i in set(ids) if not rng["first"] <= i <= rng["last"]),
            "fields": [{"name": f.name, "type": str(f.type), "nullable": f.nullable}
                       for f in table.schema],
        }
    res["ranges"][m] = checks
out.write_text(json.dumps(res, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
for name in ("papers", "references"):
    print(name, {m: r[name]["rows"] for m, r in res["ranges"].items()},
          sum(r[name]["rows"] for r in res["ranges"].values()))
