# BidProof

*Trợ lý AI giúp doanh nghiệp tìm đúng gói thầu và không bị loại vì sai sót hồ sơ*

| Thông tin | Nội dung |
| --- | --- |
| Cuộc thi | VNPT AI Hackathon, Track 1, đề 06 |
| Tác giả | Nguyễn Văn Linh |
| Ngày | 24/12/2026 |
| Liên hệ | nguyenvanlinh1710.it@gmail.com |

## 1. Tổng quan

Tại Quảng Trị, một nhà thầu chào thấp hơn giá trúng 11,8 tỷ đồng ở gói 115 tỷ đồng nhưng vẫn bị loại, vì số tiền trong thư bảo lãnh ghi bằng số và bằng chữ không khớp [1]. Tại Vĩnh Long, một liên danh bị loại khỏi gói 90,22 tỷ đồng vì thư bảo lãnh thiếu hai chữ “hoặc không” [2]. Cả hai dừng lại vì một dòng chữ, không phải vì giá.

BidProof là trợ lý AI cho những công ty chỉ có một, hai người làm hồ sơ thầu. Người dùng thả hồ sơ mời thầu và hồ sơ dự thầu vào; trợ lý tự đọc, đối chiếu, soạn văn bản cần gửi và chỉ dừng lại ở việc phải có người quyết định. Mỗi kết luận đều mở được đúng dòng trong tài liệu gốc.

![Sáu tính năng chính](figures/highlights.svg)

*Hình 1. Sáu tính năng chính. Thanh ở ô đầu chỉ minh họa thứ tự xếp hạng; các số khác lấy từ sản phẩm*

Kết quả đo ngày 24/12/2026, chưa nối dịch vụ của VNPT (cách đo ở mục 6):

<!-- kpi -->
| Số | Ý nghĩa | Số | Ý nghĩa |
| --- | --- | --- | --- |
| 66/100 | lần thử, gói nhà thầu thật sự dự nằm trong 10 gói đầu của 60 gói; chọn ngẫu nhiên là 17 | 70/71 | yêu cầu đọc đúng trong 7 bộ hồ sơ mời thầu thật, 845 trang, không có cảnh báo nhầm |
| 64/74 | lỗi thật được phát hiện, lấy từ các vụ việc Báo Đấu thầu đã nêu | 112/116 | thư bảo lãnh thử bị bỏ một chữ như “hoặc”, “không” được báo lỗi; 4 thư còn lại chuyển người xem |

## 2. Vấn đề và bối cảnh

*Ai gặp vấn đề.* Doanh nghiệp nhỏ và vừa dự thầu xây lắp, hàng hóa và dịch vụ, nơi người làm hồ sơ thường kiêm nhiều việc. Đề 06 hỏi cách giúp họ tiếp cận nhiều cơ hội hơn mà không phải tăng tương ứng nguồn lực. Có ba điểm nghẽn, mỗi điểm đều có số liệu công khai.

*Bảng 1. Ba điểm nghẽn và bằng chứng*

| Điểm nghẽn | Bằng chứng |
| --- | --- |
| Bỏ lỡ gói phù hợp | Năm 2025 có 548.789 gói được đăng tải; 51,56% số gói chỉ có một nhà thầu tham dự [3]. Khảo sát của VCCI và UNDP nêu thư mời thầu không được công bố rộng rãi là một khó khăn thường gặp [4] |
| Hồ sơ dài, thời gian ngắn | Thời gian chuẩn bị quá ngắn cũng nằm trong nhóm khó khăn doanh nghiệp gặp nhiều nhất [4]. Một bộ hồ sơ mời thầu thật dài 171 trang, chỉ 34 trang là phần riêng của gói [5] |
| Bị loại vì giấy tờ | Báo Đấu thầu xem bảo đảm dự thầu sai là nhóm lỗi phổ biến nhất [6]; thư bảo lãnh sai không được bổ sung sau khi đóng thầu |

*Bảng 2. Bốn nhà thầu bị loại vì thư bảo lãnh*

| Gói thầu | Sai sót | Điều đáng tiếc |
| --- | --- | --- |
| 115 tỷ đồng, Quảng Trị [1] | Số tiền bằng số và bằng chữ lệch nhau | Chào thấp hơn giá trúng 11,8 tỷ đồng |
| 90,22 tỷ đồng, Vĩnh Long [2] | Cam kết thứ 4 thiếu hai chữ “hoặc không” | Bị loại ngay ở bước xét tính hợp lệ |
| 12,68 tỷ đồng, Phú Thọ [7] | Thiếu câu cuối “cam kết thanh toán vô điều kiện” | Chào 11,863 tỷ đồng, thấp hơn giá trúng 11,995 tỷ đồng |
| 108,256 tỷ đồng, Quảng Ninh [8] | Thiếu nội dung về nghĩa vụ thanh toán | Nhà thầu nhận là không kiểm tra lại thư của ngân hàng; gói bị hủy thầu |

