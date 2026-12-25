# ClauseBid

*Trợ lý AI giúp doanh nghiệp tìm đúng gói thầu và không bị loại vì sai sót hồ sơ*

| Thông tin | Nội dung |
| --- | --- |
| Cuộc thi | VNPT AI Hackathon, Track 1, đề 06 |
| Tác giả | Nguyễn Văn Linh, Nguyễn Minh Nhật |
| Liên hệ | nguyenvanlinh1710.it@gmail.com, minhnhat178.ai@gmail.com |

## 1. Tổng quan

Tại Quảng Trị, một nhà thầu chào thấp hơn giá trúng 11,8 tỷ đồng ở gói 115 tỷ đồng nhưng vẫn bị loại, vì số tiền trong thư bảo lãnh ghi bằng số và bằng chữ không khớp [1]. Tại Vĩnh Long, một liên danh bị loại khỏi gói 90,22 tỷ đồng vì thư bảo lãnh thiếu hai chữ “hoặc không” [2]. Cả hai dừng lại vì một dòng chữ, không phải vì giá.

ClauseBid là trợ lý AI cho doanh nghiệp tham gia đấu thầu. Người dùng đưa hồ sơ mời thầu và hồ sơ dự thầu vào; trợ lý đọc, đối chiếu, soạn văn bản cần gửi, tính phương án giá chào và chỉ dừng lại ở việc cần người quyết định. Mỗi kết luận đều dẫn đến đúng dòng trong tài liệu gốc.

![Sáu tính năng chính](figures/highlights.svg)

*Hình 1. Sáu tính năng chính. Thanh ở ô đầu chỉ minh họa thứ tự xếp hạng; các số khác lấy từ sản phẩm*

Kết quả đo ngày 25/12/2026, trước khi tích hợp dịch vụ VNPT; mô hình ngôn ngữ tạm thời là mô hình mở vận hành cục bộ:

<!-- kpi -->
| Số | Ý nghĩa | Số | Ý nghĩa |
| --- | --- | --- | --- |
| 15/16 | vi phạm có cách diễn đạt mới được AI phát hiện; chỉ dùng quy tắc là 0/16. AI cũng phát hiện sai 4/16 câu hợp lệ | 70/71 | yêu cầu được trích xuất đúng trong 7 bộ hồ sơ mời thầu thật, 845 trang, không có cảnh báo sai |
| 64/74 | sai sót thật trong hồ sơ mời thầu được phát hiện, do Báo Đấu thầu nêu | 264/272 | thư bảo lãnh thử nghiệm thiếu một từ trọng yếu được cảnh báo; 8 thư còn lại chuyển người xem |

## 2. Vấn đề và bối cảnh

Đề 06 hỏi cách giúp doanh nghiệp tiếp cận nhiều cơ hội đấu thầu hơn mà không tăng tương ứng nguồn lực. Ba điểm nghẽn dưới đây đều có số liệu công khai.

*Bảng 1. Ba điểm nghẽn và bằng chứng*

| Điểm nghẽn | Bằng chứng |
| --- | --- |
| Khó tìm gói phù hợp | 548.789 gói được đăng tải năm 2025, vượt khả năng sàng lọc thủ công; 51,56% số gói có kết quả chỉ có một nhà thầu dự [3]. Thư mời thầu không được công bố rộng rãi là khó khăn thường gặp [4] |
| Hồ sơ dài, thời gian ngắn | Thời gian chuẩn bị quá ngắn thuộc nhóm khó khăn doanh nghiệp gặp nhiều nhất [4]. Một bộ hồ sơ thật dài 171 trang, chỉ 34 trang là nội dung riêng của gói [5] |
| Bị loại vì giấy tờ | Bảo đảm dự thầu sai là nhóm lỗi phổ biến nhất theo Báo Đấu thầu [6]; thư bảo lãnh sai không được bổ sung sau khi đóng thầu |

*Bảng 2. Bốn nhà thầu bị loại vì thư bảo lãnh*

| Gói thầu | Sai sót | Hậu quả |
| --- | --- | --- |
| 115 tỷ đồng, Quảng Trị [1] | Số tiền bằng số và bằng chữ không khớp | Bị loại dù chào thấp hơn giá trúng 11,8 tỷ đồng |
| 90,22 tỷ đồng, Vĩnh Long [2] | Cam kết thứ 4 thiếu “hoặc không” so với mẫu | Bị loại ở bước xét tính hợp lệ |
| 12,68 tỷ đồng, Phú Thọ [7] | Thiếu câu cuối “cam kết thanh toán vô điều kiện” | Bị loại dù chào 11,863 tỷ đồng, giá trúng là 11,995 tỷ đồng |
| 108,256 tỷ đồng, Quảng Ninh [8] | Thiếu nội dung về nghĩa vụ thanh toán | Bị loại, gói thầu bị hủy |

