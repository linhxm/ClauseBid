# BidProof

*Trợ lý AI giúp doanh nghiệp tìm đúng gói thầu và không bị loại vì sai sót hồ sơ*

| Thông tin | Nội dung |
| --- | --- |
| Cuộc thi | VNPT AI Hackathon, Track 1, đề 06 |
| Tác giả | Nguyễn Văn Linh |
| Ngày | 24/12/2026 |
| Liên hệ | nguyenvanlinh1710.it@gmail.com |

## 1. Tổng quan

Doanh nghiệp nhỏ thường chỉ có một hai người làm hồ sơ thầu. Họ không có thời gian xem hết các gói mới, mỗi gói lại kèm bộ hồ sơ mời thầu hàng trăm trang, và chỉ một lỗi giấy tờ cũng có thể khiến họ bị loại [2].

BidProof giúp họ dự được nhiều gói hơn với số người hiện có: tìm gói hợp với công ty, đọc phần quan trọng của hồ sơ mời thầu, rồi kiểm hồ sơ trước khi nộp. Mỗi cảnh báo đều chỉ đúng dòng trong tài liệu gốc để người dùng tự kiểm lại.

![Sáu tính năng chính](figures/highlights.svg)

*Hình 1. Sáu tính năng chính. Thanh ở ô đầu chỉ minh họa thứ tự xếp hạng; các số khác lấy từ sản phẩm*

Kết quả đo ngày 24/12/2026, chưa nối dịch vụ của VNPT (cách đo ở mục 6):

<!-- kpi -->
| Số | Ý nghĩa | Số | Ý nghĩa |
| --- | --- | --- | --- |
| 66/100 | lần thử, gói nhà thầu thật sự dự nằm trong 10 gói đầu của 60 gói; chọn ngẫu nhiên là 17 | 70/71 | yêu cầu được đọc đúng trong 7 bộ hồ sơ mời thầu thật, 845 trang |
| 64/74 | lỗi thật được phát hiện, lấy từ các vụ việc Báo Đấu thầu đã nêu | 0 | cảnh báo nhầm khi soát điều khoản của 845 trang đó |

## 2. Vấn đề và bối cảnh

*Ai gặp vấn đề.* Doanh nghiệp nhỏ và vừa dự thầu xây lắp, hàng hóa và dịch vụ, nơi người làm hồ sơ thường kiêm nhiều việc. Đề 06 hỏi cách giúp họ tiếp cận nhiều cơ hội hơn mà không phải tăng tương ứng nguồn lực. Tác giả thấy ba điểm nghẽn, mỗi điểm có dữ liệu đi kèm.

*Bảng 1. Ba điểm nghẽn và bằng chứng*

| Điểm nghẽn | Bằng chứng |
| --- | --- |
| Bỏ lỡ gói phù hợp | Năm 2025 có 548.789 gói được đăng tải; 51,56% số gói chỉ có một nhà thầu tham dự [9]. Trong dữ liệu tác giả thu thập, 227 trên 283 gói biết số nhà thầu cũng chỉ có một |
| Hồ sơ mời thầu dài và có lỗi | Một bộ hồ sơ thật dài 171 trang, chỉ 34 trang là phần riêng của gói [5]. Từ 26 bài Báo Đấu thầu, tác giả ghi lại 165 lỗi trong hồ sơ mời thầu, ví dụ đòi giấy phép bán hàng cho hàng hóa thông dụng |
| Bị loại vì giấy tờ | Thư bảo lãnh dự thầu sai thì không được bổ sung sau khi đóng thầu; Báo Đấu thầu xem đây là nhóm lỗi phổ biến nhất [2] |

*Bảng 2. Ba trường hợp thực tế*

| Gói thầu | Sai sót | Hậu quả |
| --- | --- | --- |
| 115 tỷ đồng, xã Diên Sanh, Quảng Trị [1] | Số tiền bảo lãnh bằng số và bằng chữ lệch nhau | Bị loại dù chào thấp hơn giá trúng 11,8 tỷ đồng |
| 10,3 tỷ đồng, phường Bình Thạnh, TP.HCM [3] | Bảo lãnh có hiệu lực 120 ngày, yêu cầu là 150 ngày | Bị loại |
| Hai gói phát hành ngày 09 và 10/09/2026 [4] | Hồ sơ mời thầu dùng mẫu bảo lãnh đã bị sửa đổi | Phải làm rõ để đổi mẫu |

