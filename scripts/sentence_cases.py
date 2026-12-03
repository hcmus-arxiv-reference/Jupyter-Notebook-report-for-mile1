"""Chấm bộ tách câu của Parser trên bộ 40 câu khó, so với cách tách ngây thơ.

Chạy từ repo code (chỉ cần thư viện chuẩn)::

    python ../Jupyter-Notebook-report-for-mile1/scripts/sentence_cases.py \
        . ../Jupyter-Notebook-report-for-mile1/data/m2/sentence_cases.json

Đối số 1 là thư mục repo code. Script nạp riêng ``src/parse/sentences.py`` (không nạp cả gói
``src.parse``, để không cần pyarrow) và chấm trên ``tests/fixtures/m2/hard-sentences/cases.json``.
Một ca đạt khi danh sách câu tách ra trùng khớp từng ký tự với ``expected``.

Cách tách ngây thơ cắt sau mọi dấu ``.``, ``!``, ``?`` có khoảng trắng phía sau. Đây là mốc so
sánh, cho thấy mỗi luật bảo vệ của bộ tách cứu được những ca nào.
"""
import importlib.util
import json
import pathlib
import re
import subprocess
import sys

repo, out = pathlib.Path(sys.argv[1]).resolve(), pathlib.Path(sys.argv[2])
spec = importlib.util.spec_from_file_location("sentences", repo / "src" / "parse" / "sentences.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
cases = json.loads((repo / "tests/fixtures/m2/hard-sentences/cases.json").read_text(encoding="utf-8"))


def naive(text):
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", text.strip()) if s.strip()]


def group(case_id):
    """Nhóm ca theo tiền tố id: ``abbreviation_ie_01`` -> ``abbreviation``; câu thường gộp vào ``basic``."""
    head = case_id.split("_")[0]
    return "basic" if head in ("basic", "question", "exclamation", "no") else head


splitters = {"rule": module.split_sentences, "naive": naive}
res = {
    "format": 1,
    "source": "tests/fixtures/m2/hard-sentences/cases.json",
    "code_commit": subprocess.run(["git", "-C", str(repo), "rev-parse", "--short", "HEAD"],
                                  capture_output=True, text=True, check=True).stdout.strip(),
    "cases": len(cases),
    "splitters": {},
}
for name, split in splitters.items():
    by_group = {}
    for case in cases:
        g = by_group.setdefault(group(case["id"]), {"cases": 0, "passed": 0})
        g["cases"] += 1
        g["passed"] += split(case["input"]) == case["expected"]
    res["splitters"][name] = {"passed": sum(g["passed"] for g in by_group.values()), "by_group": by_group}
out.write_text(json.dumps(res, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print({n: s["passed"] for n, s in res["splitters"].items()}, "/", len(cases))