*Ghi nhận từ thực tiễn.* Ở vụ Phú Thọ, ông L.V.T., giám đốc nhà thầu đứng đầu liên danh, cho biết ngân hàng đánh máy thiếu dòng cuối của mẫu [7]. Ngân hàng đôi khi vẫn dùng mẫu chung hoặc mẫu cũ [2]. TS. N.V.H., nguyên Vụ trưởng Vụ Quản lý đấu thầu, nhận định đây là “những sai sót hoàn toàn có thể loại trừ nếu doanh nghiệp xây dựng quy trình kiểm soát hồ sơ chặt chẽ trước khi nộp” [9]. ClauseBid bổ sung đúng khâu đó.

*Tính cấp thiết.* Trong hơn hai tháng, mẫu thư bảo lãnh đã được sửa hai lần, bởi Thông tư 134/2026 từ 09/09 và Thông tư 168/2026 từ 14/11 [10] [11]. Luật Đấu thầu mới có hiệu lực từ 01/03/2027. Mẫu đúng ở tháng trước có thể đã lỗi thời với gói phát hành tháng này.

Các bằng chứng trên lấy từ báo chí, khảo sát và số liệu công bố, chưa phải khảo sát độc lập của tác giả.

## 3. Giải pháp hiện có và khoảng trống

*Bảng 3. So sánh theo thông tin công khai đến ngày 24/12/2026*

| Năng lực | Thủ công | Chatbot phổ thông | ThauSo [12] | ClauseBid |
| --- | --- | --- | --- | --- |
| Tìm gói đang mời thầu | Lọc trên Hệ thống | Không | Bộ lọc, cập nhật mỗi 30 phút | Cập nhật hằng ngày, xếp hạng kèm lý do |
| Hỏi đáp hồ sơ | Đọc trực tiếp | Có thể trích dẫn sai | Có, kèm độ tin cậy | Có, trích dẫn khớp bản gốc |
| Rà soát hồ sơ dự thầu | Bằng mắt | Không ổn định | Đối chiếu yêu cầu của gói | Có, gồm đối chiếu từng từ thư bảo lãnh |
| Thực hiện cả quy trình | Tự làm | Theo từng câu hỏi | Theo từng tác vụ | Trợ lý nối các bước và tự kiểm tra |
| Mẫu và luật theo ngày phát hành | Theo kinh nghiệm | Không | Phát hiện căn cứ hết hiệu lực | Có, tự tìm văn bản mới |
| Tách nội dung riêng khỏi mẫu | Không | Không | Chưa công bố | Có, đối chiếu 38 biểu mẫu |
| Công bố độ chính xác | Không | Không | Chưa công bố | Có, kèm chương trình đo |

ThauSo mạnh hơn về dữ liệu gói thầu; DauThau.info mạnh về tra cứu và hỏi đáp pháp luật [13]; Trí Nghĩa hỗ trợ viết hồ sơ [14]. ClauseBid tập trung vào hai việc: chọn đúng gói nên dự và nộp được hồ sơ không bị loại.

*Xu hướng quốc tế.* Trung Quốc đưa gợi ý gói phù hợp và tự đối chiếu hồ sơ trước khi nộp vào định hướng AI toàn quốc [15]. Hàn Quốc chi 1,78 tỷ won cho nền tảng AI giúp cơ quan nhà nước lập hồ sơ mời thầu [16]. Nghiên cứu năm 2026 nhận xét phần lớn công trình vẫn phục vụ bên mua [17]. Tại Croatia và Romania, 44% và 55% doanh nghiệp xem việc chuẩn bị hồ sơ là rào cản hành chính hàng đầu [18]. *Khoảng trống:* bên mời thầu ngày càng được AI hỗ trợ, còn nhà thầu thì chưa. ClauseBid phục vụ nhà thầu.

*Lợi thế khó sao chép.* Nếu bên khác bổ sung tính năng đối chiếu mẫu, ClauseBid vẫn giữ ba điểm: rà soát trước khi ngân hàng phát hành thư, khi còn sửa được; đối chiếu chéo toàn bộ hồ sơ; chuyên biệt cho nhà thầu. Từ năm thứ hai, tài sản chính là cơ sở dữ liệu sai sót thực tế đã ẩn danh, thu thập khi khách hàng đồng ý.

## 4. Giải pháp

### 4.1 Trợ lý thực thi, con người quyết định

![Quy trình vận hành của trợ lý](figures/agent-loop.svg)

*Hình 2. Quy trình vận hành của trợ lý*

Trợ lý nhận tệp hoặc một yêu cầu, lập kế hoạch, gọi công cụ rồi tự kiểm tra: trích dẫn được đọc lại trong tệp gốc, thư bảo lãnh tự soạn phải qua đúng bộ kiểm tra dùng cho thư của ngân hàng. Hồ sơ thay đổi thì các bước liên quan được làm lại. Kết quả là danh sách ngắn những việc cần người quyết định, xếp theo mức gấp.

![Việc cần quyết định](figures/screen-agent-tasks.png) ![Các bước đã làm](figures/screen-agent-steps.png)