*Vì sao là lúc này.* Luật Đấu thầu mới có hiệu lực từ 01/03/2027. Cùng một điều khoản có thể đúng với gói này mà sai với gói phát hành sau đó.

*Phần chưa xác thực.* Các bằng chứng trên lấy từ tài liệu công khai. Phỏng vấn trực tiếp 3 đến 5 nhà thầu là việc đầu tiên trong kế hoạch ở mục 7.

## 3. Hiện trạng và khoảng trống

*Bảng 3. So với các cách làm hiện có, theo thông tin công khai đọc đến ngày 24/12/2026*

| Tính năng | Tự làm | Chatbot chung | ThauSo [6] | BidProof |
| --- | --- | --- | --- | --- |
| Tìm gói đang mời thầu | Lọc trên Hệ thống | Không | Lọc theo lĩnh vực, địa bàn, giá; báo qua email | Xếp hạng theo hợp đồng đã làm, nêu lý do từng gói |
| Tóm tắt, hỏi đáp hồ sơ | Tự đọc | Có, có thể trích sai | Có | Có, trích dẫn được đối chiếu với trang gốc |
| Phân tích đối thủ | Tự tra | Không | Có | Có, ở mức tra cứu |
| Kiểm chi tiết thư bảo lãnh | Bằng mắt | Không ổn định | Có rà soát hồ sơ, không thấy nêu riêng thư bảo lãnh | Có |
| Chọn luật theo ngày phát hành | Tùy kinh nghiệm | Không | Không thấy nêu | Có |
| Tách phần riêng khỏi mẫu | Không | Không | Không thấy nêu | Có, so với 38 mẫu |
| Chọn nhóm gói theo nhân sự, thiết bị | Ước lượng | Không | Không thấy nêu | Có |
| Công khai độ chính xác | Không | Không | Không thấy nêu | Có, kèm chương trình đo |

Năm trên tám tính năng chưa thấy ThauSo giới thiệu trên trang chủ. DauThau.info mạnh về dữ liệu gói thầu và hỏi đáp pháp luật [7]; Trí Nghĩa phân tích yêu cầu và hỗ trợ viết hồ sơ [8]. Có thể các sản phẩm này có tính năng chưa công bố.

*Khoảng trống:* nhà thầu cần một công cụ nối liền từ tìm gói tới kiểm hồ sơ của chính mình, đúng luật tại ngày phát hành, và chứng minh được từng kết luận.

## 4. Mục tiêu và tiêu chí thành công

*Bảng 4. Mục tiêu cần đạt khi nộp MVP ngày 02/01/2027*

| Chỉ số | Hiện tại | Cần đạt | Cách đo |
| --- | --- | --- | --- |
| Gói đúng nằm trong 10 gói đầu | 66/100 | Từ 70/100 | Kiểm ngược theo thời gian trên kết quả thầu thật |
| Vi phạm trong hồ sơ mời thầu được phát hiện | 17/32 câu | Từ 70% | 60 điều khoản mới, so có và không có mô hình ngôn ngữ |
| Cảnh báo là đúng | 17/17 câu | Từ 85% | Cùng bộ 60 điều khoản |
| Yêu cầu được đọc đúng | 70/71, bộ đã dùng khi phát triển | Từ 90% | 3 bộ hồ sơ chưa từng dùng |
| Thời gian rà một bộ hồ sơ | Chưa đo | Giảm từ 30% | 3 đến 5 người làm thầu, có và không có BidProof |

*Tác động dự kiến.* Với bộ hồ sơ 171 trang, nếu đọc kỹ mất 2 phút một trang thì đọc 34 trang thay vì 171 trang giảm từ khoảng 5,7 giờ còn 1,1 giờ. Công ty dự 20 gói mỗi năm tiết kiệm khoảng 90 giờ đọc. Hai phút và 20 gói là giả định, sẽ thay bằng số đo thật khi dùng thử.

