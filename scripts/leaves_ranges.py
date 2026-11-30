"""Đếm Element theo kind và độ dài Sentence (số từ) trong bảng elements, mỗi Range một mục.

Chạy từ repo code, sau ``scripts.parse_range`` của cả 5 Range (cần pyarrow)::

    python ../Jupyter-Notebook-report-for-mile1/scripts/leaves_ranges.py \
        data/parse-v5 ../Jupyter-Notebook-report-for-mile1/data/m2/leaves_ranges.json

Đối số 1 là thư mục chứa ``<member>/tables/elements.parquet`` (sau khử trùng lặp).
Số từ của một Sentence là số mục khi tách ``content`` theo khoảng trắng.
"""
import json, sys, pathlib, statistics
from collections import Counter
import pyarrow.parquet as pq

root, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
res = {"format": 1, "source": f"{root.name}/<m>/tables/elements.parquet (sau khử trùng lặp)", "ranges": {}}
for m in ["bao", "minh", "nghiem", "hai", "lieu"]:
    t = pq.read_table(root / m / "tables" / "elements.parquet", columns=["kind", "content"])
    kinds = t.column("kind").to_pylist()
    words = sorted(len(c.split()) for k, c in zip(kinds, t.column("content").to_pylist()) if k == "sentence")
    res["ranges"][m] = {
        "by_kind": dict(Counter(kinds)),
        "sentence_words_mean": round(statistics.fmean(words), 2),
        "sentence_words_median": statistics.median(words),
        "sentence_words_p95": words[int(0.95 * len(words))],
    }
out.write_text(json.dumps(res, ensure_ascii=False, indent=2) + "\n")
print({m: (r["sentence_words_mean"], r["sentence_words_median"], r["sentence_words_p95"]) for m, r in res["ranges"].items()})