*Hình 3. Sau một lần đưa vào ba tệp. Trái: việc cần quyết định. Phải: các bước đã thực hiện (dữ liệu mẫu)*

*Bốn nguyên tắc kiểm soát.* Trợ lý không tự nộp thầu, gửi thư, phê duyệt hay xóa. Mỗi lượt tối đa 14 bước và 90 giây. Mô hình ngôn ngữ chỉ đề xuất trình tự, không tạo thêm công cụ. Chỉ dẫn ẩn trong tài liệu nhằm điều khiển AI bị chặn trước khi đến mô hình. Phiên bản hiện tại chưa nối mô hình điều phối nên trợ lý chạy theo trình tự định sẵn và tự kiểm tra.

### 4.2 Ba bước của một gói thầu

*Bước 1. Lựa chọn gói thầu.* Doanh nghiệp khai năng lực một lần. Tin mời thầu được thu thập hằng ngày từ trang công khai, giữ liên kết nguồn, rồi xếp hạng theo ba căn cứ: hợp đồng tương tự, địa bàn và quy mô. Gói vượt xa năng lực bị hạ thứ hạng; thông tin chưa có được ghi là chưa rõ.

![Tìm gói](figures/screen-find.png)

*Hình 4. Hai gói thật, xếp hạng cho một doanh nghiệp giả định đã hoàn thành hợp đồng 180 tỷ đồng ở Đắk Lắk*

*Bước 2. Phân tích và làm rõ.* Người dùng thấy nội dung riêng của gói, yêu cầu đã đạt hoặc còn thiếu, thay đổi của chủ đầu tư và nội dung nên đề nghị làm rõ trước hạn. Với bộ hồ sơ 171 trang, đọc 34 trang thay vì toàn bộ giảm thời gian từ khoảng 5,7 giờ còn 1,1 giờ; doanh nghiệp dự 20 gói mỗi năm tiết kiệm khoảng 90 giờ (giả định 2 phút mỗi trang, sẽ kiểm chứng khi thử nghiệm).

![Rà soát hồ sơ mời thầu](figures/screen-review.png)

> (1) Vấn đề phát hiện. (2) Trích dẫn kèm số trang. (3) Căn cứ còn hiệu lực vào ngày phát hành. (4) Câu hỏi soạn sẵn. (5) Người dùng quyết định có hỏi hay không. (6) Vị trí trong tài liệu gốc.

*Hình 5. Rà soát điều khoản: hồ sơ viện dẫn mẫu bảo lãnh đã bị sửa (dữ liệu mẫu)*

*Bước 3. Lập giá chào và hồ sơ.* Người dùng nhập giá vốn và tỷ lệ lãi tối thiểu. ClauseBid tính giá sàn, số lãi còn lại ở từng mức giảm và cho biết mức đó thấp hơn giá trúng của bao nhiêu gói tương tự đã công bố. Đây là phép tính kiểm lại được, không phải xác suất trúng thầu; giá vốn không được lưu và không gửi ra ngoài.

![Phương án giá chào](figures/screen-price.png)

*Hình 6. Phương án giá chào cho gói 115,4 tỷ đồng, giá vốn 110 tỷ đồng, lãi tối thiểu 3% (dữ liệu mẫu)*

Hồ sơ dự thầu được rà soát toàn bộ; riêng thư bảo lãnh được đối chiếu từng từ với mẫu còn hiệu lực, gồm cả tên bên mời thầu, tên gói và tên nhà thầu. Mỗi sai sót đi kèm câu chữ đúng và văn bản đề nghị ngân hàng phát hành lại khi còn thời gian. Thông tư 168/2026 chia Mẫu 04A, 04B thành hai phiên bản: hồ sơ theo mẫu 3A, 4A, 5A, 11A, 12A dùng bản bốn cam kết, các mẫu còn lại dùng bản năm cam kết [11]; ClauseBid chọn theo số hiệu mẫu của gói.

![Rà soát hồ sơ dự thầu](figures/screen-bid-check.png)

> (1) Kết luận chung. (2) Hai chữ bị thiếu, đặt trong câu của mẫu. (3) Việc cần làm với ngân hàng. (4) Vị trí trên thư.

*Hình 7. Rà soát thư bảo lãnh, mô phỏng sai sót của gói 90,22 tỷ đồng ở Vĩnh Long (dữ liệu mẫu)*

### 4.3 Vai trò của AI

Quy tắc chỉ nhận ra cách diễn đạt đã biết. Một gói đường ở Bình Định yêu cầu “đối với mỗi loại thiết bị dự kiến huy động, có tối thiểu 50% số lượng thuộc sở hữu của nhà thầu” [21]: quy tắc bỏ sót, mô hình ngôn ngữ phát hiện được. Để chọn phương pháp, tác giả đo các phương án vận hành cục bộ trên 32 câu vi phạm và 32 câu hợp lệ tự biên soạn.

