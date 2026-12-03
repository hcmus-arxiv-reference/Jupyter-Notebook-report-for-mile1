"""Trích vài dòng mẫu của năm bảng M1/M2 cho một Publication, để trang báo cáo minh họa schema.

Chạy từ repo code, trên bản tải về của dataset nhóm (``tables/<member>/*.parquet``, cần pyarrow)::

    python ../Jupyter-Notebook-report-for-mile1/scripts/table_samples.py \
        data/hf-tables-v7/bao 2508.02872 2f2ad5e \
        ../Jupyter-Notebook-report-for-mile1/data/table_samples.json

Đối số: thư mục chứa ``{papers,references,elements,hierarchy,bibtex}.parquet`` của một Range,
arXiv ID của Publication làm mẫu, commit dataset HF tương ứng, file JSON ra.

Mọi dòng mẫu thuộc **cùng một Publication**, nên đọc được phép nối giữa các bảng: ``hierarchy``
lấy ba cạnh đầu tiên của Version 1 theo thứ tự file rồi đi ngược lên tới nút gốc, ``elements`` là các nút mà những cạnh đó
nhắc tới (cả nút con lẫn nút cha). Chuỗi dài hơn ``MAX_CHARS`` ký tự bị cắt và thêm dấu ``…``:
báo cáo chỉ minh họa định dạng, không chép lại nội dung bài.
"""
import json
import pathlib
import sys

import pyarrow.compute as pc
import pyarrow.parquet as pq

root, arxiv_id, commit, out = pathlib.Path(sys.argv[1]), sys.argv[2], sys.argv[3], pathlib.Path(sys.argv[4])
MAX_CHARS = 90
ROWS = 6  # số dòng mẫu của bảng papers, references, bibtex


def short(value):
    if isinstance(value, list):
        return [short(v) for v in value[:4]] + (["…"] if len(value) > 4 else [])
    if isinstance(value, str) and len(value) > MAX_CHARS:
        return value[:MAX_CHARS].rstrip() + "…"
    return value


def rows_of(name, limit, filt=None):
    table = pq.read_table(root / f"{name}.parquet")
    total = table.num_rows
    table = table.filter(pc.equal(table["arxiv_id"], arxiv_id))
    if filt is not None:
        table = table.filter(filt(table))
    return total, table, [{k: short(v) for k, v in r.items()} for r in table.slice(0, limit).to_pylist()]


res = {"format": 1, "source": "tables/<member>/<bảng>.parquet", "hf_commit": commit,
       "arxiv_id": arxiv_id, "max_chars": MAX_CHARS, "tables": {}}
for name in ("papers", "references", "bibtex"):
    total, table, sample = rows_of(name, ROWS)
    res["tables"][name] = {"rows_in_range": total, "rows_of_publication": table.num_rows,
                           "schema": [{"name": f.name, "type": str(f.type)} for f in table.schema],
                           "sample": sample}

total, edges, _ = rows_of("hierarchy", 0, lambda t: pc.equal(t["version"], 1))
# Vài cạnh anh em đầu tiên, rồi chuỗi cha của chúng đi lên tới nút gốc của Version.
all_edges = edges.to_pylist()
parent = {r["element_id"]: r for r in all_edges}
sample = all_edges[:3]
node = sample[0]["parent_id"]
while node in parent:
    sample.append(parent[node])
    node = parent[node]["parent_id"]
sample = [{k: short(v) for k, v in r.items()} for r in sample]
res["tables"]["hierarchy"] = {"rows_in_range": total, "rows_of_publication": edges.num_rows,
                              "schema": [{"name": f.name, "type": str(f.type)} for f in edges.schema],
                              "sample": sample}
wanted = {r["element_id"] for r in sample} | {r["parent_id"] for r in sample}
total, nodes, _ = rows_of("elements", 0)
picked = nodes.filter(pc.is_in(nodes["element_id"], value_set=__import__("pyarrow").array(sorted(wanted))))
order = [r["element_id"] for r in sample] + [r["parent_id"] for r in sample]
by_id = {r["element_id"]: r for r in picked.to_pylist()}
seen, elem_sample = set(), []
for eid in order:  # thứ tự xuất hiện trong mẫu hierarchy, mỗi nút một lần
    if eid in by_id and eid not in seen:
        seen.add(eid)
        elem_sample.append({k: short(v) for k, v in by_id[eid].items()})
missing = wanted - set(by_id)
assert not missing, f"parent_id/element_id không có trong elements: {missing}"
res["tables"]["elements"] = {"rows_in_range": total, "rows_of_publication": nodes.num_rows,
                             "schema": [{"name": f.name, "type": str(f.type)} for f in nodes.schema],
                             "sample": elem_sample}
out.write_text(json.dumps(res, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print({k: (v["rows_of_publication"], len(v["sample"])) for k, v in res["tables"].items()})