## 5. Giải pháp

### 5.1 Người dùng làm gì với BidProof

![Bản đồ tính năng](figures/feature-map.svg)

*Hình 2. Các tính năng theo ba bước của một gói thầu*

*Bước 1. Tìm và chọn gói.* Công ty khai năng lực một lần. BidProof xếp các gói đang mời thầu theo ba căn cứ: việc giống hợp đồng đã làm, địa phương đã làm, quy mô vừa sức. Gói vượt quá xa năng lực bị đẩy xuống, thông tin nào chưa có thì ghi là chưa rõ.

![Tìm gói](figures/screen-find.png)

*Hình 3. Hai trong 64 gói thật, xếp cho công ty mẫu ở Đắk Lắk: một gói nên xem, một gói vượt sức*

*Bước 2. Đọc và hỏi lại.* Người dùng thấy phần viết riêng của gói, từng yêu cầu đã đạt hay còn thiếu, và những điều nên hỏi chủ đầu tư trước hạn.

![Soát hồ sơ mời thầu](figures/screen-review.png)

> (1) Vấn đề tìm thấy. (2) Đoạn trích nguyên văn, kèm số trang. (3) Căn cứ còn hiệu lực vào ngày phát hành hồ sơ. (4) Câu hỏi soạn sẵn. (5) Người dùng chọn có hỏi hay không. (6) Đúng dòng đó được tô trên trang gốc.

*Hình 4. Soát điều khoản: hồ sơ dẫn mẫu bảo lãnh đã bị sửa (dữ liệu mẫu)*

![Bảng đáp ứng](figures/screen-requirements.png) ![Bản sửa đổi](figures/screen-changes.png)

*Hình 5. Trái: yêu cầu của gói so với năng lực công ty. Phải: chủ đầu tư vừa sửa những gì (dữ liệu mẫu)*

*Bước 3. Lập và nộp hồ sơ.* BidProof điền sẵn thư bảo lãnh, giấy ủy quyền theo mẫu, rồi kiểm toàn bộ hồ sơ. Lỗi được nêu kèm cách sửa, khi vẫn còn thời gian sửa.

![Kiểm hồ sơ dự thầu](figures/screen-bid-check.png)

> (1) Kết luận chung. (2) Lỗi: hai cách ghi số tiền lệch nhau. (3) Câu chữ đúng để gửi ngân hàng. (4) Chỗ có lỗi.

*Hình 6. Kiểm thư bảo lãnh, dựng lại lỗi của gói 115 tỷ đồng (dữ liệu mẫu)*

### 5.2 Vì sao cần AI

Quy tắc viết sẵn chỉ nhận ra những cách viết đã biết. Ví dụ, quy tắc nhận ra câu “có hợp đồng bị chấm dứt trước hạn thì không đạt”, nhưng bỏ sót “chỉ cần một hợp đồng bị thanh lý sớm, hồ sơ dự thầu bị loại ngay”, dù hai câu cùng nghĩa. Tác giả đã thử các phương án nhẹ hơn trên 32 câu vi phạm và 32 câu hợp lệ trước khi chọn mô hình ngôn ngữ lớn.

*Bảng 5. Các phương án soát điều khoản đã thử*

| Phương án | Kết quả | Ưu điểm | Nhược điểm |
| --- | --- | --- | --- |
| Quy tắc viết sẵn | Phát hiện 17/32, nhầm 0/32 | Nhanh, giải thích được | Bỏ sót cách viết khác |
| Embedding nhỏ (multilingual-e5-small) | Xếp đúng thứ tự 58%, đoán ngẫu nhiên là 50% | Chạy tại máy, tìm được đoạn gần nghĩa | Không phân biệt được cấm và cho phép |
| Mô hình suy diễn (mDeBERTa, 339 MB) | Phát hiện 2/32, nhầm 1/32 | Chạy tại máy | Hầu như không nhận ra vi phạm |
| Mô hình ngôn ngữ lớn của VNPT | Chưa đo, chờ khóa truy cập | Hiểu cách diễn đạt mới, nêu được lý do | Có thể bịa, nên phải qua cổng kiểm chứng |

