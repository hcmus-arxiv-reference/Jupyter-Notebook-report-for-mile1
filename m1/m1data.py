"""Đọc số liệu tổng hợp của Milestone 1 cho các trang báo cáo.

Chỉ đọc file trong ``data/m1/``; không gọi mạng, không đọc corpus thô.

- ``snapshots/<member>.json``: snapshot ``scripts/report_m1.py`` của từng Range (tầng
  kiểm chứng, Engine chung). Trang Kết quả, Hiệu năng, Hạn chế đọc tầng này.
- ``benchmark/<member>/benchmark_total.json`` và ``benchmark_samples_all.csv``: số đo
  ``src.merge_benchmarks`` của lượt Colab cùng Range.
- ``members/<github>.json``: số liệu tự báo cáo của pipeline ban đầu từng thành viên.
  Chỉ trang So sánh pipeline đọc tầng này; hai tầng không cộng gộp với nhau.
- ``arxiv_versions.json``: số Version hiện có trên arXiv của từng Range, để đối chiếu.
- ``machines.json``: máy của từng phiên Colab trong lượt benchmark (``scripts/m1_machines.py``).
- ``hf_tables.json``: kiểm tra bảng ``papers``/``references`` đúng như bản đã nộp lên Hugging Face
  (``scripts/hf_tables.py``). Snapshot đếm trên bảng của lượt crawl sinh ra snapshot, có thể khác
  bản đã nộp (Range 2409.08594 lấy snapshot từ lượt benchmark Colab).
"""
from __future__ import annotations

import html
import json
import uuid
from pathlib import Path

import markdown as _markdown
import pandas as pd
from IPython.display import HTML, display

ROOT = next(p for p in [Path.cwd(), *Path.cwd().parents] if (p / "myst.yml").exists())
DATA = ROOT / "data" / "m1"

# Khóa snapshot (tham số MEMBER của notebook Colab) -> (GitHub username, tên hiển thị).
MEMBER_NAMES = {"bao": ("NTBao-coder", "Bảo"), "minh": ("nhminh107", "Minh"),
                "nghiem": ("hohuunghiem", "Nghiêm"), "hai": ("ngochai06", "Hải"),
                "lieu": ("langtucod0n", "Liệu")}
N_RANGES = len(MEMBER_NAMES)  # số Range được giao cho nhóm


# Dải arXiv ID của từng Range (hai đầu đều tính); bảng Thành viên ở trang đầu ghi lại các dải này.
RANGE_IDS = {"bao": "2508.02872–2508.07871", "minh": "2409.18594–2410.03024",
             "nghiem": "2409.08594–2409.13593", "hai": "2412.08848–2412.13847",
             "lieu": "2410.08025–2410.13024"}
# Báo cáo gọi Range theo tên thành viên phụ trách: dải ID dài làm tràn chữ trong bảng và trục hình.
RANGE_LABELS = {k: v[1] for k, v in MEMBER_NAMES.items()}


def name(key):
    """Nhãn hiển thị của một Range: tên thành viên phụ trách (dải ID ở ``RANGE_IDS``)."""
    return RANGE_LABELS.get(key, key)


def _load(path):
    return json.loads(path.read_text(encoding="utf-8"))


SNAPSHOTS = {p.stem: _load(p) for p in sorted((DATA / "snapshots").glob("*.json"))}
if not SNAPSHOTS:
    raise FileNotFoundError(f"Không có snapshot nào trong {DATA / 'snapshots'}")
for _member, _snap in SNAPSHOTS.items():
    if _snap.get("format") != 1:
        raise ValueError(f"{_member}: chỉ hỗ trợ snapshot format 1")

BENCHMARKS = {p.parent.name: _load(p) for p in sorted((DATA / "benchmark").glob("*/benchmark_total.json"))}
_samples = [pd.read_csv(p).assign(member=p.parent.name)
            for p in sorted((DATA / "benchmark").glob("*/benchmark_samples_all.csv"))]
SAMPLES = pd.concat(_samples, ignore_index=True) if _samples else None

HF_TABLES = _load(DATA / "hf_tables.json")