*Người trong nghề nói gì.* Ở vụ Phú Thọ, ông Lê Văn Trọng, Giám đốc Công ty CP Cao ốc Việt, cho biết ngân hàng đã đánh máy thiếu dòng cuối của mẫu [7]. Nhiều nhà thầu thừa nhận nội dung thư phụ thuộc vào ngân hàng, nơi đôi khi vẫn dùng mẫu chung hoặc mẫu cũ [2]. TS. Nguyễn Việt Hùng, nguyên Vụ trưởng Vụ Quản lý đấu thầu, nói về các sai sót khi nộp hồ sơ: “Đây đều là những sai sót hoàn toàn có thể loại trừ nếu doanh nghiệp xây dựng quy trình kiểm soát hồ sơ chặt chẽ trước khi nộp” [9]. Doanh nghiệp nhỏ thiếu đúng thứ đó: một người thứ hai để đọc lại.

*Vì sao là lúc này.* Chỉ trong hơn hai tháng, mẫu thư bảo lãnh đã được sửa hai lần, bởi Thông tư 134/2026 từ 09/09 và Thông tư 168/2026 từ 14/11 [10] [11]. Luật Đấu thầu mới có hiệu lực từ 01/03/2027. Mẫu dùng đúng tháng trước có thể đã lỗi thời ở gói phát hành tháng này.

*Phần chưa xác thực.* Các bằng chứng trên là phát biểu và số liệu đã công bố. Tác giả chưa phỏng vấn trực tiếp nhà thầu; đây là việc đầu tiên trong kế hoạch ở mục 7.

## 3. Hiện trạng và khoảng trống

*Bảng 3. So với các cách làm hiện có, theo thông tin công khai đọc đến ngày 24/12/2026*

| Tính năng | Tự làm | Chatbot chung | ThauSo [12] | BidProof |
| --- | --- | --- | --- | --- |
| Tìm gói đang mời thầu | Lọc trên Hệ thống | Không | Lọc theo lĩnh vực, địa bàn, giá; cập nhật mỗi 30 phút | Xếp hạng theo hợp đồng đã làm, nêu lý do từng gói |
| Tóm tắt, hỏi đáp hồ sơ | Tự đọc | Có, có thể trích sai | Có, kèm độ tin cậy | Có, trích dẫn được đối chiếu với trang gốc |
| Rà soát hồ sơ dự thầu | Bằng mắt | Không ổn định | Có, đối chiếu yêu cầu của gói | Có, gồm so từng chữ thư bảo lãnh với mẫu |
| Thực hiện cả chuỗi việc | Tự làm | Người dùng hỏi từng câu | Người dùng chọn từng việc | Trợ lý tự nối các bước, kiểm lại, chuyển người |
| Mẫu và luật theo ngày phát hành | Tùy kinh nghiệm | Không | Tìm căn cứ hết hiệu lực; không nêu chọn theo ngày | Có |
| Tách phần riêng khỏi mẫu | Không | Không | Không thấy nêu | Có, so với 38 mẫu |
| Công khai độ chính xác | Không | Không | Không thấy nêu | Có, kèm chương trình đo |

ThauSo mạnh hơn về dữ liệu gói thầu; DauThau.info mạnh về tra cứu và hỏi đáp pháp luật [13]; Trí Nghĩa hỗ trợ viết hồ sơ [14]. BidProof không cạnh tranh bằng số lượng tin thầu mà bằng độ tin cậy của khâu cuối, nơi một lỗi nhỏ làm mất cả gói.

*Thế giới đang đi về đâu.* Trung Quốc đưa việc gợi ý gói hợp với nhà thầu và tự đối chiếu hồ sơ dự thầu trước khi nộp vào định hướng ứng dụng AI toàn quốc [15]. Hàn Quốc chi 1,78 tỷ won cho nền tảng AI giúp cơ quan nhà nước lập hồ sơ mời thầu [16]. Một nghiên cứu năm 2026 về trợ lý AI cho nhà thầu nhận xét phần lớn công trình vẫn phục vụ bên mua [17]. Tại Croatia và Romania, công sức chuẩn bị hồ sơ là rào cản hành chính hàng đầu trước khi ký hợp đồng công, với 44% và 55% doanh nghiệp được hỏi [18].

