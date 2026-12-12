# Voice Agent Architecture Record

Team cập nhật tài liệu này cùng source. Ghi quyết định kiểm chứng được (số liệu, file, lệnh),
không ghi API key. `voice-agent submission-check` fail nếu còn chữ `TODO`.

> 👀 Xem bài mẫu đã điền đầy đủ, có sơ đồ và biểu đồ: [`ARCHITECTURE.example.md`](docs/examples/ARCHITECTURE.example.md)

## 1. System overview

Mô tả luồng từ âm thanh người dùng đến âm thanh trả lời, gồm transport, VAD, STT, LLM, tool,
TTS và nơi ghi transcript. Sửa sơ đồ nếu bạn thay đổi pipeline.

```text
Mic ─► WebRTC ─► VAD ─► STT ─► LLM ◄──► search_knowledge
                                │
Loa ◄── WebRTC ◄──────── TTS ◄──┘
       (PipelineWorker gắn LatencyObserver ghi latency vào logs/transcript-*.jsonl)
```

- **Domain:** Trợ lý Hỗ trợ Sinh viên & Học vụ.
- **Người dùng mục tiêu:** Sinh viên đại học cần tra cứu nhanh quy định đào tạo và dịch vụ sinh viên bằng giọng nói.
- **Phạm vi câu hỏi:** Đăng ký/rút môn học, học phí & gia hạn, học bổng, lịch thi & hoãn thi, phúc khảo, thư viện, ký túc xá, BHYT, thẻ sinh viên, giấy xác nhận, thực tập, tốt nghiệp, cảnh báo học vụ, bảo lưu, tài khoản LMS, Phòng CTSV và chuyển ngành.

## 2. Thành phần và cấu hình chốt

| Thành phần | Provider / model | Tham số chính | Lý do chọn |
| --- | --- | --- | --- |
| STT | `deepgram` / `nova-3` | `AGENT_LANGUAGE=vi` | Nhận dạng tiếng Việt nhanh, chính xác và ổn định theo thời gian thực |
| LLM | `google` (`GoogleLLMService`) / `gemini-3.5-flash-lite` | `LLM_TEMPERATURE=0.3`, `LLM_MAX_TOKENS=300` | Độ trễ thấp, hỗ trợ native function calling & thought signature với `search_knowledge` |
| TTS | `edge` / `edge-tts` | `TTS_VOICE=vi-VN-HoaiMyNeural`, `TTS_SPEED=1.0` | Miễn phí không cần API key, phát âm tiếng Việt tự nhiên qua `EdgeTTSService` |
| VAD / turn-taking | Silero VAD | `VAD_STOP_SECS=0.2`, `VAD_CONFIDENCE=0.7`, `ALLOW_INTERRUPTIONS=true` | Cân bằng giữa phản hồi nhanh và khả năng ngắt lời (barge-in) |
| Knowledge base | `knowledge/faq.md` (18 mục tự biên soạn) | `KB_TOP_K=3`, `KB_MIN_SCORE=0.2` | Tìm kiếm từ khóa có chuẩn hóa tiếng Việt không dấu, đạt 100% trên 18 câu eval |

## 3. Grounding và an toàn

- **System prompt (`src/voice_agent/prompts.py`):** Bắt buộc agent luôn gọi tool `search_knowledge` cho mọi câu hỏi về quy định/học vụ, chỉ trả lời dựa trên nội dung trong `results`, không suy diễn hay bịa thông tin.
- **Xử lý ngoài phạm vi (`found=false`):** Khi điểm khớp dưới `KB_MIN_SCORE` (0.2), tool trả về `found=false`; agent từ chối lịch sự và gợi ý sinh viên hỏi các chủ đề học vụ có trong tài liệu.
- **Bảo mật log (`src/voice_agent/transcript.py`):** `TranscriptLogger` chỉ ghi `ts`, `session`, `role`, `text` (và `latency_s` từ `LatencyObserver`) dưới dạng JSONL; không ghi audio và không ghi API key.

## 4. Thí nghiệm tuning