_MACHINES = DATA / "machines.json"
MACHINES = _load(_MACHINES)["ranges"] if _MACHINES.exists() else {}

_ARXIV = DATA / "arxiv_versions.json"
ARXIV_VERSIONS = _load(_ARXIV) if _ARXIV.exists() else None


def so(value, digits=0):
    """Định dạng số kiểu Việt Nam: 12.345 và 3,14."""
    if value is None:
        return "chưa có"
    text = f"{value:,.{digits}f}"
    return text.replace(",", "\x00").replace(".", ",").replace("\x00", ".")


def pt(numerator, denominator, digits=1):
    """Tỉ lệ kèm tử số và mẫu số, ví dụ ``4.941 / 5.000 (98,8%)``."""
    if not denominator:
        return f"{so(numerator)} / {so(denominator)}"
    return f"{so(numerator)} / {so(denominator)} ({so(100 * numerator / denominator, digits)}%)"


def mb(value, digits=2):
    """Byte -> MB thập phân (10^6); ``không ghi lại`` khi Engine của lượt crawl không đo số này."""
    return "không ghi lại" if value is None else f"{so(value / 1e6, digits)} MB"


def md(text):
    """Hiển thị Markdown đã chuyển sang HTML.

    Trang MyST in output ``text/markdown`` của kernel thành văn bản thô (còn nguyên
    ``**`` và dấu backtick), nên phải tự chuyển sang HTML.
    """
    display(HTML(_markdown.markdown(text)))


# ---- Đánh số hình và bảng ----
# MyST 1.5 ghi cứng chữ "Figure" trong caption nên báo cáo tự đánh số: mỗi trang gọi
# ``numbering("<chương>.<trang>")`` ở ô đầu; show(), table(caption=…) và details() lấy số kế tiếp
# theo thứ tự chạy của ô, ví dụ "Hình 1.3.2", "Bảng 2.5.1".
_NUMBERING = {"prefix": None, "figure": 0, "table": 0}


def numbering(prefix):
    """Bắt đầu đánh số cho một trang; ``prefix`` là "<chương>.<trang>"."""
    _NUMBERING.update(prefix=prefix, figure=0, table=0)


def _label(kind):
    """Số kế tiếp của ``kind`` ("figure" hoặc "table"), ``None`` khi trang chưa gọi numbering()."""
    if _NUMBERING["prefix"] is None:
        return None
    _NUMBERING[kind] += 1
    word = "Hình" if kind == "figure" else "Bảng"
    return f"{word} {_NUMBERING['prefix']}.{_NUMBERING[kind]}"


def _caption(kind, text):
    """Dòng chú thích HTML: số in đậm, rồi nội dung (đã escape)."""
    label = _label(kind)
    head = f"<strong>{label}.</strong> " if label else ""
    body = html.escape(text) if text else ""
    return (f'<p style="font-weight:600;font-size:1.05em;margin:1.25em 0 0.25em">{head}{body}</p>'
            if head or body else "")


def figure_caption(text):
    """Chú thích có số cho một hình tĩnh (ảnh SVG chèn bằng Markdown ngay sau ô này).

    Ảnh phải nằm trong Markdown để MyST chép nó vào bản build; ô code chỉ in dòng
    "Hình <chương>.<trang>.<n>" để hình tĩnh và hình Plotly dùng chung một dãy số.
    """
    display(HTML(_caption("figure", text)))


PLOTLY_CDN = "https://cdn.plot.ly/plotly-3.7.0.min.js"


