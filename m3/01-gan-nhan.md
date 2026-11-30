---
title: Gán nhãn và chia tập theo Publication
kernelspec:
  name: python3
  display_name: Python 3
---

## Gán nhãn tay

Với mỗi BibTeX entry được trích dẫn, người gán nhãn đối chiếu mã arXiv, tiêu đề và tác giả với các Reference của cùng Publication. Cặp `(arxiv_id, citation_key)` xác định dòng cần gán. Người gán điền `ref_arxiv_id` khi tìm thấy Reference tương ứng và để trống khi không tìm được đích phù hợp. Cột `confidence` nhận `sure` hoặc `unsure`. Khi còn phân vân về một đích, người gán có thể điền đích đề xuất, đánh dấu `unsure` và ghi lý do trong `note`. Mỗi bài tay cần ít nhất 20 cặp có đích.

Bảng và biểu đồ tổng hợp số cặp ghép thành công trên 5 bài của Nghiêm sau khi thay ba bài theo [issue #87](https://github.com/hcmus-arxiv-reference/arxiv-reference-matching/issues/87#issuecomment-7212164856).

```{code-cell} python
:tags: [hide-input]
import json
from pathlib import Path
import pandas as pd
from IPython.display import display
root = next(p for p in (Path.cwd(), *Path.cwd().parents) if (p / "myst.yml").exists())
data = json.loads((root / "data/m3/labels-nghiem.json").read_text(encoding="utf-8"))
counts = pd.Series(data, name="Cặp khớp").rename_axis("Publication").sort_index()
display(pd.concat([counts, pd.Series({"Tổng": counts.sum()})]).rename_axis("Publication").to_frame())
```

```{code-cell} python
:tags: [hide-input]
import plotly.express as px
fig = px.bar(counts.reset_index(), x="Publication", y="Cặp khớp")
fig.add_hline(y=20, line_dash="dash", annotation_text="Ngưỡng 20 cặp")
fig.update_xaxes(type="category")
fig.show()
```

## Matcher tự động

Matcher chỉ xét ứng viên trong bảng Reference của bài đang xử lý. Một mã arXiv tường minh trùng ứng viên tạo liên kết trực tiếp. Nếu không có mã, matcher chuẩn hóa tiêu đề rồi tính độ tương đồng Levenshtein, điều chỉnh điểm theo họ tác giả và năm. Ngưỡng độ giống tiêu đề là 0,90, ngưỡng điểm tổng là 0,93 và chênh lệch tối thiểu với ứng viên thứ hai là 0,035. Entry thiếu bằng chứng hoặc có nhiều ứng viên sát điểm được giữ với đích trống và lý do tương ứng.

Khi đánh giá trên nhãn tay của tập train, một dự đoán sai mã ở entry có đích được tính cả một dương tính giả và một âm tính giả. Precision đo tỷ lệ đúng trong số liên kết được dự đoán, recall đo tỷ lệ tìm lại được trong số liên kết có nhãn đích.

## Chia tập

Đơn vị chia là Publication. Mọi entry của cùng một bài thuộc cùng một tập để tránh rò rỉ thông tin. Với seed `20261120`, mỗi Range dành một bài tay và một bài tự động cho valid, cùng một bài tay và một bài tự động cho test. Pool tự động lấy mẫu trong số bài có BibTeX, với kích thước tối thiểu bằng 10% số bài ngoài pool tay (làm tròn lên) và ít nhất 10 bài. Các bài đã gán nhãn còn lại thuộc train. Tệp `splits.csv` ghi lại từng Publication, pool và tập để bước xây dựng đặc trưng và mô hình dùng cùng một cách chia.

[Nguồn phương pháp và quy ước gán nhãn của nhóm](https://github.com/hcmus-arxiv-reference/arxiv-reference-matching/blob/main/docs/m3-gan-nhan.md)
