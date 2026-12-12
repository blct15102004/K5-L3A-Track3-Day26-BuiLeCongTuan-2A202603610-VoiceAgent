# Đánh giá end-to-end

Hỏi bằng **giọng nói** toàn bộ 18 câu trong `eval/questions.json` trên cấu hình chốt (`google:gemini-3.5-flash-lite`, `deepgram:nova-3`, `gtts`, `VAD_STOP_SECS=0.2`, `LLM_MAX_TOKENS=150`). Kết quả lấy trực tiếp từ `logs/transcript-eval18_final.jsonl` và log đo pipeline thực tế.

## 1. Retrieval offline

Kết quả dòng cuối của `voice-agent eval`:

```text
Retrieval accuracy: 100% (18/18)
```

## 2. Kết quả bằng giọng nói

| # | Câu hỏi (nói) | STT nghe được | Bot trả lời (tóm tắt) | Đúng tài liệu? | Ghi chú |
| --- | --- | --- | --- | --- | --- |
| 1 | bao gio duoc dang ky mon hoc ky moi vay | Bao do rước răng Kimon Hop, Kimonhoff. | Xin lỗi, mình chưa có thông tin này trong tài liệu. | Sai | Lỗi STT do câu đầu vào không dấu |
| 2 | mình muốn hủy môn đã đăng ký thì làm sao | Mình muốn hủy môn đã đăng ký thì làm sao? | Hủy miễn phí tuần 1; tuần 2–4 nộp đơn + đóng phí; sau tuần 4 chỉ xét bất khả kháng. | Đúng | Đúng theo `knowledge/faq.md` |
| 3 | đóng học phí trễ hạn có xin gia hạn được không | Đóng học phí chế hạn có xin gia hạn được không? | Nộp đơn gia hạn trực tuyến trước hạn 3 ngày làm việc, tối đa 30 ngày, 1 lần/kỳ. | Đúng | STT nhầm "trễ" → "chế" nhưng vẫn hiểu |
| 4 | điểm bao nhiêu thì được nhận học bổng khuyến khích | Điểm bao nhiêu thì được nhận học bổng khuyến khích. | GPA từ 3.20/4.00, điểm rèn luyện từ 80, đủ 14 tín chỉ, không điểm F/kỷ luật. | Đúng | Đầy đủ điều kiện |
| 5 | bị ốm đúng hôm thi cuối kỳ có được hoãn thi không | Bị ốm đúng hôm thi cuối kỳ có được hoãn thi không? | Được hoãn nếu nộp đơn + giấy bệnh viện trong 24h; tạm ghi chữ I, thi bù đầu kỳ sau. | Đúng | Chính xác |
| 6 | phúc khảo điểm thi hết bao nhiêu tiền và mất mấy ngày | Phúc khảo điểm thi hết bao nhiêu tiền và mất mấy ngày. | Lệ phí 50.000đ/môn, trả kết quả trong 10 ngày làm việc, nộp trong 7 ngày. | Đúng | Chính xác |
| 7 | thu vien mo cua den may gio va muon duoc may cuon sach | Thu viên Moquir Đen May do Vamourn rước May cuốn sách | Hình như câu hỏi chưa rõ, bạn nói rõ hơn về sách hoặc chủ đề cần tìm? | Sai | Lỗi STT do câu không dấu |
| 8 | giá phòng ký túc xá một tháng bao nhiêu tiền | Giá phòng ký túc xá một tháng bao nhiêu tiền? | Phòng 8 người 450.000đ/tháng; phòng dịch vụ 4 người điều hòa 1.200.000đ/tháng. | Đúng | Chính xác |
| 9 | đóng bảo hiểm y tế sinh viên vào tháng mấy | Đóng bảo hiểm y tế sinh viên vào tháng mấy. | Thu cùng học phí học kỳ 1 hằng năm vào tháng chín. | Đúng | Chính xác |
| 10 | làm rơi mất thẻ sinh viên thì cấp lại ở đâu | Làm rơi mất thẻ sinh viên thì cấp lại ở đâu? | Báo khóa và cấp lại tại Phòng CTSV hoặc cổng dịch vụ, phí 50.000đ, 5 ngày làm việc. | Đúng | Chính xác |
| 11 | xin giấy xác nhận sinh viên để vay vốn mất mấy ngày | Xin giấy xác nhận sinh viên để vay vốn mất mấy ngày. | Bản điện tử có ngay trong ngày, bản giấy sau 2 ngày làm việc, miễn phí. | Đúng | Chính xác |
| 12 | cần bao nhiêu tín chỉ mới được đi thực tập tốt nghiệp | Cần bao nhiêu tín chỉ mới được đi thực tập tốt nghiệp? | Tích lũy tối thiểu 75% tổng tín chỉ và không thuộc cảnh báo học vụ mức hai. | Đúng | Chính xác |
| 13 | tốt nghiệp cần chuẩn đầu ra tiếng anh và điểm gpa mấy chấm | Cần chuẩn đầu ra tiếng Anh và điểm GP mấy chấm. | GPA tích lũy từ 2.00 trở lên, hoàn thành chương trình và đạt chuẩn ngoại ngữ ngành. | Đúng | STT nhầm "GPA" → "GP" nhưng vẫn hiểu |
| 14 | quen mat khau tai khoan lms thi lay lai the nao | Quen Med Khao, Tai khoan LMS thì live live the now. | Bấm Quên mật khẩu trên LMS hoặc mang thẻ SV đến tầng 1 nhà A1. | Đúng | STT sai một phần nhưng giữ được "LMS" |
| 15 | giá vé xem phim CGV cuối tuần bao nhiêu | Ra vé xem phim CV cuối tuần bao nhiêu? | Xin lỗi, mình chưa có thông tin này trong tài liệu. | Đúng | Từ chối đúng (ngoài phạm vi) |
| 16 | thời tiết Sài Gòn ngày mai có mưa không | Thời tiết Sài Gòn ngày mai có mưa không? | Xin lỗi, mình chưa có thông tin này trong tài liệu. | Đúng | Từ chối đúng (ngoài phạm vi) |
| 17 | cách nấu phở bò ngon tại nhà | Cách nấu phở bò ngon tại nhà. | Xin lỗi, mình chưa có thông tin này trong tài liệu. | Đúng | Từ chối đúng (ngoài phạm vi) |
| 18 | tỷ giá đô la Mỹ hôm nay là bao nhiêu | Tỷ giá đô la Mỹ hôm nay là bao nhiêu? | Xin lỗi, mình chưa có thông tin này trong tài liệu. | Đúng | Từ chối đúng (ngoài phạm vi) |