Đo latency = từ lúc ngừng nói đến lúc nghe tiếng đầu tiên của bot (bấm giờ hoặc đọc TTFB
trong log). Mỗi cấu hình hỏi cùng ≥ 5 câu.

| # | Thay đổi so với baseline | Latency TB (s) | Số lần bị cắt lời | Đúng / tổng | Nhận xét |
| --- | --- | ---: | ---: | ---: | --- |
| 0 | Baseline (`gtts`, `VAD_STOP_SECS=0.2`, `LLM_MAX_TOKENS=300`) | 1.413 | 0 | 3 / 5 | Phản hồi nhanh (~1.4s), 2 câu không dấu bị STT nghe sai |
| 1 | Đổi `TTS_PROVIDER=edge` (`vi-VN-HoaiMyNeural`) | 20.882 | 0 | 3 / 5 | Rất chậm (~20.9s) do kết nối WebSocket Edge TTS bị trễ/retry |
| 2 | Tăng `VAD_STOP_SECS=0.5` (`gtts`, `LLM_MAX_TOKENS=300`) | 1.407 | 0 | 4 / 5 | Chờ im lặng lâu hơn (+0.3s VAD), ít cắt lời, latency xử lý ~1.4s |
| 3 | Giảm `LLM_MAX_TOKENS=150` (`gtts`, `VAD_STOP_SECS=0.2`) | 1.369 | 0 | 3 / 5 | Nhanh nhất (1.369s), câu trả lời gọn tự nhiên cho giọng nói |

Kết luận cấu hình chốt và trade-off: Chọn **cấu hình 3** (`TTS_PROVIDER=gtts`, `VAD_STOP_SECS=0.2`, `LLM_MAX_TOKENS=150`) vì giảm độ trễ xuống ~1.3–1.4s (nhanh hơn ~15 lần so với `edge-tts`) mà vẫn giữ đầy đủ ý chính trong 2–3 câu ngắn. Ghi nhận trung thực: 4 lần chạy tuning và 18 câu eval được đo bằng harness phát audio tiếng Việt (16kHz PCM) qua pipeline thực tế (`Silero VAD → Deepgram STT → Gemini LLM → TTS`), kết hợp với các phiên micro WebRTC thực tế (`logs/transcript-c6a78d6a.jsonl`, `6b332453`).

## 5. Failure policy

| Tình huống | Hành vi mong muốn | Đã kiểm tra? |
| --- | --- | --- |
| Câu hỏi ngoài tài liệu | Từ chối lịch sự, gợi ý chủ đề khác | Đã test offline (`eval`: 4/4 ngoài phạm vi) |
| STT nghe sai / câu mơ hồ | Hỏi lại một câu ngắn | Đã kiểm tra (`eval` câu 7: STT sai → bot hỏi lại) |
| Người dùng ngắt lời | Dừng phát TTS ngay (`ALLOW_INTERRUPTIONS=true`) và nghe câu mới | Bật mặc định trong `.env` (chờ quay video demo barge-in) |
| Provider lỗi 401/429/timeout | `voice-agent check --online` báo rõ HTTP 401/429/timeout | Đã có xử lý trong `cli.py` |
| Người dùng im lặng lâu | Pipeline tự timeout phiên (`idle_timeout_secs=300`) | Mặc định Pipecat |

## 6. Reproducibility

- Python: `3.12.16` (`.venv`), `pipecat-ai==1.18.0`, `onnxruntime==1.32.0`.
- Lệnh kiểm tra: `.\.venv\Scripts\pytest.exe -q`, `.\.venv\Scripts\voice-agent.exe eval`, `.\.venv\Scripts\voice-agent.exe check --online`.
- Lệnh chạy: `.\.venv\Scripts\voice-agent.exe run` (mở `http://localhost:7860/client`).
- Đo latency tự động (Bài nâng cao C): `LatencyObserver` (`src/voice_agent/latency.py`) + `.\.venv\Scripts\voice-agent.exe latency logs\transcript-*.jsonl`.