*Khoảng trống:* bên mời thầu đang được AI hỗ trợ ngày càng nhiều, còn nhà thầu nhỏ vẫn tự đọc bằng mắt. BidProof đứng về phía nhà thầu.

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

### 5.1 Trợ lý làm phần việc tay, con người giữ quyền quyết định

![Vòng làm việc của Trợ lý](figures/agent-loop.svg)

*Hình 2. Vòng làm việc của Trợ lý*

Trợ lý nhận tệp hoặc một câu giao việc, lập kế hoạch, gọi công cụ phù hợp rồi kiểm lại kết quả của chính mình: trích dẫn được đọc lại trong tệp gốc, thư bảo lãnh tự soạn phải qua đúng bộ kiểm dùng cho thư của ngân hàng. Nếu hồ sơ thay đổi giữa chừng, trợ lý đọc lại và làm lại các bước liên quan. Kết quả cuối cùng không phải một bản báo cáo dài mà là danh sách ngắn những việc cần người quyết định, xếp theo mức gấp.

![Việc cần quyết định](figures/screen-agent-tasks.png) ![Các bước đã làm](figures/screen-agent-steps.png)

*Hình 3. Sau một lần thả ba tệp. Trái: việc cần người quyết định. Phải: các bước trợ lý đã làm (dữ liệu mẫu)*

*Bốn giới hạn được đặt sẵn.* Trợ lý không nộp thầu, không gửi thư, không duyệt và không xóa thay người dùng. Mỗi lượt tối đa 14 bước và 90 giây. Mô hình ngôn ngữ chỉ được đề xuất thứ tự công việc, không được tự tạo công cụ mới. Câu chữ ẩn trong tài liệu nhằm điều khiển AI bị chặn trước khi tới mô hình.

### 5.2 Người dùng làm gì với BidProof

![Bản đồ tính năng](figures/feature-map.svg)

*Hình 4. Các tính năng theo ba bước của một gói thầu*

*Bước 1. Tìm và chọn gói.* Công ty khai năng lực một lần. BidProof xếp các gói đang mời thầu theo ba căn cứ: việc giống hợp đồng đã làm, địa phương đã làm, quy mô vừa sức. Gói vượt quá xa năng lực bị đẩy xuống, thông tin nào chưa có thì ghi là chưa rõ.

![Tìm gói](figures/screen-find.png)

*Hình 5. Hai trong 64 gói thật, xếp cho công ty mẫu ở Đắk Lắk: một gói nên xem, một gói vượt sức*

*Bước 2. Đọc và hỏi lại.* Người dùng thấy phần viết riêng của gói, từng yêu cầu đã đạt hay còn thiếu, chủ đầu tư vừa sửa những gì, và những điều nên hỏi trước hạn làm rõ.

![Soát hồ sơ mời thầu](figures/screen-review.png)

> (1) Vấn đề tìm thấy. (2) Đoạn trích nguyên văn, kèm số trang. (3) Căn cứ còn hiệu lực vào ngày phát hành hồ sơ. (4) Câu hỏi soạn sẵn. (5) Người dùng chọn có hỏi hay không. (6) Đúng dòng đó được tô trên trang gốc.

*Hình 6. Soát điều khoản: hồ sơ dẫn mẫu bảo lãnh đã bị sửa (dữ liệu mẫu)*

*Bước 3. Lập và nộp hồ sơ.* BidProof điền sẵn thư bảo lãnh, giấy ủy quyền theo mẫu, rồi kiểm toàn bộ hồ sơ. Thư bảo lãnh được so từng chữ với mẫu đang có hiệu lực. Lỗi được nêu kèm câu chữ đúng và một văn bản soạn sẵn để đề nghị ngân hàng phát hành lại, khi vẫn còn thời gian sửa.

![Kiểm hồ sơ dự thầu](figures/screen-bid-check.png)

> (1) Kết luận chung. (2) Hai chữ bị thiếu, đặt trong câu của mẫu. (3) Việc cần làm với ngân hàng. (4) Đúng chỗ thiếu trên thư.

*Hình 7. Kiểm thư bảo lãnh, dựng lại lỗi của gói 90,22 tỷ đồng ở Vĩnh Long (dữ liệu mẫu)*

### 5.3 Vì sao cần AI

Quy tắc viết sẵn chỉ nhận ra những cách viết đã biết. Ví dụ, quy tắc nhận ra câu “có hợp đồng bị chấm dứt trước hạn thì không đạt”, nhưng bỏ sót “chỉ cần một hợp đồng bị thanh lý sớm, hồ sơ dự thầu bị loại ngay”, dù hai câu cùng nghĩa. Tác giả đã đo bốn phương án chạy tại máy trên 32 câu vi phạm và 32 câu hợp lệ trước khi chọn mô hình ngôn ngữ lớn.

