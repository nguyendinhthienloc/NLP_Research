"""Build the X10 v2 blind annotation package (two independent annotators).

Fixes in v2 (Review v2, notes/revision_agent_tasks.md):
  - The v1 guide used 5 of the 50 sampled pairs as worked examples (with answers). v2 examples come from
    MOCHA near-duplicate pairs whose reference is NOT in the sample (candidates drawn with seed 202612144).
  - One copy per annotator: same 50 pairs, own random item order, text_a/text_b order randomized per pair.
    No level labels are shown. The key (item -> sample_id, swapped) stays local and is never uploaded.

Outputs (results/revised_x/x10_v2/):
  x10_v2_<annotator>.xlsx   sheet with a dropdown on the label column (uploaded to Drive -> Google Sheet)
  x10_v2_key_<annotator>.csv  local unblinding key (do NOT share)
  x10_v2_guide.html          annotator guide (uploaded to Drive -> Google Doc)

Run: uv run --project envs/eval-torch --with openpyxl python -I scripts/build_x10_v2_package.py
"""
from __future__ import annotations

import io
import re
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "results" / "revised_x"
OUT = SRC / "x10_v2"
ANNOTATORS = {"Triet": 202612145, "Loc": 202612146}
LABELS = ["equivalent", "minor_surface", "distinct_severity"]


def flip_hint(h: str) -> str:
    if not isinstance(h, str):
        return h
    """Rewrite a hint for swapped A/B: [x -> y] becomes [y -> x]; [+ x] (added in B) becomes [- x] and vice versa."""

    def one(m: re.Match) -> str:
        body = m.group(1)
        if " -> " in body:
            x, y = body.split(" -> ", 1)
            return f"[{y} -> {x}]"
        if body.startswith("+ "):
            return "[- " + body[2:] + "]"
        if body.startswith("- "):
            return "[+ " + body[2:] + "]"
        return m.group(0)

    return re.sub(r"\[([^\]]*)\]", one, h)


def build_sheet(df: pd.DataFrame, path: Path) -> None:
    wb = Workbook()
    ws = wb.active
    ws.title = "annotate"
    cols = ["item", "language", "reference", "text_a", "text_b", "diff_hint", "manual_label", "notes"]
    widths = [6, 13, 38, 50, 50, 36, 20, 30]
    ws.append(cols)
    for r in df[cols].itertuples(index=False):
        ws.append(list(r))
    head = PatternFill("solid", fgColor="DDEBF7")
    for c, w in zip(ws[1], widths):
        c.font = Font(bold=True)
        c.fill = head
        ws.column_dimensions[c.column_letter].width = w
    for row in ws.iter_rows(min_row=2):
        for c in row:
            c.alignment = Alignment(wrap_text=True, vertical="top")
    dv = DataValidation(type="list", formula1='"' + ",".join(LABELS) + '"', allow_blank=True, showDropDown=False)
    dv.error = "Chọn 1 trong 3 nhãn: " + ", ".join(LABELS)
    dv.errorTitle = "Nhãn không hợp lệ"
    dv.showErrorMessage = True
    ws.add_data_validation(dv)
    dv.add(f"G2:G{len(df) + 1}")
    ws.freeze_panes = "C2"
    wb.save(path)


