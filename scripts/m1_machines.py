"""Gom thông tin máy của từng phiên Colab trong 5 lượt benchmark M1, mỗi Range một mục.

Chạy từ repo code, trên bản tải về của thư mục ``benchmarks/<member>/<run_id>/<stamp>/run.json``
trên dataset nhóm (cần ``huggingface_hub`` để tải, không cần để chạy script)::

    python ../Jupyter-Notebook-report-for-mile1/scripts/m1_machines.py \
        data/hf-bench-runs ../Jupyter-Notebook-report-for-mile1/data/m1/machines.json

Đối số 1 là thư mục chứa ``<member>/run.json``. ``run.json`` do notebook
``notebooks/colab_m1_selftest.ipynb`` ghi: mỗi phiên Colab có một khối ``machine`` (nền tảng, phiên
bản Python, số CPU, RAM, dung lượng đĩa trống lúc bắt đầu). Run ID phải khớp ``run_id`` trong
``data/m1/benchmark/<member>/benchmark_total.json`` của báo cáo, nếu không script dừng.
"""
import json
import pathlib
import sys

root, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
bench = out.parent / "benchmark"
res = {"source": "benchmarks/<member>/<run_id>/<stamp>/run.json", "ranges": {}}
for m in ["bao", "minh", "nghiem", "hai", "lieu"]:
    run = json.loads((root / m / "run.json").read_text(encoding="utf-8"))
    expected = json.loads((bench / m / "benchmark_total.json").read_text(encoding="utf-8"))["run_id"]
    assert run["run_id"] == expected, (m, run["run_id"], expected)
    machines = [s["machine"] for s in run["sessions"]]
    res["ranges"][m] = {
        "run_id": run["run_id"], "sessions": len(machines),
        "cpus": sorted({x["cpus"] for x in machines}),
        "ram_gib": sorted({x["ram_gib"] for x in machines}),
        "disk_free_gib": sorted({x["disk_free_gib"] for x in machines}),
        "python": sorted({x["python"].split()[0] for x in machines}),
        "platform": sorted({x["platform"] for x in machines}),
        "colab": all(x.get("colab") for x in machines),
    }
out.write_text(json.dumps(res, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
for m, r in res["ranges"].items():
    print(m, r["sessions"], r["cpus"], r["ram_gib"], r["python"], r["colab"])