Vì vậy BidProof dùng cả hai: quy tắc giữ phần chắc chắn, mô hình ngôn ngữ lớn đề cử phần quy tắc bỏ sót, cổng kiểm chứng loại kết luận không có bằng chứng.

### 5.3 Kiến trúc và công nghệ

![Kiến trúc](figures/architecture.svg)

*Hình 7. Bốn lớp công nghệ. Lớp viền đậm là phần kiểm chứng do BidProof tự xây dựng*

*Luồng dữ liệu.* Tệp hồ sơ được chuyển thành văn bản kèm số trang, tách thành điều khoản, so với luật còn hiệu lực vào ngày phát hành. Dữ liệu cá nhân được che trước khi gửi cho AI. Kết quả của AI quay lại lớp kiểm chứng rồi mới tới người dùng.

*Bảng 6. Kỹ thuật dùng trong từng việc*

| Việc | Kỹ thuật | Khi dịch vụ VNPT gián đoạn |
| --- | --- | --- |
| Tìm gói | VNPT Embedding so nghĩa, BM25 so từ, cộng địa phương và quy mô | multilingual-e5-small chạy tại máy (giấy phép MIT) |
| Đọc tài liệu | PyMuPDF, python-docx, openpyxl; SmartReader cho trang quét và ảnh | Ghi là chưa kiểm, người dùng chép chữ cạnh ảnh |
| Đọc nhanh | So từng cụm 6 âm tiết với 38 mẫu của Thông tư 79/2025 và 134/2026 | Không ảnh hưởng |
| Hỏi hồ sơ | RAG (tìm đoạn liên quan rồi mới trả lời): BM25 và Embedding tìm đoạn, mô hình ngôn ngữ hoặc SmartBot viết câu trả lời; SmartVoice nghe và đọc | Trích nguyên văn đoạn tìm được |
| Soát điều khoản | 8 luật kiểm viết thành quy tắc, mô hình ngôn ngữ đề cử thêm | Chỉ dùng quy tắc |
| Kiểm giấy tờ, bảng giá | Chương trình đối chiếu tiền, ngày, tỷ lệ; quy tắc sửa lỗi số học của Nghị định 214/2025 | Không ảnh hưởng |
| Kế hoạch nhiều gói | Xét mọi tổ hợp khi có tối đa 14 gói, theo nhân sự và thiết bị | Không ảnh hưởng |

![Cổng kiểm chứng](figures/gate.svg)

*Hình 8. Cổng kiểm chứng: một nghi vấn phải qua các tầng này trước khi thành cảnh báo*

Tầng 1 không dùng AI, và kết luận “Đã xác định” của quy tắc chỉ cần qua tầng này. Tầng 2 và 3 cần mô hình ngôn ngữ; tầng 3 cần đủ ba mô hình, hiện mới cấu hình hai nên chưa bật.

*Điểm mới* nằm ở cách kết hợp, không phải ở một thuật toán mới: AI đọc hiểu, chương trình đối chiếu lại bằng chứng, luật áp dụng theo ngày phát hành của từng gói. Máy chủ viết bằng Python (FastAPI), giao diện web, có tệp đóng gói Docker để đưa lên VNPT Cloud.

## 6. Bằng chứng khả thi

*Bảng 7. Kết quả ngày 24/12/2026, chưa nối dịch vụ của VNPT*

| Nội dung thử | Kết quả |
| --- | --- |
| Tìm gói, 100 lần nhà thầu quay lại dự thầu | Gói đúng nằm trong 10 gói đầu: 66 lần. Chỉ so từ: 41. Chỉ so nghĩa: 39. Ngẫu nhiên: 17 |
| 7 bộ hồ sơ mời thầu thật, 845 trang | Đọc đúng 70/71 yêu cầu, tìm ra 1 điều khoản đáng hỏi, không có cảnh báo nhầm |
| Lỗi thật do Báo Đấu thầu nêu, tập giữ riêng | Phát hiện 64/74 |
| Hỏi hồ sơ thật | Trả lời đúng 22/22; từ chối đúng 28/28 câu hồ sơ không có |
| 10 thư bảo lãnh mẫu | Phát hiện đủ 8 thư có lỗi, chuyển người xem 1 thư kèm điều kiện, không báo lỗi 1 thư đúng |
| Dự báo đối thủ, kiểm ngược 192 gói | Nhà thầu trúng nằm trong 8 tên được nêu ở 30 gói, vì phần lớn nhà thầu chưa từng có trong dữ liệu. Tính năng này chỉ dùng để tra cứu |
| Tốc độ | Đọc và soát 845 trang trong 12 giây, bộ 171 trang khoảng 2 giây, trên máy tính xách tay |

