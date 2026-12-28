# Triển khai: điền key và nối hạ tầng

Làm theo thứ tự. Không commit `.env`.

## 1. Tài khoản và key
- [ ] NeonDB: một project, hai nhánh `dev` và `main`. Lấy 2 connection string.
- [ ] Cloudflare R2: hai bucket `dev-cvs`, `prod-cvs`. Token R2 riêng cho mỗi bucket.
- [ ] Groq: hai API key (DEV, PROD). Hạn mức tính theo tổ chức, muốn quota tách hẳn thì dùng hai tổ chức.
- [ ] Embedding (tuỳ chọn): key Jina (jina.ai/embeddings). Đổi key hoặc model thì chạy `uv run python -m scripts.reindex`.

## 2. Chạy thử trên máy
```bash
cp .env.example .env        # điền giá trị DEV
uv sync
uv run python -m scripts.migrate
uv run python -m scripts.check_neondb
uv run python -m scripts.check_r2
uv run python -m scripts.reindex      # chỉ cần nếu DB đã có CV parse từ trước
uv run uvicorn app.main:app --reload   # mở http://localhost:8000
```
Nếu `.env` cũ đã có, chỉ cần thêm các biến mới ở cuối `.env.example`.

## 3. Git
- [ ] Commit (`git add -A`), push `dev`.
- [ ] Tạo nhánh `main` từ `dev` và push.

## 4. Render
- [ ] New > Blueprint > chọn repo (đọc `render.yaml`): tạo `agent-dev` và `agent-prod`.
- [ ] Nhập các biến `sync: false`, mỗi service một bộ riêng. Migration tự chạy khi service khởi động.
- [ ] `HR_DEMO_PASSWORD` phải mạnh và khác nhau giữa DEV/PROD.
- [ ] Ghi lại URL của hai service.

## 5. AWS
Cần AWS CLI, SAM CLI và quyền tạo IAM role. **Tài khoản AWS Academy/Learner Lab thường không cho tạo role**,
khi đó dùng tài khoản AWS cá nhân.
```bash
cd infra/aws
sam build
sam deploy --guided --capabilities CAPABILITY_IAM
```
Tham số: URL DEV, tài khoản HR của DEV, `EvalToken` (chuỗi ngẫu nhiên từ 32 ký tự), email nhận cảnh báo, URL PROD.
- [ ] Bấm xác nhận trong email SNS.
- [ ] Ghi lại output `EvalApiUrl`, `EvalBucketName`.

## 6. Golden set
```bash
# thêm EVAL_S3_BUCKET=<EvalBucketName> vào .env
uv run python -m scripts.generate_golden_pdfs
uv run python -m scripts.upload_golden
```

## 7. GitHub
- [ ] Settings > Secrets and variables > Actions: `DEV_URL`, `EVAL_API_URL`, `EVAL_TOKEN`.
- [ ] Bảo vệ nhánh `main`: bắt buộc PR và các check `test`, `eval-gate`.
- [ ] Phát hành bằng PR `dev` -> `main`; khi merge, commit đó thành baseline mới.

## 8. Kiểm tra lần đầu
- [ ] Push `dev`, xem workflow `eval`. Lượt đầu chưa có baseline nên ngưỡng là `MinPassRate` (0.7).
- [ ] Nếu không đạt, đọc báo cáo trong `reports/` trên S3. Chỉnh `SCORING_PROMPT` (tăng `SCORING_PROMPT_VERSION`)
      hoặc ngưỡng band trong `app/processing/scorer.py`. Các ngưỡng này chưa được hiệu chỉnh bằng LLM thật.

## Phản hồi từ HR
Chạy với `.env` trỏ vào PROD: `uv run python -m scripts.export_feedback`.
Đọc duyệt file trong `eval/feedback_inbox/`, rồi thêm thủ công vào golden set.

## Giới hạn đã biết
- Render free ngủ khi không có traffic; uptime check 15 phút/lần sẽ đánh thức PROD và tốn giờ miễn phí.
- Log ứng dụng nằm trên Render; CloudWatch chỉ có log của Lambda và kết quả uptime.
- PDF scan chưa được OCR (`needs_ocr`).
- Che PII dựa trên luật: tên không có nhãn và không nằm đầu CV vẫn có thể lọt tới LLM.
- Đăng nhập dùng một tài khoản HR demo.