def show(fig, top=50):
    """Hiển thị hình Plotly tương tác trong trang HTML; ``top`` là lề trên (chỗ cho tiêu đề và chú thích).

    Trang MyST chèn output bằng JavaScript sau khi trang tải, nên lệnh vẽ có thể chạy trước
    khi file Plotly từ CDN tải xong (lỗi ``Plotly is not defined``, để lại khung trống). Vì
    vậy mỗi hình chỉ thêm thẻ ``<script>`` CDN một lần cho cả trang và vẽ khi Plotly đã sẵn sàng.

    Tiêu đề hình được đưa ra ngoài thành một dòng HTML phía trên: tiêu đề của Plotly không tự
    xuống dòng nên bị cắt khi màn hình hẹp, còn dòng HTML thì tự xuống dòng. Lề trên vì vậy
    bớt đi 30 px (phần trước đây dành cho tiêu đề).

    Trên màn hình hẹp (khung dưới 500 px, cỡ điện thoại): nhãn số đặt ngoài cột được phép vẽ
    tràn ra khỏi vùng trục (``cliponaxis=False``), chữ trong hình nhỏ lại còn 10 px, chú giải dọc
    chuyển thành hàng ngang phía trên (khung cao thêm 120 px), tên trục ngang dài được xuống dòng,
    và thanh công cụ của Plotly bị ẩn để không đè lên chú giải.
    """
    title = fig.layout.title.text
    if title:
        fig.update_layout(title_text=None)
        top = max(top - 30, 20)
    fig.update_traces(cliponaxis=False, selector=dict(type="bar"))
    fig.update_layout(template="plotly_white", margin=dict(l=40, r=20, t=top, b=40))
    height = fig.layout.height or 450
    div_id = f"plot-{uuid.uuid4().hex}"
    spec = fig.to_json().replace("</", "<\\/")  # không để chuỗi "</script>" trong dữ liệu đóng thẻ sớm
    heading = _caption("figure", title)
    display(HTML(f"""{heading}<div id="{div_id}" style="height:{height}px;width:100%"></div>
<script>(function () {{
  var spec = {spec};
  function draw() {{
    var box = document.getElementById("{div_id}");
    if (box.clientWidth < 500) {{
      var L = spec.layout;
      L.font = Object.assign({{}}, L.font, {{size: 10}});
      L.margin = Object.assign({{}}, L.margin, {{r: 45}});
      // Chú giải dọc bên phải chiếm gần nửa bề rộng: chuyển thành hàng ngang phía trên hình.
      if (L.updatemenus && L.updatemenus.length) {{
        // Có menu chọn Range ở góc trên: chú giải xuống dưới hình để không đè lên menu.
        L.legend = Object.assign({{}}, L.legend, {{orientation: "h", x: 0, xanchor: "left", y: -0.3, yanchor: "top"}});
        L.margin = Object.assign({{}}, L.margin, {{b: 140}});
        var h0 = (L.height || box.clientHeight) + 120;
        box.style.height = h0 + "px";
        if (L.height) L.height = h0;
      }} else if (!L.legend || L.legend.orientation !== "h") {{
        L.legend = Object.assign({{}}, L.legend, {{orientation: "h", x: 0, xanchor: "left", y: 1.02, yanchor: "bottom"}});
        var h = (L.height || box.clientHeight) + 120;
        box.style.height = h + "px";
        if (L.height) L.height = h;
      }}
      // Tên trục ngang dài: xuống dòng ở khoảng trắng gần giữa.
      var t = L.xaxis && L.xaxis.title;
      if (t && t.text && t.text.length > 28 && t.text.indexOf("<br>") < 0) {{
        var mid = t.text.indexOf(" ", Math.floor(t.text.length / 2) - 4);
        if (mid > 0) t.text = t.text.slice(0, mid) + "<br>" + t.text.slice(mid + 1);
      }}
    }}
    Plotly.newPlot("{div_id}", spec.data, spec.layout,
                   {{responsive: true, displaylogo: false, displayModeBar: box.clientWidth >= 500 ? "hover" : false}});
  }}
  if (window.Plotly) {{ draw(); return; }}
  var tag = document.getElementById("plotly-cdn");
  if (!tag) {{
    tag = document.createElement("script");
    tag.id = "plotly-cdn";
    tag.src = "{PLOTLY_CDN}";
    document.head.appendChild(tag);
  }}
  tag.addEventListener("load", draw);
}})();</script>"""))


