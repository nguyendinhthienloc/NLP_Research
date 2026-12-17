# Cẩm nang dự án dễ hiểu (dành cho sinh viên năm 2 mới vào nghề NLP)

**Bản thảo ACL** · [Agreement Is Not Validity: Label Collisions and Aggregation Mislead Synthetic Data Evaluation](../paper/main.tex)
**Thư mục Drive tổng hợp (PDF, slides, bảng kết quả & Literature Review):** [`NLP_MetaEval`](https://drive.google.com/drive/folders/1FZddIohJf_7Rpi1NxTMeIKSRpYa7rL-l)

Cẩm nang này dùng cho bài thuyết trình và báo cáo môn học. Phần tiếng Việt vẫn có trong báo cáo và slide. Bản thảo ACL tập trung vào cách kiểm tra dữ liệu tổng hợp. Xem [kế hoạch nhóm](../docs/plan.md) để biết những việc còn đang thảo luận.

---

## 1. Dự án này đang giải quyết bài toán gì?

Hãy tưởng tượng bạn xây dựng một hệ thống AI tóm tắt văn bản hoặc trả lời câu hỏi. Làm sao biết AI viết hay hay dở?
- **Cách chuẩn nhất:** Nhờ **con người** đọc và chấm điểm từng câu trả lời (1–5 điểm). Nhưng thuê người chấm vừa **đắt**, vừa **chậm**, và trên thế giới chủ yếu chỉ có dữ liệu tiếng Anh — **tiếng Việt rất thiếu**.
- **Cách nhanh hơn:** Dùng **thước đo tự động (metric)** như `BLEU`, `ROUGE`, `BERTScore`, `BLEURT`, `COMET`, hoặc `LLM-as-a-Judge` (nhờ một AI lớn chấm điểm).
- **Câu hỏi sống còn (Meta-Evaluation):** Làm sao biết thước đo tự động nào **chấm giống người thật nhất**?
  - Nếu có sẵn điểm người thật $h(x)$: ta đo độ đồng thuận giữa thước đo $k$ và người thật $\to$ gọi là **$r_{\text{hum}}^{(k)}$** (*correlation với người*).
  - Nếu **không** có điểm người thật: bài báo gốc **Eigler et al. (ACL 2026 SRW)** đề xuất một ý tưởng rất thông minh:
    > *Lấy câu đáp án chuẩn $r$, nhờ một LLM tự "phá hỏng" nó theo 6 mức độ từ 0 (gần như giữ nguyên) đến 5 (sai hoàn toàn). Nếu một thước đo tốt, nó phải chấm điểm giảm dần từ mức 0 xuống mức 5!*

Độ đồng thuận giữa điểm thước đo và mức phá hỏng $-\ell$ gọi là **$r_{\text{syn}}^{(k)}$** (*correlation trên dữ liệu giả lập*).  
Độ giống nhau giữa bảng xếp hạng 28 thước đo theo $r_{\text{syn}}$ và bảng xếp hạng theo người thật $r_{\text{hum}}$ gọi là **Meta-Correlation ($\text{MC}$)** (từ $-1$ đến $+1$, càng gần $+1$ càng tốt).

---

## 2. Chúng ta phát hiện ra "vết nứt" gì ở bài báo gốc?

Có hai vấn đề khi đánh giá dữ liệu tổng hợp và một vấn đề riêng khi tính điểm tiếng Việt.

1. **Lỗi trùng lặp nhãn (Label Collision):**
   - Trong tập hỏi đáp ngắn tiếng Anh (**MOCHA**), có tới **17,8% – 59,7%** số câu mà LLM sinh ra **câu chữ giống hệt nhau từng ký tự** ở 2 mức lỗi khác nhau!
   - Ví dụ thật trong dữ liệu (Qwen 3 zero-shot): Mức 0 ("paraphrase sạch") và Mức 5 ("bịa đặt hoàn toàn") có **27 trường hợp giống nhau y hệt**!
   - **Nghịch lý:** Mô hình nhiễu nhất (**Qwen 3 30B zero-shot**, ~59% câu bị trùng) lại đạt điểm $\text{MC}$ **cao nhất bài báo (`0,872`)**.
   - Khi bỏ toàn bộ câu hỏi có đáp án trùng, MC của Qwen zero-shot giảm từ `0,872` xuống `0,541`. Cách lọc này cũng thay đổi tập câu hỏi được đánh giá. Xem [kết quả E1](../results/e1/summary.md).

2. **Lỗi "thiên kiến chọn mẫu" & "trộn độ khó" (Selection Bias & Pooling Confound):**
   - Nếu cứ thấy trùng là xóa thẳng tay (*hard filtering*), Qwen-zs chỉ còn `592` câu trong khi Llama 3.3-fs còn `1.181` câu — so sánh 2 tập lệch cỡ là không công bằng.
   - Nhóm so sánh cả sáu cấu hình trên cùng 134 câu hỏi không có đáp án trùng. Tập nhỏ này có thể khác tập ban đầu về độ khó.
   - Trong [thí nghiệm mô phỏng](../paper/sections/04-finding-noise.tex), sao chép đáp án sang mức kế tiếp và sao chép theo chiều ngược lại có thể làm MC thay đổi theo hai hướng khác nhau.

3. **Lỗi trên tiếng Việt:**
   - Thư viện `ROUGE` mặc định dùng regex `[a-z0-9]+` nên **xóa sạch dấu tiếng Việt** và cắt nát âm tiết (`Tự tin` bị cắt thành `t`, `tin`!).
   - Trên `4.887` bản tóm tắt tiếng Việt thật (**SEAHORSE**), lỗi này thổi phồng điểm ROUGE-1 từ `0,326` lên tận `0,523`!

*(Lưu ý quan trọng: Khi kiểm toán thêm 2 bài Rank A/A\* là **DHP Benchmark** và **Dual-Perspective**, nhóm thấy họ **không** bị trùng lặp nặng như Eigler vì DHP dùng luật cắt ghép chữ còn Dual-Perspective tạo tập tổng hợp kiểm soát — nhưng cả 2 vẫn thiếu khoảng tin cậy thống kê, thiếu gắn kết trực tiếp với nhãn người thật, và chưa hỗ trợ tiếng Việt.)*

---

## 3. Nhóm đã thử những cách nào?

Mỗi cách dưới đây trả lời một câu hỏi riêng. Ví dụ, phát hiện hai đáp án giống nhau rất dễ. Muốn biết hai đáp án khác chữ có khác chất lượng hay không, người đọc cần xem cả câu hỏi và đoạn văn gốc.

### Phát hiện câu trùng và xử lý tiếng Việt
- **Trọng số tin cậy $w_i = e^{-\alpha n_{\text{dup}}}$:** Thay vì xóa thẳng tay câu bị trùng, ta chấm cho mỗi câu một trọng số từ `0` đến `1`. Câu nào không trùng ($n_{\text{dup}} = 0$) được giữ nguyên trọng số $w_i = 1$; câu nào trùng càng nhiều cặp thì trọng số giảm theo hàm mũ về gần `0`.
- **Bản vá ROUGE tiếng Việt:** Giữ nguyên Unicode tiếng Việt + chuẩn hóa dấu kiểu cũ/mới (`hoà` $\to$ `hòa`) trước khi tính ROUGE.

### So sánh các cách tính điểm
- **RW-MC** giảm trọng số của câu hỏi có nhiều đáp án trùng.
- **Strat-MC** tính tương quan riêng cho từng câu hỏi rồi lấy trung bình. **Stratified RW-MC** còn điều chỉnh trọng số khi lấy trung bình. Kết quả phụ thuộc vào mô hình và cách đặt lời nhắc.
- **Family-MC** gom các cấu hình cùng họ để xem kết luận có phụ thuộc vào một nhóm thước đo hay không.

### Dùng điểm của AI khi chỉ có ít đánh giá của người đọc
> **Hiểu `PPI++` trong 30 giây (không cần giỏi xác suất):**  
> Giả sử bạn có **4.000 bản tóm tắt tiếng Việt** cần đánh giá.
> - Nếu chỉ dùng **AI chấm hết 4.000 bài** (`proxy_only`): rẻ, nhanh, nhưng AI bị **lệch** so với người thật.
> - Nếu chỉ thuê **người chấm 100 bài** (`human_only`): đúng ý người thật, nhưng vì ít mẫu nên **sai số lớn** (khoảng tin cậy rộng ngoác).
> - **Ý tưởng `PPI++` (Prediction-Powered Inference) có 5-fold cross-fitting:** Ta lấy điểm người thật trên $n$ bài ($\hat{\theta}_{\text{người}}(n)$), **CỘNG THÊM** phần hiệu chỉnh bằng AI tính từ chênh lệch giữa toàn bộ tập lớn và đúng $n$ bài đó:
>   $$\hat{\theta}_{\text{PPI++}} = \hat{\theta}_{\text{người}}(n) + \hat{\lambda}_k\Big(\hat{\theta}_{\text{AI (toàn tập)}} - \hat{\theta}_{\text{AI}}(n)\Big)$$
>   Khi trọng số bằng 0, kết quả chỉ dựa vào đánh giá của người đọc.
>
> Trong [thí nghiệm hiệu chỉnh](../paper/sections/07-calibration.tex), cách này giúp giảm sai số trên MOCHA. Với một số mô hình chấm bài tóm tắt, lợi ích chưa rõ. Khoảng tin cậy cũng có thể hẹp quá mức.

---

## 4. Bản đồ thư mục trong repo (File nào để làm gì?)

| Thư mục / File | Chức năng | Lệnh chạy thường dùng |
| :--- | :--- | :--- |
| `src/mcaudit/` | Thư viện lõi của nhóm (`diagnostics.py`, `estimators.py`, `ppi_meta.py`, `vi_metrics.py`) | Được import bởi các file trong `scripts/` |
| `scripts/e1_*.py` | Tái lập kết quả bài báo gốc (giữ nguyên, không sửa để đảm bảo kiểm chứng) | `uv run --project envs/eval-torch python -I scripts/e1_analyze.py` |
| `scripts/e2..e6_*.py` | Các thí nghiệm mới của nhóm (tập giao sạch, tiêm nhiễu, RW-MC, PPI++, SEAHORSE VI) | `uv run --project envs/eval-torch python -I scripts/e2_intersection_and_noise.py` |
| `scripts/recompute_unified_tables.py` | Script tổng hợp tính lại toàn bộ bảng thống nhất (Tier 1 + 5-fold cross-fitted `PPI++` + SEAHORSE + DHP/Dual) | `uv run --project envs/eval-torch python -I scripts/recompute_unified_tables.py` |
| `notebooks/phase2_t4_llm_judge_and_phobert.ipynb` | Notebook Colab T4 (16 GB) chạy LLM judge 4-bit (`Qwen2.5-7B`, `Llama-3.1-8B`) + mBERT/XLM-R | Chạy trên Google Colab T4, tự lưu vào `MyDrive/NLP_MetaEval/phase2_colab_raw` |
| `results/e1..e6/` & `results/phase2/` | Bảng kết quả `.csv` và tóm tắt `.md` do code tự sinh ra (không bao giờ gõ tay số!) | Mở đọc `ppi_unified_all.csv` hoặc `summary.md` |
| `slides/slides.tex` & `slides/script.md` | Slide thuyết trình + kịch bản nói tiếng Anh kèm hướng dẫn phát âm | `cd slides; latexmk` $\to$ ra `slides/build/slides.pdf` |
| `paper/main.tex` & `paper/sections/` | Bản thảo bài báo ACL | `cd paper; latexmk` $\to$ ra `paper/build/main.pdf` |
| `docs/plan.md`, `docs/protocol.md`, `docs/RESEARCH-LOG.md` | Kế hoạch nhóm, đặc tả thí nghiệm (pre-registration), và nhật ký nghiên cứu | Cập nhật mỗi khi chạy thí nghiệm hoặc đổi quyết định |

---

## 5. 5 câu hỏi thầy cô / reviewer hay hỏi nhất & cách trả lời ngắn gọn

1. **"Sao không tự để thành viên trong nhóm chấm mù 100 mẫu cho nhanh?"**
   - Nhóm dùng điểm của người đọc có sẵn trong các bộ dữ liệu để đánh giá thước đo. Việc hai thành viên kiểm tra các cặp đáp án gần giống nhau là một bước phân tích lỗi riêng.
2. **"Tại sao trên SEAHORSE tiếng Việt, giữ dấu giúp ROUGE-1 (+0,030) và ROUGE-L (+0,021) tăng, nhưng ROUGE-2 (-0,011) và ROUGE-4 (-0,025) lại giảm nhẹ?"**
   - *Trả lời:* Rất tự nhiên! Khi giữ nguyên dấu, các cụm 2-âm-tiết và 4-âm-tiết trở nên **thưa (sparse)** hơn hẳn (điểm trung bình ROUGE-4 tụt còn `0,049`). Trong khi đó, lỗi cắt vụn âm tiết của ASCII vô tình biến ROUGE-2/4 thành dạng khớp ký tự mờ (gần giống `chrF`). Báo cáo thẳng sự đánh đổi này cho thấy nghiên cứu khách quan, không giấu số.
3. **"Tại sao DHP và Dual-Perspective không có lỗi trùng lặp cao như Eigler et al.?"**
   - *Trả lời:* Nhóm đã kiểm toán trực tiếp cả 2 tập công khai: DHP dùng phép sửa theo luật lập trình (`token_delete`, `typo`) nên chỉ trùng `0–1%`; Dual-Perspective xây tập cân bằng tổng hợp nên trùng `0%`. Điều này giúp nhóm xác định chính xác **ranh giới lỗi**: trùng lặp nặng xảy ra ở *LLM-prompted short-text* (MOCHA, CUS-QA), còn `PPI++` là giải pháp tổng quát giải quyết bài toán thiếu nhãn người và thiếu khoảng tin cậy trên *mọi* benchmark.
4. **"Lọc câu hỏi có đáp án trùng có đủ để kết luận nguyên nhân làm MC thay đổi không?"**
   - Chưa đủ. Khi lọc, ta cũng thay đổi tập câu hỏi. Một cách kiểm tra bổ sung là giữ nguyên các đáp án rồi so sánh kết quả khi giữ nhãn thấp nhất hoặc cao nhất của mỗi đáp án trùng.
5. **"Trong công thức `PPI++`, hai đại lượng $\hat{\theta}_{\text{người}}(n)$ và $\hat{\theta}_{\text{AI}}(n)$ có bị lệch phân phối không?"**
   - Hai điểm này được tính trên cùng các câu trả lời đã chọn. Điểm AI trên toàn bộ dữ liệu là một đại lượng khác trong công thức.