*Bảng 4. Các phương án rà soát điều khoản*

| Phương án | Phát hiện đúng | Phát hiện sai | Nhận xét |
| --- | --- | --- | --- |
| Quy tắc | 17/32 | 0/32 | Nhanh, bỏ sót cách diễn đạt khác |
| Embedding (e5-small) | Xếp đúng 58% | Ngẫu nhiên: 50% | Không phân biệt được cấm và cho phép |
| Mô hình suy diễn (mDeBERTa) | 2/32 | 1/32 | Hầu như không phát hiện |
| Mô hình nhỏ (Qwen3 0.6B, 1.7B) | 19/32, 18/32 | 21/32, 13/32 | Tỷ lệ phát hiện sai quá cao |
| Quy tắc và Qwen3.5 4B | 30/32 | 3/32 | Phương án chọn, tạm thay mô hình VNPT |
| Quy tắc và mô hình VNPT | Chưa đo | Chưa đo | Chờ khóa truy cập, phải vượt Qwen3.5 |

Phương án chọn hỏi mô hình theo từng quy tắc, kèm ví dụ. Sau khi cố định câu lệnh, tác giả biên soạn thêm 32 câu mới để đo phần đóng góp của AI.

*Bảng 5. Kết quả khi có và không có AI*

| Phép thử | Không có AI | Có AI |
| --- | --- | --- |
| 16 câu vi phạm có cách diễn đạt mới | Phát hiện 0 | Phát hiện 15 |
| 7 điều khoản thật đã được báo chí phản ánh | Phát hiện 4 | Phát hiện 7 |
| 16 câu hợp lệ mới | Không phát hiện sai | Phát hiện sai 4 |
| 62 điều khoản thật, chưa ghi nhận vi phạm | Không phát hiện sai | Phát hiện sai 10 |
| Tìm gói, 100 lần thử: gói đúng trong 10 gói đầu | 66 | 66, thứ hạng cải thiện nhẹ |
| Kiểm tra thư bảo lãnh, bảng giá, thời hạn | Đầy đủ | Không sử dụng AI |

AI phát hiện nhiều hơn nhưng cũng sai nhiều hơn, nên kết quả được chia hai mức. Nội dung qua được cổng kiểm chứng mới thành cảnh báo: với mô hình tạm thời còn 3/16 câu và không sai câu nào. Phần còn lại ghi “Chưa chắc” để người dùng đọc lại, vì AI mới đúng 15 trên 19 lần (79%), dưới mục tiêu 85%. AI không được xóa phát hiện của quy tắc.

### 4.4 Kiến trúc và cổng kiểm chứng

![Kiến trúc](figures/architecture.svg)

*Hình 8. Kiến trúc năm lớp. Lớp viền đậm là phần kiểm chứng do ClauseBid phát triển*

Tệp hồ sơ được chuyển thành văn bản kèm số trang, tách thành điều khoản và đối chiếu với luật còn hiệu lực vào ngày phát hành. Dữ liệu cá nhân được che trước khi gửi đến AI; kết quả của AI phải qua lớp kiểm chứng mới đến người dùng. Hằng ngày ClauseBid tìm tin mời thầu và văn bản mới trên Báo Đấu thầu, Cổng văn bản Chính phủ và Công báo; văn bản chỉ được áp dụng sau khi người dùng xác nhận. Hệ thống dùng Python (FastAPI), giao diện web, đóng gói Docker cho VNPT Cloud.

*Bảng 6. Kỹ thuật theo tác vụ*

| Tác vụ | Kỹ thuật | Khi VNPT gián đoạn |
| --- | --- | --- |
| Điều phối | Lập kế hoạch, gọi công cụ, tự kiểm tra; mô hình ngôn ngữ đề xuất trình tự | Theo trình tự định sẵn |
| Tìm gói thầu | VNPT Embedding, BM25, địa bàn và quy mô | multilingual-e5-small cục bộ |
| Đọc tài liệu | PyMuPDF, python-docx, openpyxl; SmartReader cho bản quét và ảnh | Người dùng nhập chữ |
| Tách nội dung riêng | Đối chiếu cụm 6 âm tiết với 38 biểu mẫu | Không ảnh hưởng |
| Hỏi đáp hồ sơ | RAG: BM25 và Embedding tìm đoạn, mô hình ngôn ngữ hoặc SmartBot trả lời; SmartVoice nghe và đọc | Trích nguyên văn |
| Rà soát điều khoản | 8 quy tắc, mô hình ngôn ngữ đề xuất bổ sung | Chỉ áp dụng quy tắc |
| Giấy tờ, bảng giá, giá chào | Đối chiếu từng từ với mẫu; kiểm tra số tiền, thời hạn, tỷ lệ; sửa lỗi số học theo Nghị định 214/2025 | Không ảnh hưởng |

![Cổng kiểm chứng](figures/gate.svg)

*Hình 9. Cổng kiểm chứng. Tầng 1 không dùng AI; tầng 3 cần ba mô hình nên chưa kích hoạt*

