"""Số liệu tổng của cả báo cáo: bảng kết quả chính, đối chiếu yêu cầu của đề, đối soát số học.

Mọi con số ở đây cộng từ đúng những file mà các trang chi tiết đọc (``data/m1/snapshots``,
``data/m1/benchmark``, ``data/m2/ranges``), nên trang chủ không giữ con số chép tay nào.
"""
from __future__ import annotations

import html

from m1data import BENCHMARKS, HTML, SNAPSHOTS, display, total
from m2data import COLAB, RANGES, md, pd, pt, so, table

# Đường dẫn của từng trang trong site đã build (MyST bỏ tiền tố số của tên file).
PAGES = {
    "m1-method": ("Phương pháp thu thập", "phuong-phap"),
    "m1-results": ("Kết quả thu thập", "ket-qua"),
    "m1-perf": ("Hiệu năng M1", "hieu-nang"),
    "m2-overview": ("Tổng quan Parser", "tong-quan"),
    "m2-source": ("Source và Structure", "source-structure"),
    "m2-normalize": ("Normalize và BibTeX", "normalize-bibtex"),
    "m2-integrate": ("Tích hợp và số liệu", "tich-hop"),
}


def link(key):
    title, slug = PAGES[key]
    return f'<a href="{slug}">{html.escape(title)}</a>'


def _sum(field, block="counts"):
    return sum(s[block][field] for s in SNAPSHOTS.values())


def m1_totals():
    """Số liệu M1 cộng 5 Range, cùng cách tính với trang Kết quả và Hiệu năng."""
    refs = [s["references"] for s in SNAPSHOTS.values()]
    stor = [s["storage"] for s in SNAPSHOTS.values()]
    bench = [s["benchmark"] for s in SNAPSHOTS.values()]
    before = [st["complete_publication_before_bytes"] for st in stor]
    after = [st["complete_publication_retained_bytes"] for st in stor]
    per_pub = [b["seconds_per_publication"] for b in bench]
    return {
        "assigned": total("assigned"), "discovered": total("discovered"), "complete": total("complete"),
        "versions": total("expected_versions"), "tex": total("success"), "non_tex": total("non_tex"),
        "unavailable": total("unavailable"), "download_error": total("download_error"),
        "not_attempted": total("not_attempted"), "references_success": total("references_success"),
        "refs_ok_pubs": sum(r["per_successful_publication"]["n"] for r in refs),
        "references": sum(r["unique_arxiv_pairs"] for r in refs),
        "before_mb": sum(b["sum"] for b in before) / sum(b["n"] for b in before) / 1e6,
        "after_mb": sum(a["sum"] for a in after) / sum(a["n"] for a in after) / 1e6,
        "wall_hours": sum(b["total_wall_seconds"] for b in bench) / 3600,
        "sec_per_pub": sum(p["sum"] for p in per_pub) / sum(p["n"] for p in per_pub),
        "discovery_min": sum(b["discovery_seconds"] for b in bench) / 60,
        "peak_rss_mib": max(b["peak_rss_bytes"] for b in bench) / 2**20,
        "mean_rss_mib": [b["mean_rss_bytes"] / 2**20 for b in bench],
        "peak_disk_gib": max(b["peak_disk_bytes"] for b in bench) / 2**30,
        "final_disk_gib": sum(b["final_disk_bytes"] for b in bench) / 2**30,
    }


def m2_totals():
    """Số liệu M2 cộng 5 Range (lượt chính thức ngày 30/11)."""
    keys = ["publications_total", "publications_succeeded", "versions_total_metadata", "versions_parsed",
            "versions_failed", "versions_empty_non_tex", "versions_empty_unavailable", "versions_missing",
            "elements_before_dedup", "elements_after_dedup", "bibtex_entries_before_dedup",
            "bibtex_entries_after_dedup", "hierarchy_edges", "elapsed_seconds", "output_dir_size_mb",
            "tables_dir_size_mb"]
    t = {k: sum(r[k] for r in RANGES.values()) for k in keys}
    t["full_coverage"] = sum(r["publication_coverage"]["100%"] for r in RANGES.values())
    t["peak_rss_mb"] = max(r["peak_rss_mb"] for r in RANGES.values())
    return t