![Kết quả trước và sau](figures/results.svg)

*Hình 9. Bản đầu và bản hiện tại trên dữ liệu thật*

*Cách đo tìm gói.* Mỗi lần thử chỉ cho hệ thống biết những gói nhà thầu đã dự trước đó, rồi xếp 60 gói công bố gần thời điểm ấy. Phần kéo kết quả lên nhiều nhất là địa phương và quy mô; so nghĩa giúp gói đúng đứng cao hơn trong nhóm đầu.

*Tập giữ riêng.* Luật kiểm được viết theo 91 lỗi từ 14 bài báo. Sau đó mới đo trên 74 lỗi từ 12 bài khác, chưa xem khi viết luật; người chỉ ra lỗi là Báo Đấu thầu, không phải tác giả. Bản đầu đạt 0/74 vì lúc đó chưa có các phép kiểm này.

*Đã có:* trọn luồng từ tìm gói tới kiểm hồ sơ trên giao diện web, 317 bài kiểm thử tự động đều đạt. *Chưa có:* kết quả với dịch vụ VNPT thật (phần kết nối đã viết, mới thử với máy chủ mô phỏng), số đo trên bản quét và chữ viết tay, thử nghiệm với người làm đấu thầu.

*Giới hạn.* Bảy bộ hồ sơ thật cũng được dùng khi cải tiến bộ đọc, nên hồ sơ mới có thể cho kết quả thấp hơn. Phần soát điều khoản mới phát hiện khoảng một nửa số vi phạm trong bộ câu thử vì chỉ dùng quy tắc.

## 7. Phạm vi MVP và kế hoạch

*Một luồng chính cho vòng 2:* tìm gói hợp với công ty, đọc yêu cầu của hồ sơ mời thầu, kiểm thư bảo lãnh trước khi nộp. Luồng này đã chạy được; vòng 2 tập trung nối dịch vụ VNPT thật, đo lại và cho người làm thầu dùng thử.

*Bảng 8. Phạm vi MVP*

| Bắt buộc có | Có thì tốt | Không làm |
| --- | --- | --- |
| Tìm và xếp hạng gói; đọc yêu cầu, so năng lực; soát điều khoản có AI; kiểm thư bảo lãnh; trích dẫn mở được | Hỏi bằng giọng nói; kế hoạch nhiều gói; tra cứu đối thủ | Nộp thầu thay người dùng; kết luận chữ ký, con dấu là thật; thay tư vấn pháp lý |

![Kế hoạch](figures/plan.svg)

*Hình 10. Kế hoạch từ sau khi nộp đề xuất đến hạn nộp MVP*

*Điểm quyết định tối 30/12.* Nếu mô hình giúp phát hiện hơn mức 17/32 và ít nhất 85% cảnh báo đúng thì bật trong luồng chính. Nếu không, mô hình chỉ gợi ý đoạn cần đọc, còn cảnh báo lấy từ quy tắc. Từ 03/01 đến 07/01/2027 là thời gian chuẩn bị chung kết: sửa theo phản hồi, tập trình diễn, bản dự phòng khi mất mạng.

## 8. Thị trường và mô hình kinh doanh

*Bảng 9. Quy mô thị trường, doanh thu tính theo năm*

| Lớp | Cách tính | Giá trị |
| --- | --- | --- |
| Toàn thị trường (TAM) | Khoảng 225.000 nhà thầu [10] × 299.000 đồng × 12 tháng | 807 tỷ đồng |
| Phục vụ được (SAM) | Giả định 10% dự thầu thường xuyên và chịu trả phí: 22.500 nhà thầu | 81 tỷ đồng |
| Đạt được năm đầu (SOM) | 300 khách trả phí, khoảng 1,3% của SAM | 1,1 tỷ đồng |