*Bảng 7. Tám quy tắc kiểm tra và căn cứ trong Nghị định 214/2025*

| Dấu hiệu trong hồ sơ mời thầu | Căn cứ |
| --- | --- |
| Giới hạn địa bàn của hợp đồng tương tự; thiết bị phải thuộc sở hữu nhà thầu; chứng nhận gắn với địa điểm hoặc hợp đồng đang thực hiện; loại nhà thầu vì từng có hợp đồng bị chấm dứt; yêu cầu xác nhận riêng của hãng hoặc chủ đầu tư | Khoản 2 Điều 26 |
| Nêu nhãn hiệu nhưng thiếu “hoặc tương đương” | Khoản 9 Điều 26 |
| Yêu cầu giấy phép, ủy quyền bán hàng của nhà sản xuất | Khoản 12 Điều 26, trừ hàng hóa đặc thù |
| Tính uy tín tham dự thầu vào điểm kỹ thuật | Khoản 2 Điều 20 |

Năm quy tắc theo khoản 2 chỉ nêu nội dung cần làm rõ, không kết luận chủ đầu tư vi phạm. Tám quy tắc chưa được chuyên gia đấu thầu thẩm định.

*Điểm mới* nằm ở cách kết hợp: trợ lý tự thực thi nhưng phải tự chứng minh, và mỗi gói được xét theo đúng mẫu, đúng luật của ngày phát hành.

## 5. Bằng chứng khả thi

*Bảng 8. Kết quả ngày 25/12/2026, trước khi tích hợp dịch vụ VNPT*

| Nội dung kiểm thử | Kết quả |
| --- | --- |
| Tìm gói, 100 lần thử: gói đúng trong 10 gói đầu | 66; chỉ địa bàn và quy mô: 66; chỉ từ khóa: 41; chỉ AI ngữ nghĩa: 39; ngẫu nhiên: 17 |
| Trích xuất yêu cầu, 7 hồ sơ thật, 845 trang | Đúng 70/71 (bản đầu 24/71), không cảnh báo sai; đọc trong 12 giây trên máy tính xách tay |
| Sai sót thật báo đã nêu, tập độc lập | Phát hiện 64/74 (bản đầu 0/74) |
| Hỏi đáp trên hồ sơ thật | Đúng 22/22; từ chối đúng 28/28 câu ngoài hồ sơ |
| 272 thư bảo lãnh thiếu một từ trọng yếu | 264 cảnh báo, 8 chuyển người xem, không bỏ sót |
| 2.284 thư thiếu một từ bất kỳ | 1.740 cảnh báo, 376 chuyển người xem, 156 ghi chú, 12 không báo (chỉ thiếu “của” hoặc “số”, số hiệu nghị định vẫn đủ) |
| 2.419 thư sai một chữ hoặc dấu trong tên | Cảnh báo cả 2.419 thư |
| 112 thư hợp lệ, diễn đạt khác hoặc đúng tên | Không có cảnh báo sai |
| Khoảng giảm giá, thử lại trên 177 gói | Giá trúng nằm trong khoảng dự báo ở 135 gói |
| Trợ lý trên 7 bộ hồ sơ thật | 6 đến 7 bước, soạn 3 đến 5 tệp, còn 2 đến 7 việc cần quyết định; khoảng 1 giây sau khi đọc xong |
| Tự tìm văn bản mới, giấu 5 văn bản trong 266 | Nhận diện 4, không đề xuất sai |

*Cách đo.* Mỗi lần thử tìm gói chỉ cho hệ thống biết những gói nhà thầu đã dự trước đó, rồi xếp 60 gói công bố gần thời điểm ấy; thử khoảng giảm giá cũng chỉ dùng kết quả công bố trước đó; AI nâng hạng nghịch đảo trung bình từ 0,37 lên 0,41. Quy tắc được xây dựng từ 91 sai sót trong 14 bài báo, rồi mới đo trên 74 sai sót từ 12 bài khác.

*Đã có:* quy trình hoàn chỉnh từ tìm gói đến rà soát hồ sơ trên giao diện web, 377 bài kiểm thử tự động đều đạt. *Chưa có:* kết quả với dịch vụ VNPT thật (phần kết nối đã viết, mới thử với máy chủ mô phỏng), số đo trên bản quét và chữ viết tay, thử nghiệm với chuyên viên đấu thầu.

*Giới hạn.* Bảy bộ hồ sơ thật đã dùng trong phát triển nên hồ sơ mới có thể cho kết quả thấp hơn. Thư bảo lãnh thử nghiệm được tạo từ biểu mẫu, chưa phải thư do ngân hàng phát hành. Câu kiểm thử điều khoản do tác giả biên soạn, cỡ mẫu nhỏ: 15/16 có khoảng tin cậy 95% từ 72 đến 99%.

## 6. Mục tiêu MVP và kế hoạch