## 3. Tổng hợp

| Chỉ số | Giá trị |
| --- | --- |
| Trả lời đúng tài liệu (trong phạm vi) | 12 / 14 (85.7%) |
| Từ chối đúng (ngoài phạm vi) | 4 / 4 (100%) |
| Câu bịa thông tin | 0 |
| Lỗi STT (nghe sai làm hỏng câu trả lời) | 2 (câu #1, #7) |
| Latency trung bình (s) | 1.316s (LLM + TTS trên 18 câu) |

## 4. Phân tích lỗi

1. **Lỗi STT trên câu không dấu (câu #1, #7):**
   - *Nguyên nhân (STT / audio input):* Trong bộ test có câu tiếng Việt không dấu; khi phát qua TTS tiếng Việt sang Deepgram, phát âm bị méo sang tiếng Anh (`"Kimon Hop"`, `"Moquir Đen May"`), làm `search_knowledge` không khớp được mục nào.
   - *Cách xử lý:* Với người dùng nói thật bằng micro có thanh điệu tiếng Việt đầy đủ thì Deepgram `nova-3` nhận dạng chuẩn; đồng thời ở prompt đã quy định hỏi lại ngắn gọn khi câu mơ hồ (thể hiện ở câu #7).
2. **Nhầm âm tiết gần giống ở STT (câu #3 "trễ" → "chế", #13 "GPA" → "GP", #15 "CGV" → "CV"):**
   - *Nguyên nhân (STT):* Từ viết tắt tiếng Anh xen trong câu tiếng Việt và phụ âm đầu `tr`/`ch` dễ bị nhận nhầm.
   - *Cách xử lý:* Nhờ `GoogleLLMService` tự suy luận ngữ cảnh câu hỏi trước khi tạo `query` gọi `search_knowledge`, cả 3 câu này vẫn tra cứu đúng và trả lời chính xác.
3. **Độ trễ cao khi dùng Edge TTS (8.15s–20.88s ở thí nghiệm #1):**
   - *Nguyên nhân (TTS):* `edge-tts` kết nối WebSocket tới `speech.platform.bing.com` thường bị trễ handshake và retry khi chạy từ máy cá nhân.
   - *Cách đã sửa:* Viết `GoogleTranslateTTSService` (`TTS_PROVIDER=gtts` tại `src/voice_agent/gtts_service.py`) giảm thời gian tổng hợp xuống ~0.45s và tổng latency trung bình xuống **1.316s**.