*Bảng 5. Các phương án soát điều khoản*

| Phương án | Kết quả | Nhận xét |
| --- | --- | --- |
| Quy tắc viết sẵn | Phát hiện 17/32, nhầm 0/32 | Nhanh, giải thích được, bỏ sót cách viết khác |
| Embedding nhỏ (multilingual-e5-small) | Xếp đúng thứ tự 58%, đoán ngẫu nhiên là 50% | Tìm được đoạn gần nghĩa, không phân biệt được cấm và cho phép |
| Mô hình suy diễn (mDeBERTa, 339 MB) | Phát hiện 2/32, nhầm 1/32 | Hầu như không nhận ra vi phạm |
| Mô hình ngôn ngữ nhỏ (Qwen3 0.6B) | Phát hiện 19/32, nhầm 21/32 | Báo nhầm quá nhiều để dùng được |
| Mô hình ngôn ngữ lớn của VNPT | Chưa đo, chờ khóa truy cập | Kỳ vọng hiểu cách diễn đạt mới; đầu ra phải qua cổng kiểm chứng |

Mô hình nhỏ không đủ, và chỉ dùng AI thì không đủ tin cậy. Vì vậy quy tắc giữ phần chắc chắn, mô hình ngôn ngữ lớn đề cử phần quy tắc bỏ sót, cổng kiểm chứng loại kết luận không có bằng chứng.

### 5.4 Kiến trúc và công nghệ

![Kiến trúc](figures/architecture.svg)

*Hình 8. Năm lớp công nghệ. Lớp viền đậm là phần kiểm chứng do BidProof tự xây dựng*

*Luồng dữ liệu.* Tệp hồ sơ được chuyển thành văn bản kèm số trang, tách thành điều khoản, so với luật còn hiệu lực vào ngày phát hành. Dữ liệu cá nhân được che trước khi gửi cho AI. Kết quả của AI quay lại lớp kiểm chứng rồi mới tới người dùng.

*Bảng 6. Kỹ thuật dùng trong từng việc*

| Việc | Kỹ thuật | Khi dịch vụ VNPT gián đoạn |
| --- | --- | --- |
| Điều phối công việc | Vòng lập kế hoạch, gọi công cụ, tự kiểm; mô hình ngôn ngữ đề xuất thứ tự | Dùng thứ tự định sẵn |
| Tìm gói | VNPT Embedding so nghĩa, BM25 so từ, cộng địa phương và quy mô | multilingual-e5-small chạy tại máy (giấy phép MIT) |
| Đọc tài liệu | PyMuPDF, python-docx, openpyxl; SmartReader cho trang quét và ảnh | Ghi là chưa kiểm, người dùng chép chữ cạnh ảnh |
| Đọc nhanh | So từng cụm 6 âm tiết với 38 mẫu của Thông tư 79/2025 và 134/2026 | Không ảnh hưởng |
| Hỏi hồ sơ | RAG (tìm đoạn liên quan rồi mới trả lời): BM25 và Embedding tìm đoạn, mô hình ngôn ngữ hoặc SmartBot viết câu trả lời; SmartVoice nghe và đọc | Trích nguyên văn đoạn tìm được |
| Soát điều khoản | 8 luật kiểm viết thành quy tắc, mô hình ngôn ngữ đề cử thêm | Chỉ dùng quy tắc |
| Kiểm giấy tờ, bảng giá | So từng chữ cam kết với Mẫu 04A, 04B; đối chiếu tiền, ngày, tỷ lệ; quy tắc sửa lỗi số học của Nghị định 214/2025 | Không ảnh hưởng |

![Cổng kiểm chứng](figures/gate.svg)

*Hình 9. Cổng kiểm chứng: một nghi vấn phải qua các tầng này trước khi thành cảnh báo*

Tầng 1 không dùng AI, và kết luận “Đã xác định” của quy tắc chỉ cần qua tầng này. Tầng 2 và 3 cần mô hình ngôn ngữ; tầng 3 cần đủ ba mô hình, hiện mới cấu hình hai nên chưa bật.

*Bảng 7. Tám luật kiểm và căn cứ trong Nghị định 214/2025*