Quy trình chính cho vòng 2: tìm gói phù hợp, đọc yêu cầu, rà soát thư bảo lãnh trước khi nộp, do trợ lý nối thành một lần thao tác. Quy trình này đã chạy được; vòng 2 tập trung tích hợp dịch vụ VNPT, đo lại và thử nghiệm với chuyên viên đấu thầu.

*Bảng 9. Mục tiêu khi nộp MVP ngày 02/01/2027*

| Chỉ số | Hiện tại | Mục tiêu | Phương pháp đo |
| --- | --- | --- | --- |
| Gói đúng trong 10 gói đầu | 66/100, tương đương chỉ dùng địa bàn và quy mô | Vượt mức cơ sở có ý nghĩa thống kê | Từ 300 lần thử, cùng bộ dữ liệu |
| Vi phạm được phát hiện | 0/16 với quy tắc, 15/16 với mô hình tạm thời | Từ 80% với mô hình VNPT, phát hiện sai dưới 10% | 60 điều khoản mới, có và không có mô hình |
| Độ chính xác của cảnh báo | 17/17 câu với quy tắc | Từ 85%, gồm cả quy tắc và AI | Cùng 60 điều khoản |
| Yêu cầu trích xuất đúng | 70/71, trên tập phát triển | Từ 90% | 3 bộ hồ sơ độc lập |
| Thời gian rà soát mỗi bộ | Chưa đo | Giảm từ 30% | 3 đến 5 chuyên viên đấu thầu |

*Phạm vi.* Bắt buộc: trợ lý điều phối, xếp hạng gói, trích xuất yêu cầu, rà soát điều khoản có AI, rà soát thư bảo lãnh, trích dẫn mở được. Mở rộng: phương án giá chào, hỏi đáp bằng giọng nói, kế hoạch nhiều gói, tra cứu đối thủ. Ngoài phạm vi: nộp thầu thay, xác thực chữ ký và con dấu, thay thế tư vấn pháp lý.

![Kế hoạch](figures/plan.svg)

*Hình 10. Kế hoạch từ sau khi nộp đề xuất đến hạn nộp MVP*

*Mốc quyết định 30/12.* Mô hình VNPT được dùng để cảnh báo nếu phát hiện vượt quy tắc trên 60 điều khoản mới và đạt độ chính xác từ 85%. Nếu không, mô hình chỉ gợi ý đoạn cần đọc. Từ 03/01 đến 07/01/2027: hoàn thiện theo phản hồi, diễn tập trình bày, chuẩn bị phương án ngoại tuyến.

## 7. Thị trường và lộ trình triển khai

*Bảng 10. Quy mô thị trường*

| Phân khúc | Cơ sở ước tính | Quy mô |
| --- | --- | --- |
| Toàn thị trường | Tổng số nhà thầu theo nguồn công khai [19] | Khoảng 225.000 nhà thầu |
| Nhóm phục vụ ban đầu | Giả định 10% dự thầu thường xuyên | 22.500 nhà thầu |
| Mục tiêu cuối năm đầu | Khoảng 1,3% nhóm phục vụ ban đầu | 300 đơn vị sử dụng |

*Nhu cầu rà soát.* Năm 2025 có khoảng 163.300 gói không phải chỉ định thầu [3]. Áp dụng tỷ lệ gói có một, hai và từ ba nhà thầu (51,56%, 20,91%, 27,53%), số hồ sơ dự thầu ít nhất là 163.300 × (0,5156 × 1 + 0,2091 × 2 + 0,2753 × 3) ≈ 287.000. Mỗi hồ sơ đều cần được rà soát trước khi nộp.

*Bảng 11. Lộ trình đưa sản phẩm vào sử dụng*

| Giai đoạn | Nội dung |
| --- | --- |
| 1. Hoàn thiện MVP | Tích hợp dịch vụ VNPT, đo lại độ chính xác và chi phí gọi AI mỗi hồ sơ |
| 2. Thử nghiệm | Triển khai với doanh nghiệp, đo thời gian và sai sót phát hiện được |
| 3. Cải tiến | Hoàn thiện theo phản hồi; tách dữ liệu từng khách hàng và mã hóa |
| 4. Mở rộng | Cung cấp rộng rãi; lập kế hoạch kinh doanh từ số liệu thử nghiệm |

*Mười đơn vị thử nghiệm đầu tiên.* Trong dữ liệu có 76 nhà thầu dự từ hai gói trở lên, phần lớn làm xây lắp. ClauseBid đề nghị rà soát thử một thư bảo lãnh thực tế cho nhóm này; mục tiêu trong 60 ngày là 10 đơn vị thử nghiệm, 3 đơn vị tiếp tục sử dụng.

*Kênh phát triển.* Tích hợp với chữ ký số, hóa đơn điện tử qua VNPT tỉnh, thành phố vì cùng nhóm khách hàng; hiệp hội nhà thầu; bài phân tích sai sót hồ sơ hằng tuần.

## 8. Dữ liệu, rủi ro và pháp lý