def headline():
    """Bảng ngắn các con số chính của M1 và M2."""
    a, b = m1_totals(), m2_totals()
    rows = [
        ("M1", "Publication hoàn chỉnh", pt(a["complete"], a["assigned"])),
        ("M1", "Version có source TeX", pt(a["tex"], a["versions"])),
        ("M1", "Reference (có arXiv ID)", f"{so(a['references'])}, trung bình {so(a['references'] / a['refs_ok_pubs'], 1)} mỗi Publication"),
        ("M1", "Kích thước TB mỗi Publication, trước → sau khi bỏ hình",
         f"{so(a['before_mb'], 2)} MB → {so(a['after_mb'], 2)} MB"),
        ("M1", "Thời gian crawl cả 5 Range (Colab CPU)", f"{so(a['wall_hours'], 1)} giờ"),
        ("M2", "Publication parse đủ mọi Version có TeX", pt(b["publications_succeeded"], b["publications_total"])),
        ("M2", "Version TeX parse được", pt(b["versions_parsed"], b["versions_parsed"] + b["versions_failed"])),
        ("M2", "Element trước → sau khử trùng lặp",
         f"{so(b['elements_before_dedup'])} → {so(b['elements_after_dedup'])} "
         f"(−{so(100 * (1 - b['elements_after_dedup'] / b['elements_before_dedup']), 1)}%)"),
        ("M2", "Bảng Parquet M2 (elements, hierarchy, bibtex)", f"{so(b['tables_dir_size_mb'], 1)} MiB"),
    ]
    table(pd.DataFrame(rows, columns=["Milestone", "Chỉ số", "Kết quả"]))


def requirements():
    """Mỗi số liệu đề yêu cầu: giá trị cộng 5 Range và trang chi tiết."""
    a, b = m1_totals(), m2_totals()
    colab = COLAB["metrics"] if COLAB else None
    rows = [
        ("M1", "Số bài thu thập thành công", f"{so(a['complete'])} Publication hoàn chỉnh", "m1-results"),
        ("M1", "Tỉ lệ thành công", pt(a["complete"], a["assigned"]), "m1-results"),
        ("M1", "Kích thước TB mỗi bài trước và sau khi bỏ hình",
         f"{so(a['before_mb'], 2)} MB → {so(a['after_mb'], 2)} MB (−{so(100 * (1 - a['after_mb'] / a['before_mb']), 1)}%)",
         "m1-results"),
        ("M1", "Số Reference TB mỗi bài", so(a["references"] / a["refs_ok_pubs"], 1), "m1-results"),
        ("M1", "Tỉ lệ lấy metadata Reference thành công", pt(a["references_success"], a["discovered"]), "m1-results"),
        ("M1", "Thời gian TB xử lý một bài", f"{so(a['sec_per_pub'], 2)} giây", "m1-perf"),
        ("M1", "Tổng thời gian Discovery", f"{so(a['discovery_min'], 1)} phút", "m1-perf"),
        ("M1", "Tổng thời gian chạy (wall time)", f"{so(a['wall_hours'], 1)} giờ", "m1-perf"),
        ("M1", "RAM lớn nhất", f"{so(a['peak_rss_mib'])} MiB", "m1-perf"),
        ("M1", "RAM trung bình", f"{so(min(a['mean_rss_mib']))}–{so(max(a['mean_rss_mib']))} MiB tùy Range", "m1-perf"),
        ("M1", "Dung lượng đĩa lớn nhất", f"{so(a['peak_disk_gib'], 2)} GiB (một Range)", "m1-perf"),
        ("M1", "Dung lượng output cuối", f"{so(a['final_disk_gib'], 2)} GiB (5 Range)", "m1-perf"),
        ("M1", "Cách crawl, công cụ và thư viện", "Engine `src/crawl/`, snapshot metadata arXiv, arXiv API, Semantic Scholar API, `urllib`", "m1-method"),
        ("M2", "Tỉ lệ parse thành công",
         f"{pt(b['versions_parsed'], b['versions_parsed'] + b['versions_failed'])} Version TeX", "m2-integrate"),
        ("M2", "Độ phủ Version của từng bài",
         f"{pt(b['full_coverage'], b['publications_total'])} Publication phủ 100%", "m2-integrate"),
        ("M2", "Số Element / BibTeX entry trước và sau khử trùng lặp",
         f"Element {so(b['elements_before_dedup'])} → {so(b['elements_after_dedup'])}; "
         f"BibTeX {so(b['bibtex_entries_before_dedup'])} → {so(b['bibtex_entries_after_dedup'])}", "m2-integrate"),
        ("M2", "Cách nhận cấu trúc file, dựng cây, gộp nhiều file", "chọn file gốc, theo `\\input`/`\\include`, khung mục", "m2-source"),
        ("M2", "Cách làm sạch, chuẩn hóa toán, khử trùng lặp Reference", "chuẩn hóa nút, BibTeX, `key_map`", "m2-normalize"),
        ("M2", "Wall time end-to-end",
         f"{so(b['elapsed_seconds'] / 60, 1)} phút (MacBook, 6 tiến trình, 5 Range)"
         + (f"; {so(colab['elapsed_seconds'] / 3600, 2)} giờ cho một Range trên Colab CPU" if colab else ""),
         "m2-integrate"),
        ("M2", "Thời gian TB mỗi Publication",
         f"{so(b['elapsed_seconds'] / b['publications_total'], 2)} giây (MacBook)"
         + (f"; {so(colab['avg_seconds_per_publication'], 2)} giây (Colab CPU)" if colab else ""), "m2-integrate"),
        ("M2", "RAM lớn nhất", f"{so(b['peak_rss_mb'])} MiB (tiến trình chính)"
         + (f"; {so(colab['peak_rss_mb'])} MiB (Colab CPU)" if colab else ""), "m2-integrate"),
        ("M2", "Dung lượng output cuối",
         f"{so(b['output_dir_size_mb'] / 1024, 2)} GiB thư mục ra, trong đó bảng Parquet {so(b['tables_dir_size_mb'], 1)} MiB",
         "m2-integrate"),
    ]
    body = "".join(
        f"<tr><td>{m}</td><td>{html.escape(req)}</td><td>{_code(html.escape(val))}</td><td>{link(page)}</td></tr>"
        for m, req, val, page in rows)
    display(HTML("<table><thead><tr><th>Milestone</th><th>Yêu cầu của đề</th><th>Kết quả</th>"
                 f"<th>Trang</th></tr></thead><tbody>{body}</tbody></table>"))