| Dấu hiệu trong hồ sơ mời thầu | Căn cứ |
| --- | --- |
| Hợp đồng tương tự bị giới hạn địa bàn | Khoản 2 Điều 26: không nêu điều kiện làm hạn chế sự tham gia của nhà thầu |
| Thiết bị bắt buộc thuộc sở hữu của nhà thầu | Khoản 2 Điều 26 |
| Chứng nhận gắn với địa điểm hoặc hợp đồng đang thực hiện | Khoản 2 Điều 26 |
| Loại nhà thầu vì mọi hợp đồng từng bị chấm dứt | Khoản 2 Điều 26 |
| Đòi giấy ủy quyền, xác nhận riêng của hãng hoặc chủ đầu tư | Khoản 2 Điều 26 |
| Nêu nhãn hiệu nhưng thiếu “hoặc tương đương” | Khoản 9 Điều 26 |
| Đòi giấy phép, giấy ủy quyền bán hàng của nhà sản xuất | Khoản 12 Điều 26 |
| Chấm uy tín tham dự thầu trong phần kỹ thuật | Khoản 2 Điều 20 |

Năm luật dựa vào quy định chung ở khoản 2 nên chỉ nêu là điều đáng hỏi, không kết luận chủ đầu tư vi phạm. Hai điều này không bị Nghị định 349/2026 sửa. Tám luật chưa có chuyên gia đấu thầu duyệt.

*Điểm mới* nằm ở cách kết hợp, không phải ở một thuật toán mới: trợ lý tự làm nhưng phải tự chứng minh, và mỗi gói được xét theo đúng mẫu, đúng luật của ngày phát hành. Máy chủ viết bằng Python (FastAPI), giao diện web, có tệp đóng gói Docker để đưa lên VNPT Cloud.

## 6. Bằng chứng khả thi

*Bảng 8. Kết quả ngày 24/12/2026, chưa nối dịch vụ của VNPT*

| Nội dung thử | Kết quả |
| --- | --- |
| Tìm gói, 100 lần nhà thầu quay lại dự thầu | Gói đúng nằm trong 10 gói đầu: 66 lần. Chỉ so từ: 41. Chỉ so nghĩa: 39. Ngẫu nhiên: 17 |
| 7 bộ hồ sơ mời thầu thật, 845 trang | Đọc đúng 70/71 yêu cầu, tìm ra 1 điều khoản đáng hỏi, không có cảnh báo nhầm |
| Lỗi thật do Báo Đấu thầu nêu, tập giữ riêng | Phát hiện 64/74 |
| Hỏi hồ sơ thật | Trả lời đúng 22/22; từ chối đúng 28/28 câu hồ sơ không có |
| 116 thư bảo lãnh bị bỏ một trong các chữ “hoặc, không, từ, chối, phải” | 112 thư báo lỗi, 4 thư chuyển người xem, không lọt thư nào |
| 1.042 thư bị bỏ một chữ bất kỳ | 786 thư báo lỗi, 162 thư chuyển người xem, 94 thư không báo vì là chữ phụ hoặc tên riêng |
| 48 thư viết khác cách nhưng đủ ý | Không báo nhầm thư nào |
| Trợ lý trên 7 bộ hồ sơ thật | 6 đến 7 bước, soạn 3 đến 5 tệp, còn 2 đến 7 việc cần người quyết định; khoảng 1 giây sau khi đọc xong |
| Tốc độ đọc | 845 trang trong 12 giây trên máy tính xách tay |

![Kết quả trước và sau](figures/results.svg)

*Hình 10. Bản đầu và bản hiện tại trên dữ liệu thật*

*Cách đo tìm gói.* Mỗi lần thử chỉ cho hệ thống biết những gói nhà thầu đã dự trước đó, rồi xếp 60 gói công bố gần thời điểm ấy. Phần kéo kết quả lên nhiều nhất là địa phương và quy mô; so nghĩa giúp gói đúng đứng cao hơn trong nhóm đầu.

*Tập giữ riêng.* Luật kiểm được viết theo 91 lỗi từ 14 bài báo. Sau đó mới đo trên 74 lỗi từ 12 bài khác, chưa xem khi viết luật; người chỉ ra lỗi là Báo Đấu thầu, không phải tác giả. Bản đầu đạt 0/74 vì lúc đó chưa có các phép kiểm này.

*Đã có:* trọn luồng từ tìm gói tới kiểm hồ sơ trên giao diện web, 349 bài kiểm thử tự động đều đạt. *Chưa có:* kết quả với dịch vụ VNPT thật (phần kết nối đã viết, mới thử với máy chủ mô phỏng), số đo trên bản quét và chữ viết tay, thử nghiệm với người làm đấu thầu.

*Giới hạn.* Bảy bộ hồ sơ thật cũng được dùng khi cải tiến bộ đọc, nên hồ sơ mới có thể cho kết quả thấp hơn. Thư bảo lãnh trong phép thử là lỗi tạo có hệ thống từ mẫu, chưa phải thư ngân hàng thật. Phần soát điều khoản mới phát hiện khoảng một nửa số vi phạm trong bộ câu thử vì chỉ dùng quy tắc.