*Đối chiếu theo số hồ sơ.* Năm 2025 có khoảng 163.300 gói không phải chỉ định thầu [9]. Giả sử tỷ lệ gói có một, hai và từ ba nhà thầu (51,56%, 20,91%, 27,53%) áp dụng cho nhóm này, số hồ sơ dự thầu ít nhất là 163.300 × (0,5156 × 1 + 0,2091 × 2 + 0,2753 × 3) ≈ 287.000. Nếu mỗi hồ sơ trả 200.000 đến 500.000 đồng thì được 57 đến 144 tỷ đồng, cùng cỡ với SAM.

*Bảng 10. Gói dịch vụ dự kiến*

| Gói | Giá mỗi tháng | Nội dung |
| --- | --- | --- |
| Miễn phí | 0 đồng | Tìm gói, 3 lượt kiểm thư bảo lãnh |
| Cơ bản | 299.000 đồng | Không giới hạn kiểm hồ sơ; soát 10 bộ hồ sơ mời thầu |
| Doanh nghiệp | 999.000 đồng | Nhiều người dùng, kế hoạch nhiều gói, cài trên máy chủ riêng |

Mức giá đặt trong khoảng ThauSo đang bán, từ 199.000 đến 1.499.000 đồng [6]. BidProof không thu phí theo tỷ lệ trúng thầu hay số cảnh báo, để không có lợi ích trong việc báo nhiều. Chi phí gọi AI trên mỗi bộ hồ sơ sẽ đo ở vòng 2, mục tiêu dưới 20% giá bán.

*Mười khách hàng đầu tiên.* Trong dữ liệu có 76 nhà thầu dự từ hai gói trở lên, phần lớn làm xây lắp. BidProof liên hệ nhóm này và 3 đến 5 nhà thầu đã phỏng vấn, đề nghị kiểm miễn phí một thư bảo lãnh thật. Mục tiêu trong 60 ngày là 10 đơn vị dùng thử, 3 đơn vị trả phí.

*Kênh mở rộng.* Bán kèm chữ ký số, hóa đơn điện tử qua VNPT tỉnh, thành phố vì cùng tệp khách hàng; hiệp hội nhà thầu; bài phân tích lỗi hồ sơ hằng tuần để thu hút người dùng miễn phí.

## 9. Dữ liệu, rủi ro và pháp lý

*Bảng 11. Dữ liệu và quyền sử dụng*

| Dữ liệu | Nguồn | Quyền và cách dùng |
| --- | --- | --- |
| Gói đang mời thầu | 64 gói từ Báo Đấu thầu; người dùng nhập bảng Excel hoặc dán thông báo | Chỉ giữ dữ kiện và liên kết. Không lấy tự động từ Hệ thống mạng đấu thầu quốc gia vì ô tìm kiếm có captcha; nối trực tiếp cần cơ quan quản lý hoặc VNPT hỗ trợ |
| Hồ sơ mời thầu, kết quả thầu | 7 bộ hồ sơ công khai; 292 gói có kết quả từ báo | Giữ liên kết nguồn cho từng mục |
| Văn bản pháp luật | 14 văn bản, 5 văn bản có toàn văn | Văn bản công khai của Nhà nước |
| Hồ sơ của công ty | Người dùng tải lên | Nằm trên máy hoặc máy chủ của họ, xóa được |

*Bảng 12. Rủi ro chính và cách xử lý*

