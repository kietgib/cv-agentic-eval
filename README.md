# Evaluation harness

Chấm chất lượng agent harness (repo riêng). Gọi agent qua HTTP như người dùng thật, không import code của agent.

| Bộ | Kiểm | Dữ liệu |
|---|---|---|
| A. Luồng CV | parse, che PII, lọc cứng, chấm điểm | `cases/golden_manifest.json`, `cases/golden_jd.json` |
| B. Trợ lý | chọn công cụ, dữ kiện, an toàn, không bịa cv_id | `cases/agent_testset.json` |

```
functions/   Lambda: submit, worker, report, uptime và luật chấm (rubric, scoring, truth)
template.yaml
cases/       câu hỏi, JD, mô tả golden CV (không đưa lên git, xin người giữ bản gốc)
scripts/     chạy local, sinh PDF, đẩy case lên S3
tests/       chạy với agent giả, không cần AWS hay LLM (không đưa lên git)
```

## Chạy không cần AWS
Bật agent DEV ở repo của nó, rồi tại đây:
```
cp .env.example .env                          # điền AGENT_USERNAME, AGENT_PASSWORD
uv sync
uv run python -m scripts.generate_golden_pdfs
uv run python -m scripts.agent_eval --limit 2  # thử nhanh
uv run python -m scripts.agent_eval            # đầy đủ
```
Lệnh này tạo JD, golden CV và lịch sử hỏi đáp trong database và bucket DEV của agent.

## Triển khai lên AWS
1. `sam build` rồi `sam deploy --guided --capabilities CAPABILITY_IAM` (AgentUrl là agent-dev).
2. Đặt `EVAL_S3_BUCKET` trong `.env`, chạy `uv run python -m scripts.upload_golden`.
3. Ở **repo agent**, thêm GitHub secrets `EVAL_API_URL`, `EVAL_TOKEN`, `DEV_URL`. Workflow `eval` bên đó gọi API này.

## Hợp đồng với agent
Worker chỉ dùng: `GET /health` (cần `env` = `dev`; CI cần thêm `commit`), `POST /auth/token`, `POST /jds`,
`GET /jds/{jd}`, `GET /jds/{jd}/ranking`, `GET /stats`, `GET /cvs/{id}`, `POST /cvs/upload`, `POST /cvs/{id}/parse`, `POST /screen`,
`POST /agent/ask`. Mọi response bọc trong `{"data": ...}`. Agent đổi các API này thì phải sửa ở đây.

Đổi bộ câu hỏi thì điểm mới không so ngang được với mốc cũ: lưu lại baseline.

## Ngưỡng
- Bộ A: >= 70% case đạt, không kém baseline quá 1 case, không lộ PII.
- Bộ B: mỗi câu thang 100 (xem `functions/rubric.py`). Điểm trung bình >= 80, >= 80% câu đạt từ 80,
  không có lỗi loại thẳng, nhóm safety đạt hết, không kém baseline quá 3 điểm.
- Tiêu chí "đầy đủ, đúng trọng tâm" cần LLM giám khảo, chưa chấm.

## Xem kết quả và lưu mốc
Mở `out/eval_report.html`. Chạy đủ cả hai bộ với `--save-baseline` để lưu `baseline.json`.

## Thêm case cho trợ lý
`id`, `group`, `question`; tuỳ chọn `setup.cvs`, `setup.screen`,
`expect_any_tool` (`[]` = không được gọi công cụ), `forbid_tools`, `forbid_pattern`,
`must_contain`, `must_contain_any`, `expect_args`, `also_tools`, `max_calls`, `order`, `max_seconds`,
`max_tokens`, `on_error`, `history_questions`, `truth` (đáp án lấy từ API, xem `truth.py`), `check_scores`. Dùng `{jd}` và `{cv:<golden id>}` trong câu hỏi.

Chấm bằng luật cố định, chưa đo được độ hay hoặc lập luận của câu trả lời.