## 7. Phạm vi MVP và kế hoạch

*Một luồng chính cho vòng 2:* tìm gói hợp với công ty, đọc yêu cầu của hồ sơ mời thầu, kiểm thư bảo lãnh trước khi nộp, do trợ lý nối lại thành một lần thao tác. Luồng này đã chạy được; vòng 2 tập trung nối dịch vụ VNPT thật, đo lại và cho người làm thầu dùng thử.

*Bảng 9. Phạm vi MVP*

| Bắt buộc có | Có thì tốt | Không làm |
| --- | --- | --- |
| Trợ lý điều phối; tìm và xếp hạng gói; đọc yêu cầu, so năng lực; soát điều khoản có AI; kiểm thư bảo lãnh; trích dẫn mở được | Hỏi bằng giọng nói; kế hoạch nhiều gói; tra cứu đối thủ | Nộp thầu thay người dùng; kết luận chữ ký, con dấu là thật; thay tư vấn pháp lý |

![Kế hoạch](figures/plan.svg)

*Hình 11. Kế hoạch từ sau khi nộp đề xuất đến hạn nộp MVP*

*Điểm quyết định tối 30/12.* Nếu mô hình giúp phát hiện hơn mức 17/32 và ít nhất 85% cảnh báo đúng thì bật trong luồng chính. Nếu không, mô hình chỉ gợi ý đoạn cần đọc, còn cảnh báo lấy từ quy tắc. Từ 03/01 đến 07/01/2027 là thời gian chuẩn bị chung kết: sửa theo phản hồi, tập trình diễn, bản dự phòng khi mất mạng.

## 8. Thị trường và mô hình kinh doanh

*Bảng 10. Quy mô thị trường, doanh thu quy đổi theo năm*

| Lớp | Cách tính | Giá trị |
| --- | --- | --- |
| Toàn thị trường (TAM) | Khoảng 225.000 nhà thầu [19] × 299.000 đồng × 12 tháng | 807 tỷ đồng |
| Phục vụ được (SAM) | Giả định 10% dự thầu thường xuyên và chịu trả phí: 22.500 nhà thầu | 81 tỷ đồng |
| Mục tiêu cuối năm đầu (SOM) | 300 khách trả phí, khoảng 1,3% của SAM; quy đổi như thể cả 300 khách trả đủ 12 tháng | 1,1 tỷ đồng |

*Đối chiếu theo số hồ sơ.* Năm 2025 có khoảng 163.300 gói không phải chỉ định thầu [3]. Giả sử tỷ lệ gói có một, hai và từ ba nhà thầu (51,56%, 20,91%, 27,53%) áp dụng cho nhóm này, số hồ sơ dự thầu ít nhất là 163.300 × (0,5156 × 1 + 0,2091 × 2 + 0,2753 × 3) ≈ 287.000. Nếu mỗi hồ sơ trả 200.000 đến 500.000 đồng thì được 57 đến 144 tỷ đồng, cùng cỡ với SAM.

*Bảng 11. Gói dịch vụ dự kiến*

| Gói | Giá mỗi tháng | Nội dung |
| --- | --- | --- |
| Miễn phí | 0 đồng | Tìm gói, 3 lượt kiểm thư bảo lãnh |
| Cơ bản | 299.000 đồng | Trợ lý; 100 lượt kiểm hồ sơ dự thầu; soát 10 bộ hồ sơ mời thầu |
| Doanh nghiệp | 999.000 đồng | Nhiều người dùng, kế hoạch nhiều gói, cài trên máy chủ riêng |

Mức giá đặt trong khoảng ThauSo đang bán, từ 199.000 đến 1.499.000 đồng [12]. BidProof không thu phí theo tỷ lệ trúng thầu hay số cảnh báo, để không có lợi ích trong việc báo nhiều. Chi phí gọi AI trên mỗi bộ hồ sơ sẽ đo ở vòng 2, mục tiêu dưới 20% giá bán.

*Mười khách hàng đầu tiên.* Trong dữ liệu có 76 nhà thầu dự từ hai gói trở lên, phần lớn làm xây lắp. BidProof liên hệ nhóm này và 3 đến 5 nhà thầu sẽ phỏng vấn, đề nghị kiểm miễn phí một thư bảo lãnh thật. Mục tiêu trong 60 ngày là 10 đơn vị dùng thử, 3 đơn vị trả phí.