# ---- Bộ lọc Range trên biểu đồ ----
# Menu thả xuống của Plotly (``updatemenus``) chạy hoàn toàn trong trình duyệt, không cần kernel,
# nên vẫn dùng được trên bản deploy tĩnh. Hai cách dùng:
# - ``range_menu_traces``: mỗi trace là một Range (``color="Range"``); chọn một Range thì chỉ hiện trace đó.
# - ``range_menu_views``: dữ liệu khác nhau theo Range (cộng 5 Range, hoặc từng Range); chọn một Range thì
#   thay ``x``/``y``/``text``/``customdata`` của từng trace bằng số của Range đó.
ALL_RANGES = "Cả 5 Range"


def _menu(fig, buttons):
    fig.update_layout(updatemenus=[dict(
        type="dropdown", buttons=buttons, active=0, showactive=True, direction="down",
        x=0, xanchor="left", y=1.0, yanchor="bottom", pad=dict(b=8),
        bgcolor="white", bordercolor="#bbb", font=dict(size=12))])
    return fig


def range_menu_traces(fig, all_label=ALL_RANGES):
    """Menu chọn Range cho hình có mỗi trace là một Range (tên trace là nhãn Range)."""
    names = [t.name for t in fig.data]
    buttons = [dict(label=all_label, method="restyle", args=[{"visible": [True] * len(names)}])]
    buttons += [dict(label=n, method="restyle", args=[{"visible": [m == n for m in names]}])
                for n in dict.fromkeys(names)]
    return _menu(fig, buttons)


def range_menu_views(fig, views):
    """Menu chọn Range khi số liệu đổi theo Range.

    ``views``: danh sách ``(nhãn, [dict thuộc tính cho trace 0, trace 1, …])``; mục đầu là số đang vẽ
    (thường là cả 5 Range). Mỗi dict có các khóa như ``x``, ``y``, ``text``, ``customdata``; mọi mục phải
    dùng cùng tập khóa.
    """
    buttons = []
    for label, traces in views:
        keys = sorted({k for t in traces for k in t})
        args = {k: [list(t.get(k, [])) for t in traces] for k in keys}
        buttons.append(dict(label=label, method="restyle", args=[args]))
    return _menu(fig, buttons)


def table(df, caption=None, **formats):
    """Bảng HTML không có cột index; mọi chuỗi được escape (giữ ``<id>``, ``v<n>``).

    ``caption``: chú thích đặt trên bảng, kèm số bảng khi trang đã gọi numbering().
    """
    style = df.style.format(na_rep="—", escape="html").hide(axis="index")
    if formats:
        style = style.format(formats, na_rep="—", escape="html")
    if caption is not None:
        display(HTML(_caption("table", caption)))
    display(style)


# Màu của các biểu đồ tóm tắt: một màu chính, một màu phụ (đã kiểm bằng bộ kiểm bảng màu
# của skill dataviz: tách biệt cả với người mù màu), và xám cho số "trước" làm mốc so sánh.
COLOR_MAIN, COLOR_SECOND, COLOR_BASE = "#2a78d6", "#eb6834", "#8a8880"


def details(summary, df, **formats):
    """Bảng chi tiết thu gọn trong ``<details>``; biểu đồ phía trên đã tóm tắt các số này."""
    style = df.style.format(na_rep="—", escape="html").hide(axis="index")
    if formats:
        style = style.format(formats, na_rep="—", escape="html")
    label = _label("table")
    head = f"{label}. " if label else ""
    display(HTML(f"<details><summary><strong>{head}{html.escape(summary)}</strong></summary>"
                 f"{style.to_html()}</details>"))


def range_text(rng):
    """Range dạng ``a – b``; Range nhiều Đoạn ghi từng Đoạn."""
    if rng.get("segments"):
        return "; ".join(f"{a} – {b}" for a, b in rng["segments"])
    return f"{rng['first']} – {rng['last']}"