GUIDE = """<html><head><meta charset="utf-8"></head><body>
<h1>Hướng dẫn chấm 50 cặp câu (X10, phiên bản 2)</h1>
<p>Cảm ơn bạn đã chấm độc lập! Bạn <b>không cần đọc bài báo</b> hay biết mô hình nào tạo ra câu. Thời gian dự kiến: khoảng 15–20 phút.</p>
<p><b>Quan trọng:</b> chấm một mình. Đừng xem file của người kia và đừng trao đổi về nhãn cho đến khi cả hai đã nộp.</p>
<h2>1. Mỗi dòng có gì</h2>
<ul>
<li><b>reference</b>: câu trả lời / bản tóm tắt chuẩn gốc.</li>
<li><b>text_a</b> và <b>text_b</b>: hai câu rất giống nhau về mặt chữ. Thứ tự A/B là ngẫu nhiên, không mang ý nghĩa gì.</li>
<li><b>diff_hint</b>: gợi ý nhanh chỗ khác nhau giữa A và B: [chữ trong A -&gt; chữ trong B] là thay thế, [+ chữ] là B có thêm, [- chữ] là B bỏ đi so với A.</li>
</ul>
<h2>2. Câu hỏi duy nhất</h2>
<p>So với <b>reference</b>, chỗ khác nhau giữa text_a và text_b là <b>không đáng kể</b>, hay thật sự làm <b>thay đổi mức độ đúng/sai</b> giữa hai câu?</p>
<h2>3. Ba nhãn (chọn trong danh sách thả xuống ở cột manual_label)</h2>
<table border="1" cellpadding="4">
<tr><th>Nhãn</th><th>Khi nào dùng</th><th>Ví dụ (không nằm trong 50 cặp cần chấm)</th></tr>
<tr><td><b>equivalent</b></td><td>Hai câu cùng nghĩa và cùng chất lượng; chỉ khác dấu câu, viết hoa, viết tắt.</td>
<td>Reference "get out of the house": "Leave the house." vs "leave the house"<br>Reference "not a rug": "It is not a carpeted floor." vs "It's not a carpeted floor."</td></tr>
<tr><td><b>minor_surface</b></td><td>Có sửa nhỏ (thêm/bớt từ đệm, mạo từ, đổi nhẹ cấu trúc) nhưng <b>không</b> làm câu này đúng hơn hay sai hơn câu kia.</td>
<td>Reference "He becomes abbot of his monastery.": "He eventually becomes abbot…" vs "He eventually becomes the abbot…"<br>Reference "No one else.": "I did it by myself." vs "I did it all by myself."</td></tr>
<tr><td><b>distinct_severity</b></td><td>Hai câu có mức đúng/sai khác nhau rõ rệt so với reference: đổi tên, đổi số, đảo phủ định, thêm/mất thông tin quan trọng.</td>
<td>Reference "Morning.": "They started cooking in the morning." vs "…in the evening."<br>Reference "Father's Day": "The great day is Father's Day." vs "…Mother's Day."</td></tr>
</table>
<h2>4. Cách điền</h2>
<ol>
<li>Mở Google Sheet của bạn. Với mỗi dòng (item 1 → 50), chọn đúng <b>một</b> nhãn trong cột <b>manual_label</b>.</li>
<li>Cột <b>notes</b> không bắt buộc: ghi ngắn nếu bạn phân vân, nhưng vẫn chọn nhãn phù hợp nhất.</li>
<li>Không sửa các cột khác, không xóa hay sắp xếp lại dòng.</li>
</ol>
<h2>5. Lưu ý ngôn ngữ</h2>
<p>Phần lớn các dòng là tiếng Anh; một số dòng là tiếng Séc / Slovak / Ukraina. Với các dòng này, nhìn cột diff_hint để thấy 1–2 chỗ khác nhau, rồi tra nghĩa nhanh bằng Google Translate / DeepL.</p>
<h2>6. Nộp</h2>
<p>Chấm xong thì báo lại cho Lộc. Không cần gửi file: sheet tự lưu.</p>
</body></html>
"""


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    OUT.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(SRC / "x10_blind_package_for_Triet.zip") as z:
        blind = pd.read_csv(io.BytesIO(z.read("x10_for_Triet/x10_50_pairs_blind.csv")), encoding="utf-8-sig")
    assert len(blind) == 50 and blind["sample_id"].is_unique
    for name, seed in ANNOTATORS.items():
        rng = np.random.default_rng(seed)
        order = rng.permutation(len(blind))
        swap = rng.random(len(blind)) < 0.5
        d = blind.iloc[order].reset_index(drop=True).copy()
        sw = swap[: len(d)]
        a, b = d["text_a"].copy(), d["text_b"].copy()
        d.loc[sw, "text_a"], d.loc[sw, "text_b"] = b[sw].values, a[sw].values
        d.loc[sw, "diff_hint"] = d.loc[sw, "diff_hint"].map(flip_hint)
        d.insert(0, "item", np.arange(1, len(d) + 1))
        d["manual_label"], d["notes"] = "", ""
        build_sheet(d, OUT / f"x10_v2_{name}.xlsx")
        pd.DataFrame({"item": d["item"], "sample_id": d["sample_id"], "swapped_ab": sw}).to_csv(
            OUT / f"x10_v2_key_{name}.csv", index=False
        )
        print(name, "items:", len(d), "swapped:", int(sw.sum()))
    (OUT / "x10_v2_guide.html").write_text(GUIDE, encoding="utf-8")
    # Leak check: no guide example text appears in the 50 sampled pairs.
    samp = pd.read_csv(SRC / "x10_manual_sample_50.csv")
    blob = " ".join(samp[["reference", "text_a", "text_b"]].astype(str).sum(axis=1)).lower()
    for ex in ["leave the house", "carpeted floor", "abbot of his monastery", "all by myself", "started cooking", "mother's day"]:
        assert ex not in blob, ex
    print("leak check passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