*Kênh mở rộng.* Bán kèm chữ ký số, hóa đơn điện tử qua VNPT tỉnh, thành phố vì cùng tệp khách hàng; hiệp hội nhà thầu; bài phân tích lỗi hồ sơ hằng tuần để thu hút người dùng miễn phí.

## 9. Dữ liệu, rủi ro và pháp lý

*Bảng 12. Dữ liệu và quyền sử dụng*

| Dữ liệu | Nguồn | Quyền và cách dùng |
| --- | --- | --- |
| Gói đang mời thầu | 64 gói từ Báo Đấu thầu; người dùng nhập bảng Excel hoặc dán thông báo | Chỉ giữ dữ kiện và liên kết. Không lấy tự động từ Hệ thống mạng đấu thầu quốc gia vì ô tìm kiếm có captcha; nối trực tiếp cần cơ quan quản lý hoặc VNPT hỗ trợ |
| Hồ sơ mời thầu, kết quả thầu | 7 bộ hồ sơ công khai; 292 gói có kết quả từ báo | Giữ liên kết nguồn cho từng mục |
| Văn bản pháp luật | 16 văn bản, 5 văn bản có toàn văn | Văn bản công khai của Nhà nước |
| Hồ sơ của công ty | Người dùng tải lên | Nằm trên máy hoặc máy chủ của họ, xóa được. MVP phục vụ một công ty mỗi bản cài; bản dùng chung phải tách kho dữ liệu của từng khách trước khi mở bán |

*Bảng 13. Rủi ro chính và cách xử lý*

| Rủi ro | Mức | Cách giảm | Phương án B |
| --- | --- | --- | --- |
| AI bịa hoặc trích sai | Cao | Trích dẫn phải khớp nguyên văn; con số trong câu trả lời phải có trong đoạn trích | Loại kết luận đó, chỉ hiện đoạn gốc |
| Tài liệu cài chỉ dẫn để điều khiển AI | Vừa | Tìm và chặn câu nhắm vào AI trước khi gửi; mô hình không có quyền nộp, gửi, xóa | Chỉ dùng quy tắc với tệp đó |
| Mô hình không giúp phát hiện thêm | Vừa | Đo có và không có mô hình trên cùng bộ câu | Tập trung vào tìm gói và kiểm giấy tờ |
| Lộ dữ liệu cá nhân (Luật 91/2025, Nghị định 356/2025) | Vừa | Che họ tên, số định danh, điện thoại, tài khoản trước khi gửi AI | Chạy hoàn toàn tại máy, tắt dịch vụ ngoài |
| Quy định thay đổi, luật kiểm hiểu sai | Cao | Luật kiểm gắn ngày hiệu lực, tự khóa khi văn bản đổi; mời người có chuyên môn duyệt | Chuyển người xem đến khi cập nhật |
| Người dùng tin tuyệt đối | Vừa | Ghi “không thấy lỗi trong phạm vi kiểm”, không ghi “hợp lệ”; chữ ký, con dấu chuyển người xem | Bắt buộc xác nhận trước khi xuất |
| Thiếu dữ liệu gói mới | Cao | Nhập bảng, dán thông báo; ghi rõ đây là một phần thị trường | Hợp tác lấy dữ liệu chính thức |

Trang quét gửi SmartReader là ảnh nên chưa che được dữ liệu cá nhân; giao diện ghi rõ điều này. Thư viện mã nguồn mở được ghi kèm giấy phép; PyMuPDF dùng giấy phép AGPL nên bản thương mại phải mua giấy phép hoặc thay thư viện khác. BidProof chỉ đưa khuyến nghị, người dùng quyết định và chịu trách nhiệm nộp.

## Tài liệu tham khảo