def counts_frame():
    """Một dòng mỗi Range có snapshot, cộng dòng tổng."""
    rows = []
    for member, snap in SNAPSHOTS.items():
        c = snap["counts"]
        rows.append({"Range": name(member),
                     "ID được giao": c["assigned"], "Publication tìm thấy": c["discovered"],
                     "Publication hoàn chỉnh": c["complete"], "Version kỳ vọng": c["expected_versions"],
                     "Version có TeX": c["success"], "Version non-TeX": c["non_tex"],
                     "Version không tải được": c["unavailable"] + c["download_error"] + c["not_attempted"],
                     "References thành công": c["references_success"]})
    df = pd.DataFrame(rows)
    if len(df) > 1:
        total = df.drop(columns=["Range"]).sum()
        df = pd.concat([df, pd.DataFrame([{"Range": "Tổng", **total}])], ignore_index=True)
    return df


def total(key):
    return sum(s["counts"][key] for s in SNAPSHOTS.values())


def snapshot_scope():
    times = ", ".join(f"{name(m)}: {s['snapshot_at'][:10]}" for m, s in SNAPSHOTS.items())
    return (f"Số liệu lấy từ **{len(SNAPSHOTS)}/{N_RANGES} Range** của nhóm. "
            f"Ngày snapshot (UTC): {times}.")


def revision_lookups(snap):
    """Số request tra ngày Version: Version 2..k-1 mỗi Publication (Version k có sẵn trong lô)."""
    return sum(max(row["versions"] - 2, 0) * row["publications"] for row in snap["versions_distribution"])


# ---- Tầng tự báo cáo: data/m1/members/<github-username>.json ----

MEMBERS = {p.stem: _load(p) for p in sorted((DATA / "members").glob("*.json")) if not p.stem.startswith("_")}

VERIFICATION = {
    "validated": "Đã kiểm bằng report_m1/validator của nhóm",
    "self_checked": "Thành viên tự kiểm manifest/checksum và schema",
    "file_check": "Chỉ kiểm trạng thái và sự hiện diện file",
    "download_state": "Chỉ biết archive tải thành công",
    "none": "Chưa có số liệu",
}


def all_members():
    """Pipeline ban đầu của các thành viên, theo thứ tự Range."""
    return sorted(MEMBERS.values(), key=lambda m: m["range"]["first"])


# ---- Dòng mẫu của các bảng: data/table_samples.json (scripts/table_samples.py) ----

_SAMPLES = ROOT / "data" / "table_samples.json"
TABLE_SAMPLES = _load(_SAMPLES) if _SAMPLES.exists() else None


def _cell(value):
    if value is None:
        return None
    if isinstance(value, list):
        return "[" + ", ".join(f'"{v}"' if v != "…" else v for v in value) + "]"
    return value


def sample_table(name, describe=None):
    """Kiểu từng cột và vài dòng thật của bảng ``name``, cùng một Publication cho mọi bảng.

    ``describe``: ý nghĩa từng cột, hiện cùng kiểu dữ liệu ở dòng tiêu đề của bảng mẫu.
    """
    if TABLE_SAMPLES is None:
        md("*Chưa có `data/table_samples.json`.*")
        return
    t = TABLE_SAMPLES["tables"][name]
    types = {f["name"]: f["type"].replace("list<element: string>", "list<string>") for f in t["schema"]}
    df = pd.DataFrame([{k: _cell(v) for k, v in row.items()} for row in t["sample"]])
    if describe:
        details(f"Ý nghĩa và kiểu của {len(types)} cột bảng {name}", pd.DataFrame(
            [{"Cột": c, "Kiểu": ty, "Ý nghĩa": describe.get(c, "")} for c, ty in types.items()]))
    df.columns = [f"{c} ({types[c]})" for c in df.columns]
    table(df, f"Dòng mẫu của bảng {name}")
    md(f"{len(t['sample'])} trên {so(t['rows_of_publication'])} dòng của Publication "
       f"`{TABLE_SAMPLES['arxiv_id']}` (bảng của Range có {so(t['rows_in_range'])} dòng), lấy từ "
       f"`tables/<Range>/{name}.parquet` ở commit dataset `{TABLE_SAMPLES['hf_commit']}`. Chuỗi dài hơn "
       f"{TABLE_SAMPLES['max_chars']} ký tự bị cắt, kết thúc bằng `…`; danh sách chỉ hiện 4 phần tử đầu.")