*Bảng 12. Dữ liệu và quyền sử dụng*

| Dữ liệu | Nguồn | Quyền và cách xử lý |
| --- | --- | --- |
| Gói đang mời thầu | Báo Đấu thầu, cập nhật hằng ngày; hoặc người dùng nhập | Chỉ truy cập trang cho phép đọc tự động, chỉ lưu dữ kiện và liên kết. Không lấy tự động từ Hệ thống mạng đấu thầu quốc gia vì có captcha; kết nối trực tiếp cần cơ quan quản lý hoặc VNPT hỗ trợ |
| Hồ sơ mời thầu, kết quả thầu | 7 bộ hồ sơ công khai; 292 gói có kết quả từ báo chí | Lưu liên kết nguồn cho từng mục |
| Văn bản pháp luật | 16 văn bản, 5 văn bản có toàn văn; văn bản mới từ Cổng văn bản Chính phủ, Công báo | Văn bản công khai của Nhà nước |
| Hồ sơ doanh nghiệp | Người dùng tải lên | Lưu trên hạ tầng của khách hàng, xóa được, có nhật ký. MVP phục vụ một doanh nghiệp mỗi bản cài và chưa mã hóa tệp; bản dùng chung phải tách dữ liệu và mã hóa trước khi cung cấp rộng rãi |

*Bảng 13. Rủi ro chính và biện pháp*

| Rủi ro | Mức | Biện pháp giảm thiểu | Phương án dự phòng |
| --- | --- | --- | --- |
| AI tạo thông tin hoặc trích dẫn sai | Cao | Trích dẫn và số liệu phải khớp nguyên văn | Loại kết luận, chỉ hiển thị đoạn gốc |
| Tài liệu chứa chỉ dẫn điều khiển AI | Vừa | Chặn trước khi gửi; mô hình không có quyền nộp, gửi, xóa | Chỉ áp dụng quy tắc với tệp đó |
| Bỏ sót sai sót, khách hàng bị loại | Cao | Lưu vết tệp, mẫu, thời điểm, kết quả và phần chưa kiểm tra | Tái hiện, bổ sung kiểm thử, báo khách hàng |
| Rò rỉ dữ liệu cá nhân | Vừa | Che họ tên, số định danh, điện thoại, tài khoản trước khi gửi AI | Vận hành hoàn toàn cục bộ |
| Quy định thay đổi hoặc diễn giải sai | Cao | Quy tắc gắn ngày hiệu lực, tự khóa khi luật đổi; mời chuyên gia thẩm định | Chuyển người xem đến khi cập nhật |
| Người dùng phụ thuộc vào kết quả | Vừa | Không kết luận “hợp lệ”; chữ ký, con dấu do người dùng xác nhận | Bắt buộc xác nhận trước khi xuất |
| Tuân thủ Luật Trí tuệ nhân tạo 134/2025 [20] | Vừa | Thông báo việc sử dụng AI (khoản 1 Điều 11), cung cấp bằng chứng, người dùng quyết định | Tắt mô hình, chỉ áp dụng quy tắc |
| Thiếu dữ liệu gói thầu mới | Cao | Cập nhật hằng ngày, nhập bảng; công bố phạm vi dữ liệu | Hợp tác khai thác dữ liệu chính thức |

Dữ liệu cá nhân được xử lý theo Luật 91/2025 và Nghị định 356/2025. Trang quét gửi đến SmartReader ở dạng ảnh nên chưa che được dữ liệu cá nhân; giao diện có thông báo rõ. PyMuPDF theo giấy phép AGPL: bản thương mại cần mua giấy phép hoặc thay thế. ClauseBid chỉ đưa khuyến nghị; người dùng quyết định và chịu trách nhiệm nộp hồ sơ.

## Tài liệu tham khảo