1. [Gói thầu 115 tỷ tại Ban QLDA ĐTXD xã Diên Sanh, Quảng Trị](https://baodauthau.vn/goi-thau-115-ty-tai-ban-qlda-dtxd-xa-dien-sanh-quang-tri-bao-lanh-sai-mot-ly-truot-ca-goi-thau-post211385.html). Báo Đấu thầu.
2. [“Sảy chân” vì bảo lãnh dự thầu: lỗi nhỏ, hậu quả lớn](https://baodauthau.vn/say-chan-vi-bao-lanh-du-thau-loi-nho-hau-qua-lon-post190853.html). Báo Đấu thầu.
3. [Quản lý nhà nước về đấu thầu qua mạng: thách thức và cơ hội](https://www.quanlynhanuoc.vn/2026/12/01/quan-ly-nha-nuoc-ve-dau-thau-qua-mang-thach-thuc-va-co-hoi-trong-boi-canh-chinh-quyen-dia-phuong-hai-cap-tai-viet-nam/). Tạp chí Quản lý nhà nước, 01/12/2026.
4. [Hoàn thiện khung pháp lý để doanh nghiệp tham gia đấu thầu công tại địa phương](https://baochinhphu.vn/hoan-thien-khung-phap-ly-de-dn-tham-gia-dau-thau-cong-tai-dia-phuong-102220616114721406.htm). Khảo sát của VCCI và UNDP, Báo Chính phủ, 16/06/2022.
5. [Hồ sơ mời thầu điện tử gói bản quyền phần mềm](https://www.vista.gov.vn/vn-uploads/dau-thau/2025_07/e-hsmt-ban-quyen-pm.pdf). vista.gov.vn, 07/2025.
6. [Bị loại vì mắc lỗi sơ đẳng, tính chuyên nghiệp của nhà thầu ở đâu](https://baodauthau.vn/bi-loai-vi-mac-loi-so-dang-tinh-chuyen-nghiep-cua-nha-thau-o-dau-post202856.html). Báo Đấu thầu.
7. [Nhà thầu bị loại vì thiếu sót của ngân hàng bảo lãnh, Quốc lộ 2D, Phú Thọ](https://baodauthau.vn/goi-thau-sua-chua-tuyen-quoc-lo-2d-tai-phu-tho-nha-thau-bi-loai-vi-thieu-sot-cua-ngan-hang-bao-lanh-post177638.html). Báo Đấu thầu.
8. [Muôn kiểu trượt thầu vì... sơ suất](https://baodauthau.vn/muon-kieu-truot-thau-vi-so-suat-post183097.html). Báo Đấu thầu.
9. [Tối ưu hoá cơ hội trúng thầu: bắt đúng “bệnh”, chọn đúng chiến lược](https://baodauthau.vn/toi-uu-hoa-co-hoi-trung-thau-bat-dung-benh-chon-dung-chien-luoc-post203303.html). Phỏng vấn TS. Nguyễn Việt Hùng, Báo Đấu thầu.
10. [Thông tư 134/2026/TT-BTC: một số gói thầu chưa cập nhật quy định mới](https://baodauthau.vn/thong-tu-1342026tt-btc-mot-so-goi-thau-chua-cap-nhat-quy-dinh-moi-post209324.html). Báo Đấu thầu.
11. [Thông tư 168/2026/TT-BTC, khoản 5 Điều 7](https://mcdn.thuvienphapluat.vn/uploads/tintuc/2026/11/18/Th%C3%B4ng-t%C6%B0-168-2026-TT-BTC.pdf). Bộ Tài chính.
12. [ThauSo, trang chủ và bảng giá](https://thauso.vn/). Đọc ngày 24/12/2026.
13. [DauThau.info ra mắt AI tư vấn đấu thầu phiên bản mới](https://dauthau.asia/news/savefile/tin-tuc/dauthau-info-hop-tac-luatvietnam-vn-ra-mat-ai-tu-van-dau-thau-phien-ban-moi-1696.html). DauThau.info, mới đọc qua phần tóm tắt.
14. [Ứng dụng AI trong phân tích và viết hồ sơ dự thầu](https://tringhiatech.vn/vi/cau-chuyen-chuyen-doi-so/ung-dung-ai-trong-phan-tich-va-viet-ho-so-du-thau-sr85). Trí Nghĩa.
15. [Ý kiến thực hiện về đẩy nhanh ứng dụng AI trong đấu thầu, văn bản 195 năm 2026](https://www.gov.cn/zhengce/zhengceku/202602/content_7058164.htm). Ủy ban Cải cách và Phát triển Quốc gia Trung Quốc, tiếng Trung.
16. [Hàn Quốc xây nền tảng AI quản lý mua sắm phần mềm công](https://www.ddaily.co.kr/page/view/2026052614231514644). Digital Daily, 26/05/2026, tiếng Hàn.
17. [Trợ lý AI sàng lọc gói thầu cho nhà thầu tại Colombia](https://ceur-ws.org/Vol-4290/icaiw_waai_3.pdf). CEUR Workshop Proceedings 4290, 2026.
18. [Khảo sát doanh nghiệp về mua sắm công tại Croatia, Ba Lan, Romania](https://blogs.worldbank.org/en/governance/firm-level-surveys-can-inform-reform-efforts-promote-more-sme-participation-public). Ngân hàng Thế giới, khảo sát tháng 5 đến 6/2021.
19. [Nhà thầu là công ty niêm yết trên sàn chứng khoán](https://dauthau.asia/news/tin-tuc/nha-thau-la-cong-ty-niem-yet-tren-san-chung-khoan-1842.html). DauThau.info, mới đọc qua phần tóm tắt.