| Rủi ro | Mức | Cách giảm | Phương án B |
| --- | --- | --- | --- |
| AI bịa hoặc trích sai | Cao | Trích dẫn phải khớp nguyên văn; con số trong câu trả lời phải có trong đoạn trích | Loại kết luận đó, chỉ hiện đoạn gốc |
| Mô hình không giúp phát hiện thêm | Vừa | Đo có và không có mô hình trên cùng bộ câu | Tập trung vào tìm gói và kiểm giấy tờ |
| Lộ dữ liệu cá nhân (Nghị định 13/2023) | Vừa | Che họ tên, số định danh, điện thoại, tài khoản trước khi gửi AI | Chạy hoàn toàn tại máy, tắt dịch vụ ngoài |
| Quy định thay đổi, luật kiểm hiểu sai | Cao | Luật kiểm gắn ngày hiệu lực, tự khóa khi văn bản đổi; mời người có chuyên môn duyệt | Chuyển người xem đến khi cập nhật |
| Người dùng tin tuyệt đối | Vừa | Luôn hiện phần chưa kiểm; chữ ký, con dấu chuyển người xem | Bắt buộc xác nhận trước khi xuất |
| Thiếu dữ liệu gói mới | Cao | Nhập bảng, dán thông báo; ghi rõ đây là một phần thị trường | Hợp tác lấy dữ liệu chính thức |

Trang quét gửi SmartReader là ảnh nên chưa che được dữ liệu cá nhân; giao diện ghi rõ điều này. Thư viện mã nguồn mở được ghi kèm giấy phép; PyMuPDF dùng giấy phép AGPL nên bản thương mại phải mua giấy phép hoặc thay thư viện khác. BidProof chỉ đưa khuyến nghị, người dùng quyết định và chịu trách nhiệm nộp.

## Tài liệu tham khảo

1. [Gói thầu 115 tỷ tại Ban QLDA ĐTXD xã Diên Sanh, Quảng Trị](https://baodauthau.vn/goi-thau-115-ty-tai-ban-qlda-dtxd-xa-dien-sanh-quang-tri-bao-lanh-sai-mot-ly-truot-ca-goi-thau-post211385.html). Báo Đấu thầu.
2. [Bị loại vì mắc lỗi sơ đẳng, tính chuyên nghiệp của nhà thầu ở đâu](https://baodauthau.vn/bi-loai-vi-mac-loi-so-dang-tinh-chuyen-nghiep-cua-nha-thau-o-dau-post202856.html). Báo Đấu thầu.
3. [Sơ suất tính hợp lệ, nhà thầu mất cơ hội cạnh tranh](https://baodauthau.vn/so-suat-tinh-hop-le-nha-thau-mat-co-hoi-canh-tranh-post207730.html). Báo Đấu thầu.
4. [Thông tư 134/2026/TT-BTC: một số gói thầu chưa cập nhật quy định mới](https://baodauthau.vn/thong-tu-1342026tt-btc-mot-so-goi-thau-chua-cap-nhat-quy-dinh-moi-post209324.html). Báo Đấu thầu.
5. [Hồ sơ mời thầu điện tử gói bản quyền phần mềm](https://www.vista.gov.vn/vn-uploads/dau-thau/2025_07/e-hsmt-ban-quyen-pm.pdf). vista.gov.vn, 07/2025.
6. [ThauSo, trang chủ và bảng giá](https://thauso.vn/). Đọc ngày 24/12/2026.
7. [DauThau.info ra mắt AI tư vấn đấu thầu phiên bản mới](https://dauthau.asia/news/savefile/tin-tuc/dauthau-info-hop-tac-luatvietnam-vn-ra-mat-ai-tu-van-dau-thau-phien-ban-moi-1696.html). DauThau.info, mới đọc qua phần tóm tắt.
8. [Ứng dụng AI trong phân tích và viết hồ sơ dự thầu](https://tringhiatech.vn/vi/cau-chuyen-chuyen-doi-so/ung-dung-ai-trong-phan-tich-va-viet-ho-so-du-thau-sr85). Trí Nghĩa.
9. [Quản lý nhà nước về đấu thầu qua mạng: thách thức và cơ hội](https://www.quanlynhanuoc.vn/2026/12/01/quan-ly-nha-nuoc-ve-dau-thau-qua-mang-thach-thuc-va-co-hoi-trong-boi-canh-chinh-quyen-dia-phuong-hai-cap-tai-viet-nam/). Tạp chí Quản lý nhà nước, 01/12/2026.
10. [Nhà thầu là công ty niêm yết trên sàn chứng khoán](https://dauthau.asia/news/tin-tuc/nha-thau-la-cong-ty-niem-yet-tren-san-chung-khoan-1842.html). DauThau.info, mới đọc qua phần tóm tắt.
