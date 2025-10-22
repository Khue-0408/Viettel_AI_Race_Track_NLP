Bài có 2 trụ chính:

Trích xuất PDF kỹ thuật thành Markdown chuẩn hóa.

Trả lời MCQ nhiều đáp án đúng từ dữ liệu đã trích xuất.
Điểm cuối cùng = 0.5 Score_extraction + 0.5 Score_QA. QA chấm theo Halves Method: mỗi câu N=4 lựa chọn, nếu e=0 ăn trọn điểm, e=1 ăn nửa, e≥2 ăn 0; với e = (k − c) + w, k là số đáp án đúng, c số bạn chọn đúng, w số bạn chọn sai.

Dưới đây là bản giải thích cụ thể, baseline ngắn gọn mà mạnh, và lộ trình nâng cấp để “ăn điểm”.

1) Giải thích chi tiết nhiệm vụ
Nhiệm vụ 1. Trích xuất dữ liệu

Đầu vào: nhiều PDF dạng kỹ thuật, có watermark, bảng dài nhiều trang, ô gộp ngang dọc, đa ngôn ngữ, có công thức toán, hình vẽ.
Đầu ra: mỗi PDF thành một thư mục con gồm

main.md: nội dung Markdown giữ nguyên heading, bullet, code block.

Bảng ở dạng HTML table trong Markdown, bảo toàn rowspan, colspan.

Công thức chuyển sang LaTeX.

Ảnh thay bằng placeholder |<image_n>| và lưu ảnh trong thư mục images.

Yêu cầu chạy được theo pipeline thống nhất khi gọi run_extract.sh, xử lý và lập chỉ mục toàn bộ ở local.

Nhiệm vụ 2. Truy vấn dữ liệu (QA)

Đầu vào: question.csv gồm cột 1 là câu hỏi, 4 cột tiếp theo là A, B, C, D.
Đầu ra: số lượng đáp án đúng dự đoán và danh sách lựa chọn đúng cho từng câu.
Chấm theo Halves Method, sau khi chuẩn hóa về thang 100.
Yêu cầu run_choose_answer.sh đọc dữ liệu đã trích xuất ở bước 1, trả lời và xuất answer.md.