def _code(text):
    """Đổi `x` thành <code>x</code> trong chuỗi đã escape."""
    parts = text.split("`")
    return "".join(f"<code>{p}</code>" if i % 2 else p for i, p in enumerate(parts))


def reconcile():
    """Đối soát: các phép cộng phải khớp trong từng Milestone và giữa M1 với M2, mỗi Range một dòng."""
    from m2data import ELEMENT_KINDS, MEMBER_NAME
    rows, notes = [], []
    for m, r in RANGES.items():
        c = SNAPSHOTS[m]["counts"]
        m1_sum = c["success"] + c["non_tex"] + c["unavailable"] + c["download_error"] + c["not_attempted"]
        m2_sum = (r["versions_parsed"] + r["versions_empty_non_tex"] + r["versions_empty_unavailable"]
                  + r["versions_failed"] + r["versions_missing"])
        kinds = sum(ELEMENT_KINDS["ranges"][m]["kinds"].values()) if ELEMENT_KINDS else None
        ok = lambda a, b: f"{so(a)} = {so(b)} ✓" if a == b else f"{so(a)} ≠ {so(b)}"
        gap_v = c["expected_versions"] - r["versions_total_metadata"]
        gap_p = c["discovered"] - r["publications_total"]
        rows.append({
            "Range": MEMBER_NAME[m],
            "M1: tổng trạng thái = Version kỳ vọng": ok(m1_sum, c["expected_versions"]),
            "M2: tổng trạng thái = Version trong metadata": ok(m2_sum, r["versions_total_metadata"]),
            "M2: Element theo kind = Element sau khử trùng lặp": "—" if kinds is None else ok(kinds, r["elements_after_dedup"]),
            "Version M1 − Version M2": "0 ✓" if gap_v == 0 else f"{so(gap_v)} (từ {so(gap_p)} Publication)",
        })
        if gap_v:
            notes.append(f"{MEMBER_NAME[m]}: {so(gap_p)} Publication với {so(gap_v)} Version")
    table(pd.DataFrame(rows), "Đối soát số theo Range")
    text = ("Tổng trạng thái M1 là TeX + `non_tex` + không tải được + lỗi tải + chưa thử; tổng trạng thái M2 "
            "là `parsed` + `empty_non_tex` + `empty_unavailable` + `failed` + `missing`. Hai tổng này khớp ở "
            "mọi Range, nghĩa là không Version nào bị bỏ sót khỏi log.")
    if notes:
        text += (" Cột cuối lệch ở " + "; ".join(notes) + ". Parser chỉ nhận Publication có file metadata "
                 "trong corpus đã nộp (`parse_range.py --member`), còn snapshot M1 đếm mọi Publication tìm "
                 "thấy; Range 2409.08594–2409.13593 còn lấy snapshot từ lượt benchmark Colab thay vì lượt "
                 "crawl đã nộp (trang Kết quả thu thập). Các Version này không vào mẫu số của M2.")
    md(text)
