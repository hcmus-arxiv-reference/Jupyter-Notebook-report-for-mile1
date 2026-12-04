"""Đếm Element theo kind trong bảng elements của lượt parse cuối, mỗi Range một mục.

Chạy từ repo code, sau ``scripts.parse_range`` của cả 5 Range (cần pyarrow)::

    python ../Jupyter-Notebook-report-for-mile1/scripts/element_kinds.py \
        data/parse-v3 ../Jupyter-Notebook-report-for-mile1/data/m2/element_kinds.json

Đối số 1 là thư mục chứa ``<member>/metrics.json`` và ``<member>/tables/elements.parquet``.
Tổng mỗi Range phải bằng ``elements_after_dedup`` trong metrics, nếu không script dừng.
"""
import json, sys, pathlib
from collections import Counter
import pyarrow.parquet as pq
root, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
res = {"source": "<member>/tables/elements.parquet", "ranges": {}}
for m in ["bao", "minh", "nghiem", "hai", "lieu"]:
    metrics = json.loads((root / m / "metrics.json").read_text())
    t = pq.read_table(root / m / "tables" / "elements.parquet", columns=["kind"])
    c = Counter(t.column("kind").to_pylist())
    assert sum(c.values()) == metrics["elements_after_dedup"], m
    res["ranges"][m] = {"git_commit": metrics["git_commit"], "kinds": dict(sorted(c.items()))}
out.write_text(json.dumps(res, ensure_ascii=False, indent=2) + "\n")
tot = Counter()
for r in res["ranges"].values(): tot.update(r["kinds"])
print(tot.most_common(), sum(tot.values()))