1. [Gói thầu 115 tỷ tại Ban QLDA ĐTXD xã Diên Sanh, Quảng Trị](https://baodauthau.vn/goi-thau-115-ty-tai-ban-qlda-dtxd-xa-dien-sanh-quang-tri-bao-lanh-sai-mot-ly-truot-ca-goi-thau-post211385.html). Báo Đấu thầu.
2. [“Sảy chân” vì bảo lãnh dự thầu: lỗi nhỏ, hậu quả lớn](https://baodauthau.vn/say-chan-vi-bao-lanh-du-thau-loi-nho-hau-qua-lon-post190853.html). Báo Đấu thầu.
3. [Quản lý nhà nước về đấu thầu qua mạng: thách thức và cơ hội](https://www.quanlynhanuoc.vn/2026/12/01/quan-ly-nha-nuoc-ve-dau-thau-qua-mang-thach-thuc-va-co-hoi-trong-boi-canh-chinh-quyen-dia-phuong-hai-cap-tai-viet-nam/). Tạp chí Quản lý nhà nước, 01/12/2026.
4. [Hoàn thiện khung pháp lý để doanh nghiệp tham gia đấu thầu công tại địa phương](https://baochinhphu.vn/hoan-thien-khung-phap-ly-de-dn-tham-gia-dau-thau-cong-tai-dia-phuong-102220616114721406.htm). Khảo sát của VCCI và UNDP, Báo Chính phủ, 16/06/2022.
5. [Hồ sơ mời thầu điện tử gói bản quyền phần mềm](https://www.vista.gov.vn/vn-uploads/dau-thau/2025_07/e-hsmt-ban-quyen-pm.pdf). vista.gov.vn, 07/2025.
6. [Bị loại vì mắc lỗi sơ đẳng, tính chuyên nghiệp của nhà thầu ở đâu](https://baodauthau.vn/bi-loai-vi-mac-loi-so-dang-tinh-chuyen-nghiep-cua-nha-thau-o-dau-post202856.html). Báo Đấu thầu.
7. [Nhà thầu bị loại vì thiếu sót của ngân hàng bảo lãnh, Quốc lộ 2D, Phú Thọ](https://baodauthau.vn/goi-thau-sua-chua-tuyen-quoc-lo-2d-tai-phu-tho-nha-thau-bi-loai-vi-thieu-sot-cua-ngan-hang-bao-lanh-post177638.html). Báo Đấu thầu.
8. [Muôn kiểu trượt thầu vì... sơ suất](https://baodauthau.vn/muon-kieu-truot-thau-vi-so-suat-post183097.html). Báo Đấu thầu.
9. [Tối ưu hoá cơ hội trúng thầu: bắt đúng “bệnh”, chọn đúng chiến lược](https://baodauthau.vn/toi-uu-hoa-co-hoi-trung-thau-bat-dung-benh-chon-dung-chien-luoc-post203303.html). Phỏng vấn TS. N.V.H., Báo Đấu thầu.
10. [Thông tư 134/2026/TT-BTC: một số gói thầu chưa cập nhật quy định mới](https://baodauthau.vn/thong-tu-1342026tt-btc-mot-so-goi-thau-chua-cap-nhat-quy-dinh-moi-post209324.html). Báo Đấu thầu.
11. [Thông tư 168/2026/TT-BTC, khoản 5 Điều 7](https://congbao.chinhphu.vn/van-ban/thong-tu-so-168-2026-tt-btc-472042.htm). Công báo điện tử Chính phủ.
12. [ThauSo, trang chủ](https://thauso.vn/). Đọc ngày 24/12/2026.
13. [DauThau.info ra mắt AI tư vấn đấu thầu phiên bản mới](https://dauthau.asia/news/savefile/tin-tuc/dauthau-info-hop-tac-luatvietnam-vn-ra-mat-ai-tu-van-dau-thau-phien-ban-moi-1696.html). DauThau.info, mới đọc qua phần tóm tắt.
14. [Ứng dụng AI trong phân tích và viết hồ sơ dự thầu](https://tringhiatech.vn/vi/cau-chuyen-chuyen-doi-so/ung-dung-ai-trong-phan-tich-va-viet-ho-so-du-thau-sr85). Trí Nghĩa.
15. [Ý kiến thực hiện về đẩy nhanh ứng dụng AI trong đấu thầu, văn bản 195 năm 2026](https://www.gov.cn/zhengce/zhengceku/202602/content_7058164.htm). Ủy ban Cải cách và Phát triển Quốc gia Trung Quốc, tiếng Trung.
16. [Hàn Quốc xây nền tảng AI quản lý mua sắm phần mềm công](https://www.ddaily.co.kr/page/view/2026052614231514644). Digital Daily, 26/05/2026, tiếng Hàn.
17. [Trợ lý AI sàng lọc gói thầu cho nhà thầu tại Colombia](https://ceur-ws.org/Vol-4290/icaiw_waai_3.pdf). CEUR Workshop Proceedings 4290, 2026.
18. [Khảo sát doanh nghiệp về mua sắm công tại Croatia, Ba Lan, Romania](https://blogs.worldbank.org/en/governance/firm-level-surveys-can-inform-reform-efforts-promote-more-sme-participation-public). Ngân hàng Thế giới, khảo sát tháng 5 đến 6/2021.
19. [Nhà thầu là công ty niêm yết trên sàn chứng khoán](https://dauthau.asia/news/tin-tuc/nha-thau-la-cong-ty-niem-yet-tren-san-chung-khoan-1842.html). DauThau.info, mới đọc qua phần tóm tắt.
20. [Luật Trí tuệ nhân tạo số 134/2025/QH15](https://congbao.chinhphu.vn/van-ban/luat-so-134-2025-qh15-468694.htm). Công báo điện tử Chính phủ.
21. [Gói thầu đường liên huyện Phù Mỹ: hợp đồng tương tự giới hạn nhà thầu?](https://baodauthau.vn/goi-thau-duong-lien-huyen-phu-my-binh-dinh-hop-dong-tuong-tu-gioi-han-nha-thau-post165475.html) Báo Đấu thầu.
