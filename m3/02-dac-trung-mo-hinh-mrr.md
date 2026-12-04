---
title: Đặc trưng, mô hình xếp hạng và MRR@5
kernelspec:
  name: python3
  display_name: Python 3
---

Với mỗi BibTeX entry, mô hình xếp hạng các Reference thuộc cùng Publication. Khóa của truy vấn là `(arxiv_id, citation_key)`. Xem [quy ước nhãn và chia tập](https://github.com/hcmus-arxiv-reference/arxiv-reference-matching/blob/main/docs/m3-gan-nhan.md).

## Vì sao chọn bốn tín hiệu?

Trên 5 Publication gán tay của Liệu, phương pháp đối chứng chỉ dùng tiêu đề đưa 151/156 đích lên hạng 1. Một đích đứng hạng 2, một đứng hạng 4 và ba nằm ngoài top 5. Cả năm trường hợp đều thuộc bài `2410.11155`. Nếu tính cả 79 entry rỗng, MRR@5 của phép thử này là (151 + 1/2 + 1/4) / 235 = 0,6457. Mẫu này giải thích việc thử thêm tín hiệu nhận dạng và thư mục. Nó có tập bài và mẫu số riêng.

```{code-cell} python
:tags: [remove-input]
import json
from pathlib import Path
import pandas as pd

root = next(p for p in (Path.cwd(), *Path.cwd().parents) if (p / "myst.yml").is_file())
counts = json.loads((root / "data/m3/lieu-baseline.json").read_text(encoding="utf-8"))
records = []
for pid, item in counts.items():
    ranks = item["ranks"]
    records.append([pid, sum(ranks) + item["missed"] + item["empty"],
                    item["empty"], *ranks, item["missed"],
                    sum(n / rank for rank, n in enumerate(ranks, 1))])
df = pd.DataFrame(records, columns=["Publication", "Entry", "Rỗng", "H1", "H2", "H3",
                                    "H4", "H5", "Ngoài top 5", "Tổng RR"]).set_index("Publication")
df.loc["Tổng"] = df.sum()
df["MRR@5"] = df.pop("Tổng RR") / df["Entry"]
df["Trần MRR@5"] = 1 - df["Rỗng"] / df["Entry"]
df.round(4)
```

Trên valid chính thức có 164 cặp đúng gán tay và 88 cặp đúng gán tự động. Bảng sau đếm các cặp đúng thỏa từng điều kiện, nên một cặp có thể xuất hiện ở nhiều dòng.

```{code-cell} python
:tags: [remove-input]
features = json.loads((root / "data/m3/features-valid.json").read_text(encoding="utf-8"))
pd.DataFrame(features, columns=["Tín hiệu", "Cách tính", "Tay / 164", "Auto / 88"]).set_index("Tín hiệu")
```

Trong Naive Bayes, Jaccard được mã hóa bằng phần nguyên của 5 × Jaccard, độ lệch năm từ 2 trở lên gộp chung, và giá trị thiếu có mức riêng. Ngưỡng 0,8 trong bảng chỉ dùng để mô tả dữ liệu. Nhãn tự động cũng dùng tiêu đề và ID, nên nhóm nhãn tay là căn cứ độc lập hơn để đọc kết quả.

## Huấn luyện và chọn mô hình

Tách theo Publication. Trong train, ghép từng entry với từng Reference của cùng bài. Cặp trùng đích là mẫu dương. Nhãn auto rỗng nhưng chắc chắn tạo mẫu âm, nhãn auto chưa chắc và entry ngoài phiếu tay được bỏ qua. Naive Bayes cộng log tỉ số xác suất của từng mức đặc trưng giữa hai lớp, với làm trơn cộng một. Sắp điểm giảm dần, nếu hòa thì sắp theo mã Reference, lấy tối đa 5 ứng viên.

Trên cùng valid, bốn biến thể Naive Bayes (baseline, strict-id, thêm char 3-gram tiêu đề, thêm họ tác giả) và Logistic Regression trên bộ đặc trưng cuối đều đạt MRR@5 1,0000, kể cả riêng nhóm nhãn tay. Chọn Naive Bayes strict-id theo thứ tự ưu tiên khi hòa. Regex có tiền tố hạn chế nhận nhầm chuỗi số trong DOI hoặc số trang. Sau khi chốt cấu hình mới chấm test một lần. Lượt chính thức sử dụng bốn tín hiệu trên. Đặc trưng ngữ cảnh lấy từ bảng `hierarchy` không được làm trong đồ án; [issue #69](https://github.com/hcmus-arxiv-reference/arxiv-reference-matching/issues/69) đã đóng và ghi thành hạn chế.

## MRR@5 chính thức

Entry có đích ở hạng r ≤ 5 đóng góp 1/r, ngoài top 5 đóng góp 0. MRR chính chia tổng điểm cho số entry có đích. MRR phụ giữ nguyên tử số và thêm nhãn tay rỗng vào mẫu số. Mỗi tập valid/test gồm một Publication tay và một Publication auto từ mỗi Range.

```{code-cell} python
:tags: [remove-input]
metrics = json.loads((root / "data/m3/metrics.json").read_text())
records = []
for part in ("valid", "test"):
    m = metrics[part]
    records.append([part, m["entries"], m["n_with_target"], m["n_with_empty"],
                    m["mrr_at_5"], m["mrr_at_5_with_empty"]])
pd.DataFrame(records, columns=["Tập","Entry","Có đích","Gồm nhãn tay rỗng","MRR@5","MRR@5 phụ"]).set_index("Tập").round(4)
```

Trên test, 83 nhãn tay rỗng đóng góp 0 vào chỉ số phụ. 140 entry auto rỗng nằm ngoài cả hai mẫu số. Điểm chính đo khả năng đưa một đích đã biết lên đầu danh sách; khả năng phát hiện entry không có đích cần một phép đánh giá khác.

## Tái lập

Từ gốc repo code ở commit `143b330` (`main`), lệnh dưới tải dataset public của nhóm (không cần token HF) tại đúng
revision đã nộp, huấn luyện Naive Bayes strict-id và chấm cả tập test:

```bash
python -m scripts.m3_rank --public --revision 4bb9919eb5babacfde6d51b9d482cb03e527505b --final --out data/m3-public-final
```

Revision này chứa cả 6 bảng và thư mục `labels/` (nhãn tay, file nhãn tự động `m3-group-20261201-213113.csv`,
`splits.csv`). Kết quả gồm `metrics.json` và 5 file `tables/<member>/predictions.parquet`, tổng 123.812 dòng. Mỗi dòng
ghi khóa entry, partition, ground truth và tối đa năm ứng viên. Lượt chạy lại ngày 4/12 cho đúng các số MRR@5 ở trên và
predictions giống từng dòng bảng `predictions` của dataset.
[Dataset public](https://huggingface.co/datasets/hcmus-arxiv-reference/arxiv_reference_matching_dataset/tree/4bb9919eb5babacfde6d51b9d482cb03e527505b) ·
predictions gốc ở dataset private, commit `2f2ad5e` (nhãn ở commit `13a0a27`).
