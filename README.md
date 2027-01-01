# CV Screening Harness

## Chạy thử trên máy
```bash
uv sync
uv run python -m scripts.migrate        # tạo/cập nhật bảng trên DATABASE_URL trong .env
uv run uvicorn app.main:app --reload    # mở http://127.0.0.1:8000
```
1. Đăng nhập ở `/hr/login` bằng `HR_DEMO_USERNAME` / `HR_DEMO_PASSWORD` trong `.env` (tài khoản quản trị).
2. `/hr/jobs`: tạo vị trí (hoặc mở vị trí cũ), đặt trạng thái **Đang mở** rồi lưu. Vị trí nháp không hiện ra ngoài.
3. `/jobs`: nộp thử một CV PDF như ứng viên, sau đó quay lại cổng HR để chấm.
4. `/hr/team`: tạo mã mời cho HR khác đăng ký ở `/hr/register`.

Sửa giao diện (cần Node 22): `cd frontend && npm ci && npm run build`, hoặc `npm run dev` khi uvicorn đang chạy.
Thư mục build `app/web/dist/` không đưa lên git; Docker tự build. Vừa clone về mà chưa build thì trang web báo 503.
Đổi tên và giới thiệu công ty ở `frontend/src/company.js`.

## Lệnh khác
```bash
uv run pytest                                   # đặt TEST_DATABASE_URL để chạy cả test tích hợp
uv run python -m scripts.migrate
uv run python -m scripts.reindex
uv run ruff check .
uv run python -m scripts.run_ingestion_local <thư mục PDF>   # gọi LLM thật
uv run python -m scripts.check_neondb
uv run python -m scripts.check_r2
uv run python -m app.mcp_server                 # MCP server (stdio)
```

## Cấu trúc
| Thư mục / file | Nhiệm vụ |
|---|---|
| `app/main.py` | Tạo FastAPI app, gắn router |
| `app/api/` | Tầng HTTP: router (`routes/`), dependency xác thực |
| `app/services/` | Luồng nghiệp vụ: `upload`, `ingestion`, `search`, `download` |
| `app/agent/` | Trợ lý: vòng lặp gọi công cụ, công cụ, bộ nhớ hội thoại |
| `app/processing/` | Xử lý nội dung CV: trích PDF, che PII, địa điểm, prompt, parse, phân tích |
| `app/repositories/` | Toàn bộ SQL |
| `app/infrastructure/` | Kết nối NeonDB, R2, LLM API |
| `app/schemas/` | Mô hình Pydantic |
| `frontend/` | Giao diện React + Vite (ứng viên và HR) |
| `app/web/dist/` | Bản build của giao diện, do FastAPI phục vụ |
| `.github/workflows/` | CI và quality gate (gọi API của Evaluation Harness) |
| `app/core/` | Cấu hình, JWT |
| `contracts/` | Schema JD, CV và kết quả chấm |
| `db/` | `schema.sql` và `migrations/` |
| `scripts/` | Công cụ chạy tay |
| `tests/` | Unit test, không gọi dịch vụ thật |

## Đánh giá chất lượng
Evaluation Harness nằm ở repo riêng. Nó chỉ gọi agent DEV qua HTTP; `tests/test_eval_contract.py` giữ các API đó không đổi ngoài ý muốn.

## Khuôn response của API
```json
{"success": true, "code": "OK", "message": "Thành công", "data": {}, "request_id": "a1b2c3d4e5f6"}
{"success": false, "code": "INTERNAL_ERROR", "message": "Đã có lỗi xảy ra, vui lòng thử lại sau", "data": null, "request_id": "a1b2c3d4e5f6"}
```
- Router chỉ trả dữ liệu; `app/api/responses.py` gói lại, `app/api/error_handlers.py` đổi lỗi thành response.
- Lỗi 5xx không lộ chi tiết. Tìm `request_id` trong log server để xem traceback (mức log: `LOG_LEVEL`).
- Lỗi dữ liệu gửi lên (422) kèm `errors: [{field, message}]`; request có trường lạ bị từ chối.
- `APP_ENV=prod` tắt `/docs` và `/openapi.json`.

## Trợ lý (agent)
`POST /agent/ask` `{"question": "...", "history": []}`; xem vết chạy ở `GET /agent/runs`.

- Công cụ: `list_jds`, `get_jd`, `search_cvs`, `filter_cvs`, `get_candidate`, `screen_candidates`, `get_ranking`, `list_applicants`, `get_stats`, `list_cvs`, `get_score_detail`, `compare_candidates`, `get_candidate_applications`, `search_cv_evidence`. Không có công cụ sửa/xoá.
- Chốt chặn: `AGENT_MAX_STEPS`, `AGENT_TIMEOUT_SECONDS`, chặn lặp lời gọi, lỗi công cụ trả về cho LLM, cảnh báo khi câu trả lời nêu `cv_id` không có trong dữ liệu. Nội dung câu trả lời và con số không được kiểm chứng tự động.
- MCP (Claude Desktop, IDE): `uv run --directory <thư mục dự án> python -m app.mcp_server`.

## Quy tắc phụ thuộc
`api → services → (agent, processing, repositories, infrastructure) → core`

`agent` chỉ làm việc qua công cụ, công cụ gọi lại `services`/`repositories`.

- Router không viết SQL, không gọi R2/LLM trực tiếp. Ngoại lệ: truy vấn đọc đơn giản được gọi thẳng repository.
- `processing` không đụng DB hay R2.
- Chỉ `repositories` chứa SQL; chỉ `infrastructure` tạo client bên ngoài.

Các bước triển khai: xem [DEPLOY.md](DEPLOY.md).
