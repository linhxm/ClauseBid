# ClauseBid

*Trợ lý AI giúp doanh nghiệp tìm đúng gói thầu và không bị loại vì sai sót hồ sơ*

| Thông tin | Nội dung |
| --- | --- |
| Cuộc thi | VNPT AI Hackathon, Track 1, đề 06 |
| Tác giả | Nguyễn Văn Linh, Nguyễn Minh Nhật |
| Liên hệ | nguyenvanlinh1710.it@gmail.com, minhnhat178.ai@gmail.com |

## 1. Tổng quan

Tại Quảng Trị, một nhà thầu chào thấp hơn giá trúng 11,8 tỷ đồng ở gói 115 tỷ đồng nhưng vẫn bị loại, vì số tiền trong thư bảo lãnh ghi bằng số và bằng chữ không khớp [1]. Tại Vĩnh Long, một liên danh bị loại khỏi gói 90,22 tỷ đồng vì thư bảo lãnh thiếu hai chữ “hoặc không” [2]. Cả hai dừng lại vì một dòng chữ, không phải vì giá.

ClauseBid là trợ lý AI đi cùng doanh nghiệp dự thầu qua bốn bước: tìm gói hợp năng lực, hiểu yêu cầu của gói, chuẩn bị giá chào và hồ sơ, kiểm hồ sơ trước khi nộp. AI đề xuất, phần kiểm chứng đối chiếu với tài liệu gốc, còn người dùng quyết định.

Điểm khác biệt nằm ở bước cuối. ClauseBid chấm thử hồ sơ theo đúng bốn vòng của tổ chuyên gia, rồi thử lại bộ kiểm của mình trên chính thư bảo lãnh vừa tải lên. Vì vậy câu “không phát hiện lỗi” luôn đi kèm một con số đo được.

Quy trình này đã chạy trọn vẹn trên giao diện web. Vòng 2 tích hợp dịch vụ VNPT AI, với ba mục tiêu: phát hiện từ 80% vi phạm, độ chính xác của cảnh báo từ 85%, thời gian rà soát giảm từ 30%.

![Sáu tính năng chính](figures/highlights.svg)

*Hình 1. Sáu tính năng chính, theo trình tự của một gói thầu. Thanh ở ô đầu chỉ minh họa thứ tự xếp hạng; các số khác lấy từ sản phẩm*

Bốn kết quả chính, đo trước khi tích hợp dịch vụ VNPT; mô hình ngôn ngữ tạm thời là mô hình mở vận hành cục bộ:

<!-- kpi -->
| Số | Ý nghĩa | Số | Ý nghĩa |
| --- | --- | --- | --- |
| 15/16 | câu vi phạm viết theo cách mới được AI phát hiện, chỉ dùng quy tắc là 0/16; đổi lại AI báo sai 4/16 câu hợp lệ. Bộ câu tự biên soạn | 70/71 | yêu cầu được trích xuất đúng từ 7 bộ hồ sơ thật, 845 trang. Các bộ này đã dùng khi phát triển, chưa phải kiểm thử độc lập |
| 64/74 | sai sót thật do Báo Đấu thầu nêu được phát hiện, trên tập giữ riêng, không dùng khi xây dựng quy tắc | 1.671 | lỗi cài vào 16 thư bảo lãnh mẫu đều được nêu ra: 1.622 cảnh báo tự động, 49 chuyển người xem |

## 2. Vấn đề và bối cảnh

Đề 06 hỏi cách giúp doanh nghiệp tiếp cận nhiều cơ hội đấu thầu hơn mà không tăng tương ứng nguồn lực. Nhà thầu đang vướng ở bốn chỗ, đều có số liệu công khai.

*Bảng 1. Bốn điểm nghẽn và bằng chứng*

| Điểm nghẽn | Bằng chứng |
| --- | --- |
| Khó tìm gói phù hợp | 548.789 gói được đăng tải năm 2025, vượt khả năng sàng lọc thủ công; 51,56% số gói có kết quả chỉ có một nhà thầu dự [3] |
| Hồ sơ dài, thời gian ngắn | Thời gian chuẩn bị quá ngắn thuộc nhóm khó khăn doanh nghiệp gặp nhiều nhất [4]. Một bộ hồ sơ thật dài 171 trang, chỉ 34 trang là nội dung riêng của gói [5] |
| Thiếu năng lực khi đi một mình | 204 trong 292 gói có kết quả mà ClauseBid thu thập từ báo chí do liên danh trúng (mẫu nghiêng về gói lớn) |
| Bị loại vì giấy tờ | Bảo đảm dự thầu sai là nhóm lỗi phổ biến nhất theo Báo Đấu thầu [6]; thư bảo lãnh sai không được bổ sung sau khi đóng thầu |

Hai vụ ở phần Tổng quan không phải cá biệt. Phụ lục A có thêm hai vụ ở Phú Thọ và Quảng Ninh; cả bốn gói cộng lại khoảng 326 tỷ đồng. TS. N.V.H., nguyên Vụ trưởng Vụ Quản lý đấu thầu, gọi đây là “những sai sót hoàn toàn có thể loại trừ nếu doanh nghiệp xây dựng quy trình kiểm soát hồ sơ chặt chẽ trước khi nộp” [9]. ClauseBid bổ sung đúng khâu đó.

*Tính cấp thiết.* Trong hơn hai tháng, mẫu thư bảo lãnh đã được sửa hai lần, từ 09/09 và từ 14/11/2026 [10] [11]. Luật Đấu thầu mới có hiệu lực từ 01/03/2027. Mẫu đúng ở tháng trước có thể đã lỗi thời với gói phát hành tháng này, trong khi ngân hàng đôi khi vẫn dùng mẫu chung hoặc mẫu cũ [2].

Các bằng chứng trên lấy từ báo chí, khảo sát và số liệu công bố, chưa phải khảo sát độc lập của tác giả.

## 3. Giải pháp hiện có và khoảng trống

*Bảng 2. So sánh sáu năng lực chính, theo thông tin công khai đến ngày 26/12/2026*

| Năng lực | Chatbot phổ thông | ThauSo [12] | ClauseBid | Bằng chứng |
| --- | --- | --- | --- | --- |
| Tìm gói đang mời thầu | Không | Bộ lọc, cập nhật mỗi 30 phút | Cập nhật hằng ngày, xếp hạng kèm lý do | Hình 4 |
| Đối chiếu từng từ thư bảo lãnh | Không ổn định | Chưa thấy công bố | Theo mẫu còn hiệu lực | Hình 7, Bảng 7 |
| Chấm thử theo vòng, chỉ rõ lỗi còn sửa được | Không | Chưa thấy công bố | Kèm điều luật cho từng lỗi | Hình 8 |
| Gợi ý đơn vị liên danh | Không | Chưa thấy công bố | Từ kết quả thầu công khai | Hình 9, Bảng 17 |
| Tự thử trên hồ sơ của người dùng | Không | Chưa thấy công bố | Mỗi thư bảo lãnh một kết quả | Hình 9, Bảng 7 |
| Công bố độ chính xác | Không | Chưa thấy công bố | Kèm chương trình đo | Bảng 7 |

“Chưa thấy công bố” nghĩa là tác giả không tìm thấy trên trang công khai của sản phẩm, không phải khẳng định sản phẩm không có. Cột chatbot là nhận định của tác giả, chưa đo. ThauSo mạnh hơn về dữ liệu gói thầu; DauThau.info mạnh về tra cứu và hỏi đáp pháp luật [13]; Trí Nghĩa hỗ trợ viết hồ sơ [14]. Trong bảng so sánh đầy đủ ở Phụ lục A, sáu trên mười một năng lực của ClauseBid chưa thấy công bố ở sản phẩm so sánh.

*Khoảng trống.* AI trong đấu thầu đang phục vụ bên mua nhiều hơn: Hàn Quốc chi 1,78 tỷ won cho nền tảng giúp cơ quan nhà nước lập hồ sơ mời thầu [16], và một nghiên cứu năm 2026 nhận xét phần lớn công trình vẫn đứng về phía bên mua [17]. Nhu cầu của nhà thầu thì rõ: Trung Quốc đã đưa gợi ý gói phù hợp và tự đối chiếu hồ sơ vào định hướng quốc gia [15]; tại Croatia và Romania, 44% và 55% doanh nghiệp xem việc chuẩn bị hồ sơ là rào cản hành chính hàng đầu [18].

*Lợi thế khó sao chép.* Nếu bên khác bổ sung tính năng đối chiếu mẫu, ClauseBid vẫn giữ ba điểm. Thứ nhất, rà soát trước khi ngân hàng phát hành thư, khi còn sửa được. Thứ hai, chấm thử toàn bộ hồ sơ theo luật của ngày phát hành. Thứ ba, tự chứng minh độ tin cậy trên từng hồ sơ.

## 4. Giải pháp

### 4.1 Trợ lý thực thi, con người quyết định

![Quy trình vận hành của trợ lý](figures/agent-loop.svg)

*Hình 2. Quy trình vận hành của trợ lý*

Người dùng đưa tệp vào hoặc gõ một yêu cầu. Trợ lý lập kế hoạch, gọi công cụ, tự kiểm tra rồi trả về danh sách ngắn những việc cần người quyết định, xếp theo mức gấp. Hồ sơ thay đổi thì các bước liên quan được làm lại. Với ba tệp mẫu, trợ lý làm 11 bước trong 5,2 giây, soạn 5 tệp và để lại 7 việc cần quyết định.

![Việc cần quyết định](figures/screen-agent-tasks.png) ![Các bước đã làm](figures/screen-agent-steps.png)

*Hình 3. Sau một lần đưa vào ba tệp. Trái: ba việc đầu cần quyết định. Phải: 11 bước đã thực hiện (dữ liệu mẫu)*

*Giới hạn quyền.* Trợ lý không tự nộp thầu, gửi thư, phê duyệt hay xóa. Mỗi lượt tối đa 24 bước và 90 giây. Mô hình ngôn ngữ chỉ đề xuất trình tự, không tạo thêm công cụ. Phiên bản hiện tại chưa nối mô hình điều phối nên trợ lý chạy theo trình tự định sẵn và tự kiểm tra.

### 4.2 Bốn bước của một gói thầu

*Bước 1. Tìm gói phù hợp.* Mỗi ngày doanh nghiệp nhận danh sách gói đáng xem trước, kèm lý do. Năng lực chỉ khai một lần; tin mời thầu được thu thập từ trang công khai, giữ liên kết nguồn, rồi xếp hạng theo hợp đồng tương tự, địa bàn và quy mô. Gói vượt xa năng lực bị hạ thứ hạng; thông tin chưa có được ghi là chưa rõ.

![Tìm gói](figures/screen-find.png)

*Hình 4. Hai gói thật, xếp hạng cho một doanh nghiệp giả định đã hoàn thành hợp đồng 180 tỷ đồng ở Đắk Lắk*

*Bước 2. Hiểu yêu cầu và làm rõ.* Người dùng thấy ngay nội dung riêng của gói, yêu cầu đã đạt hoặc còn thiếu, thay đổi của chủ đầu tư và câu hỏi soạn sẵn để đề nghị làm rõ trước hạn. Với bộ hồ sơ 171 trang, đọc 34 trang thay vì toàn bộ giảm thời gian từ khoảng 5,7 giờ còn 1,1 giờ (giả định 2 phút mỗi trang, sẽ kiểm chứng khi thử nghiệm).

![Rà soát hồ sơ mời thầu](figures/screen-review.png)

> (1) Vấn đề phát hiện. (2) Trích dẫn kèm số trang. (3) Căn cứ còn hiệu lực vào ngày phát hành. (4) Câu hỏi soạn sẵn. (5) Người dùng quyết định có hỏi hay không. (6) Vị trí trong tài liệu gốc.

*Hình 5. Rà soát điều khoản: hồ sơ viện dẫn mẫu bảo lãnh đã bị sửa (dữ liệu mẫu)*

Khi công ty thiếu hợp đồng tương tự hoặc doanh thu, ClauseBid gợi ý đơn vị để hỏi liên danh: tìm trong kết quả thầu đã công bố những đơn vị từng trúng gói cùng lĩnh vực, đủ cỡ, kèm liên kết nguồn và ba điều cần hỏi rõ trước khi chọn (Hình 9, trái). Gói chỉ thiếu một hợp đồng tương tự vì vậy vẫn có cơ hội tham gia.

*Bước 3. Chuẩn bị giá chào và hồ sơ.* Người dùng nhập giá vốn và tỷ lệ lãi tối thiểu, ClauseBid tính giá sàn, số lãi còn lại ở từng mức giảm và so với giá trúng của các gói tương tự đã công bố. Đây là phép tính kiểm lại được, không phải xác suất trúng thầu; giá vốn không được lưu và không gửi ra ngoài.

![Phương án giá chào](figures/screen-price.png)

*Hình 6. Phương án giá chào cho gói 115,4 tỷ đồng, giá vốn 110 tỷ đồng, lãi tối thiểu 3% (dữ liệu mẫu)*

Thư bảo lãnh được đối chiếu từng từ với mẫu còn hiệu lực, gồm cả tên bên mời thầu, tên gói và tên nhà thầu. Mỗi sai sót đi kèm câu chữ đúng và văn bản đề nghị ngân hàng phát hành lại khi còn thời gian. ClauseBid tự chọn đúng phiên bản mẫu theo số hiệu của gói (Phụ lục C).

![Rà soát hồ sơ dự thầu](figures/screen-bid-check.png)

> (1) Kết luận chung. (2) Hai chữ bị thiếu, đặt trong câu của mẫu. (3) Việc cần làm với ngân hàng. (4) Vị trí trên thư.

*Hình 7. Rà soát thư bảo lãnh, mô phỏng sai sót của gói 90,22 tỷ đồng ở Vĩnh Long (dữ liệu mẫu)*

*Bước 4. Kiểm trước khi nộp.* Người dùng biết hồ sơ sẽ dừng ở vòng nào và lỗi nào phải sửa trước giờ đóng thầu. ClauseBid chấm thử theo trình tự của Điều 32 Nghị định 214/2025 [21]: hợp lệ, năng lực, kỹ thuật, tài chính. Sau khi đóng thầu, luật cho thay nhân sự, thiết bị và hiệu chỉnh lỗi số học, nhưng không cho sửa thư bảo lãnh; mỗi lỗi vì vậy được ghi rõ còn sửa được hay không, kèm điều luật. Riêng vòng kỹ thuật hiện chỉ liệt kê điều kiện để người xem.

![Chấm thử](figures/screen-panel.png)

> (1) Kết luận chung: hồ sơ dừng ở vòng nào. (2) Bốn vòng xét; các vòng sau vẫn được chấm trước. (3) Lỗi chỉ sửa được trước khi đóng thầu. (4) Lỗi được thay sau khi đóng thầu, nếu có hợp đồng khác.

*Hình 8. Chấm thử theo bốn vòng của tổ chuyên gia (dữ liệu mẫu)*

Sau cùng, bộ kiểm được thử trên chính thư bảo lãnh vừa tải lên, mất khoảng 2 đến 3 giây (Hình 9, phải). Cách làm được trình bày ở mục 5.1.

![Gợi ý đơn vị liên danh](figures/screen-partner.png) ![Tự thử bộ kiểm](figures/screen-selftest.png)

*Hình 9. Trái: hai trong năm đơn vị được gợi ý, lấy từ kết quả thầu thật, tên đã được thay. Phải: tự thử trên thư bảo lãnh mẫu*

## 5. Điểm mới và vai trò của AI

### 5.1 Bộ kiểm phải tự chứng minh trên từng hồ sơ

Nhiều công cụ AI trả lời kèm một mức tin cậy do chính mô hình đưa ra; con số đó không cho biết công cụ có thể đã bỏ sót điều gì. ClauseBid đo thẳng khả năng bỏ sót. Với mỗi thư bảo lãnh tải lên, hệ thống tạo tối đa 160 bản sao, cài vào mỗi bản một lỗi như bỏ một chữ, đổi một con số, sai một dấu trong tên, rồi đếm số lỗi được nêu ra. Ý tưởng lấy từ kiểm thử đột biến trong phần mềm.

*Bảng 3. Bốn điểm mới và bằng chứng*

| Điểm mới | Cách làm phổ biến | ClauseBid | Bằng chứng |
| --- | --- | --- | --- |
| Tự thử trên hồ sơ của người dùng | Một tỷ lệ chung cho mọi hồ sơ | Một kết quả đo riêng cho từng thư | 1.671 lỗi trên 16 thư mẫu đều được nêu ra: 1.622 cảnh báo tự động, 49 chuyển người xem |
| Chấm thử theo vòng | Danh sách lỗi xếp ngang nhau | Hồ sơ dừng ở vòng nào, lỗi nào còn sửa được theo luật | Mỗi điểm trừ có trích dẫn và điều luật |
| Gợi ý liên danh từ dữ liệu | Tra tên từng nhà thầu | Bắt đầu từ năng lực còn thiếu của công ty | 15,8% đơn vị được gợi ý trúng tiếp gói đủ cỡ, chọn ngẫu nhiên 7,3% |
| Trợ lý tự kiểm | Mô hình tự đánh giá câu trả lời của mình | Đọc lại trích dẫn trong tệp gốc; văn bản tự soạn phải qua cùng bộ kiểm | Hồ sơ đổi thì tự làm lại bước liên quan |

### 5.2 Dịch vụ VNPT AI trong luồng xử lý

*Bảng 4. Năm dịch vụ VNPT AI*

| Dịch vụ | Việc trong ClauseBid | Vì sao cần | Cách đo ở vòng 2 |
| --- | --- | --- | --- |
| Mô hình ngôn ngữ | Tìm điều khoản hạn chế viết theo cách mới, xếp trình tự cho trợ lý, trả lời câu hỏi; vòng 2 thêm đọc đề xuất kỹ thuật | Chỉ dùng quy tắc phát hiện 0/16 câu viết theo cách mới | 60 điều khoản mới, có và không có mô hình |
| Embedding | Xếp hạng gói, tìm đoạn để trả lời | Cùng một loại việc nhưng tên gói viết khác nhau | Từ 300 lần thử, so với mô hình cục bộ |
| SmartReader | Đọc thư bảo lãnh, bảng giá ở dạng quét hoặc ảnh chụp | Thư bảo lãnh thường ở dạng quét; đọc sai một chữ là sai kết luận | So từng chữ với bản gốc trên cùng bộ thư |
| SmartVoice | Hỏi hồ sơ bằng giọng nói, nghe câu trả lời | Dùng được khi đang ở công trường | Tỷ lệ nghe đúng số tiền, ngày, tên gói |
| SmartBot | Trả lời câu hỏi về hồ sơ, thay cho mô hình ngôn ngữ khi cần | Thêm một kênh hỏi đáp, vẫn qua bước kiểm trích dẫn | Bộ 50 câu hỏi hiện có |

*Mức độ sẵn sàng.* Phần kết nối năm dịch vụ đã viết theo tài liệu công bố và đã thử với máy chủ mô phỏng. Dịch vụ thật chưa được gọi vì khóa truy cập được cấp ở vòng 2, nên đề xuất này chưa có số đo với VNPT AI. Mỗi dịch vụ đều có phương án thay thế để quy trình không dừng khi mất kết nối.

### 5.3 Đóng góp của AI đo được

Quy tắc chỉ nhận ra cách viết đã biết. Một gói đường ở Bình Định yêu cầu “đối với mỗi loại thiết bị dự kiến huy động, có tối thiểu 50% số lượng thuộc sở hữu của nhà thầu” [20]: quy tắc bỏ sót, mô hình ngôn ngữ phát hiện được. Tác giả đã so năm phương án chạy cục bộ và chọn kết hợp quy tắc với mô hình Qwen3.5 4B, phát hiện đúng 30/32 câu và sai 3/32 (Phụ lục B). Sau khi cố định câu lệnh, 32 câu mới được biên soạn để đo riêng phần đóng góp của AI.

*Bảng 5. Kết quả khi có và không có AI*

| Phép thử | Không có AI | Có AI |
| --- | --- | --- |
| 16 câu vi phạm viết theo cách mới | Phát hiện 0 | Phát hiện 15 |
| 16 câu hợp lệ mới | Không phát hiện sai | Phát hiện sai 4 |
| 7 điều khoản thật đã được báo chí phản ánh | Phát hiện 4 | Phát hiện 7 |
| 62 điều khoản thật, chưa ghi nhận vi phạm | Không phát hiện sai | Phát hiện sai 10 |
| Kiểm tra thư bảo lãnh, bảng giá, thời hạn | Đầy đủ | Không sử dụng AI |

AI phát hiện nhiều hơn nhưng cũng sai nhiều hơn, nên kết quả được chia hai mức. Chỉ nội dung qua được cổng kiểm chứng mới thành cảnh báo: với mô hình tạm thời là 3/16 câu vi phạm và không câu hợp lệ nào. Phần còn lại ghi “Chưa chắc” để người dùng đọc lại, vì AI mới đúng 15 trên 19 lần (79%), dưới mục tiêu 85%. AI không được xóa phát hiện của quy tắc.

## 6. Kiến trúc và cổng kiểm chứng

![Kiến trúc](figures/architecture.svg)

*Hình 10. Kiến trúc năm lớp. Lớp viền đậm là phần kiểm chứng do ClauseBid phát triển*

Tệp hồ sơ được chuyển thành văn bản kèm số trang, tách thành điều khoản và đối chiếu với luật còn hiệu lực vào ngày phát hành. Dữ liệu cá nhân được che, chỉ dẫn ẩn nhằm điều khiển AI bị chặn trước khi văn bản đến mô hình. Kết quả của AI phải qua cổng kiểm chứng mới đến người dùng. Hằng ngày ClauseBid tìm tin mời thầu và văn bản mới trên Báo Đấu thầu, Cổng văn bản Chính phủ và Công báo; văn bản chỉ được áp dụng sau khi người dùng xác nhận. Hệ thống dùng Python (FastAPI), giao diện web, đóng gói Docker cho VNPT Cloud.

![Cổng kiểm chứng](figures/gate.svg)

*Hình 11. Cổng kiểm chứng. Tầng 1 không dùng AI; tầng 3 cần ba mô hình nên chưa kích hoạt*

*Bảng 6. Kỹ thuật theo tác vụ và phương án dự phòng*

| Tác vụ | Kỹ thuật | Khi VNPT gián đoạn |
| --- | --- | --- |
| Điều phối | Lập kế hoạch, gọi công cụ, tự kiểm tra; mô hình ngôn ngữ đề xuất trình tự | Theo trình tự định sẵn |
| Tìm gói thầu, gợi ý liên danh | VNPT Embedding, BM25, địa bàn và quy mô | multilingual-e5-small cục bộ |
| Đọc tài liệu | PyMuPDF, python-docx, openpyxl; SmartReader cho bản quét và ảnh | Người dùng nhập chữ |
| Tách nội dung riêng | Đối chiếu cụm 6 âm tiết với 38 biểu mẫu | Không ảnh hưởng |
| Hỏi đáp hồ sơ | RAG: BM25 và Embedding tìm đoạn, mô hình ngôn ngữ hoặc SmartBot trả lời; SmartVoice nghe và đọc | Trích nguyên văn |
| Rà soát điều khoản | 8 quy tắc (Phụ lục C), mô hình ngôn ngữ đề xuất bổ sung | Chỉ áp dụng quy tắc |
| Giấy tờ, bảng giá, giá chào | Đối chiếu từng từ với mẫu; kiểm tra số tiền, thời hạn, tỷ lệ; sửa lỗi số học theo Nghị định 214/2025 | Không ảnh hưởng |
| Chấm thử, tự thử | Ghép kết quả kiểm tra vào bốn vòng của Điều 32; cài lỗi có hệ thống vào bản sao rồi kiểm lại | Không ảnh hưởng |

## 7. Bằng chứng khả thi

*Bảng 7. Kết quả ngày 25 và 26/12/2026, trước khi tích hợp dịch vụ VNPT*

| Nhóm | Phép thử và dữ liệu | Kết quả |
| --- | --- | --- |
| Độ chính xác cốt lõi | Sai sót thật báo đã nêu, tập giữ riêng gồm 12 bài báo | Phát hiện 64/74 (bản đầu 0/74) |
| | Trích xuất yêu cầu, 7 bộ hồ sơ thật, 845 trang, đã dùng khi phát triển | Đúng 70/71 (bản đầu 24/71), không cảnh báo sai |
| | Hỏi đáp trên hồ sơ thật, 50 câu | Đúng 22/22; từ chối đúng 28/28 câu ngoài hồ sơ |
| | 272 thư bảo lãnh thiếu một từ trọng yếu, tạo từ mẫu | 264 cảnh báo, 8 chuyển người xem, không bỏ sót |
| | 2.419 thư sai một chữ hoặc dấu trong tên, tạo từ mẫu | Cảnh báo cả 2.419 thư |
| | 112 thư hợp lệ, diễn đạt khác hoặc đúng tên | Không có cảnh báo sai |
| Hiệu năng AI | 32 câu điều khoản mới, tự biên soạn | Phát hiện 15/16 câu vi phạm, sai 4/16 câu hợp lệ |
| | Tìm gói, 100 lần thử: gói đúng trong 10 gói đầu | 66, bằng mức chỉ dùng địa bàn và quy mô; ngẫu nhiên: 17 |
| Kiểm chứng sản phẩm | Tự thử trên 16 thư mẫu, 1.671 lỗi cài vào | Nêu ra cả 1.671: 1.622 cảnh báo, 49 chuyển người xem; 80 cách viết vô hại không bị cảnh báo sai |
| | Trợ lý trên 7 bộ hồ sơ thật | 7 đến 9 bước, soạn 3 đến 5 tệp, còn 2 đến 7 việc cần quyết định; 1 đến 3,5 giây sau khi đọc xong |
| | Kiểm thử tự động | Đạt 389/389 bài |

*Cách đo.* Quy tắc được xây dựng từ 91 sai sót trong 14 bài báo, rồi mới đo trên 74 sai sót của 12 bài khác. Phép tự thử còn giúp tác giả tìm ra một lỗi thật của chính bộ kiểm: số tiền gõ sai dạng như “2.500.000.00” làm phép kiểm dừng giữa chừng; lỗi đã được sửa và có bài kiểm thử riêng. Kết quả của các chức năng mở rộng nằm ở Phụ lục B.

*Giới hạn.* Hồ sơ mới có thể cho kết quả thấp hơn bảy bộ đã dùng khi phát triển. Thư bảo lãnh thử nghiệm được tạo từ biểu mẫu, chưa phải thư do ngân hàng phát hành; lỗi được cài có hệ thống nên chưa phản ánh hết lỗi thực tế. Bộ câu điều khoản có cỡ mẫu nhỏ: 15/16 có khoảng tin cậy 95% từ 72 đến 99%. Chưa có số đo với dịch vụ VNPT thật, bản quét, chữ viết tay và chuyên viên đấu thầu; đây là việc của vòng 2.

## 8. Mục tiêu và kế hoạch MVP

Quy trình chính đã chạy được: tìm gói phù hợp, đọc yêu cầu, rà soát thư bảo lãnh, chấm thử trước khi nộp. Vòng 2 tập trung vào ba việc: tích hợp dịch vụ VNPT, đo lại trên dữ liệu mới và thử nghiệm với chuyên viên đấu thầu.

*Bảng 8. Chỉ số của MVP nộp ngày 02/01/2027*

| Chỉ số | Hiện tại | Mục tiêu | Cách đo |
| --- | --- | --- | --- |
| Vi phạm được phát hiện | 0/16 với quy tắc, 15/16 với mô hình tạm thời | Từ 80% với mô hình VNPT, phát hiện sai dưới 10% | 60 điều khoản mới, có và không có mô hình |
| Độ chính xác của cảnh báo | 17/17 câu với quy tắc | Từ 85%, gồm cả quy tắc và AI | Cùng 60 điều khoản |
| Yêu cầu trích xuất đúng | 70/71, trên tập phát triển | Từ 90% | 3 bộ hồ sơ độc lập |
| Tự thử trên thư bảo lãnh | 1.671/1.671 lỗi được nêu ra, thư tạo từ mẫu | Từ 95% trên thư quét đọc bằng SmartReader | Cùng phép cài lỗi, in ra rồi quét lại |
| Chấm thử đúng vòng bị loại | Chưa đo | Từ 80% | 20 vụ bị loại đã có báo nêu lý do |
| Gói đúng trong 10 gói đầu | 66/100, bằng mức chỉ dùng địa bàn và quy mô | Vượt mức cơ sở có ý nghĩa thống kê | Từ 300 lần thử, cùng bộ dữ liệu |
| Thời gian rà soát mỗi bộ | Chưa đo | Giảm từ 30% | 3 đến 5 chuyên viên đấu thầu |

![Kế hoạch](figures/plan.svg)

*Hình 12. Kế hoạch từ sau khi nộp đề xuất đến hạn nộp MVP*

*Mốc quyết định 30/12.* Mô hình VNPT được dùng để cảnh báo nếu phát hiện vượt quy tắc trên 60 điều khoản mới và đạt độ chính xác từ 85%. Nếu không, mô hình chỉ gợi ý đoạn cần đọc.

*Phạm vi.* Bắt buộc: trợ lý điều phối, xếp hạng gói, trích xuất yêu cầu, rà soát điều khoản có AI, rà soát thư bảo lãnh, chấm thử và tự thử. Mở rộng: gợi ý liên danh, đọc đề xuất kỹ thuật, phương án giá chào, hỏi đáp bằng giọng nói, kế hoạch nhiều gói, tra cứu đối thủ. Ngoài phạm vi: nộp thầu thay, xác thực chữ ký và con dấu, thay thế tư vấn pháp lý.

## 9. Giá trị, thị trường và lộ trình triển khai

*Bảng 9. Giá trị cho nhà thầu và cách đo khi thử nghiệm*

| Giá trị | Trước | Với ClauseBid | Cách đo |
| --- | --- | --- | --- |
| Đọc nhanh hơn | 171 trang, khoảng 5,7 giờ mỗi bộ | 34 trang, khoảng 1,1 giờ; 20 gói mỗi năm tiết kiệm khoảng 90 giờ | Giờ đọc của 3 đến 5 chuyên viên, có và không có công cụ |
| Không mất gói vì giấy tờ | Lỗi chỉ lộ ra khi chấm thầu | Lỗi được chỉ ra khi ngân hàng còn sửa kịp | Số thư phát hành lại trước hạn; số hồ sơ dừng ở vòng hợp lệ |
| Dự thêm gói | Bỏ qua gói vì thiếu một hợp đồng tương tự | Có danh sách đơn vị để hỏi liên danh | Số gói dự thêm nhờ liên danh |
| Ít việc giấy tờ hơn | Tự soạn từng văn bản | Trợ lý soạn sẵn 3 đến 5 tệp mỗi gói | Số tệp dùng được mà không phải viết lại |

*Bảng 10. Quy mô thị trường, tính theo số hồ sơ dự thầu mỗi năm*

| Phân khúc | Cơ sở ước tính | Quy mô |
| --- | --- | --- |
| Toàn thị trường (TAM) | Hồ sơ dự thầu của các gói không phải chỉ định thầu, năm 2025 [3] | Ít nhất 287.000 hồ sơ |
| Nhóm phục vụ được (SAM) | Hồ sơ ở các gói có từ hai nhà thầu, nơi một lỗi giấy tờ là mất gói vào tay đối thủ [3] | Ít nhất 203.000 hồ sơ |
| Mục tiêu năm đầu (SOM) | 300 đơn vị sử dụng, giả định mỗi đơn vị dự 20 gói | 6.000 hồ sơ, khoảng 3% SAM |

Cách tính TAM và SAM ở Phụ lục A. ClauseBid gắn với việc nhà thầu làm hằng ngày: tin gói phù hợp đưa họ quay lại, mỗi gói quyết định dự sinh ra một hồ sơ cần kiểm, và hợp đồng mới hoàn thành làm cho lần xếp hạng sau sát hơn.

*Bảng 11. Lộ trình đưa sản phẩm vào sử dụng*

| Giai đoạn | Nội dung |
| --- | --- |
| 1. Hoàn thiện MVP | Tích hợp dịch vụ VNPT, đo lại độ chính xác và chi phí gọi AI mỗi hồ sơ |
| 2. Thử nghiệm | Triển khai với 10 đơn vị, đo thời gian và sai sót phát hiện được |
| 3. Cải tiến | Hoàn thiện theo phản hồi; tách dữ liệu từng khách hàng và mã hóa |
| 4. Mở rộng | Cung cấp rộng rãi; lập kế hoạch kinh doanh từ số liệu thử nghiệm |

*Mười đơn vị thử nghiệm đầu tiên.* Trong dữ liệu có 76 nhà thầu dự từ hai gói trở lên, phần lớn làm xây lắp. ClauseBid mời họ tải lên một thư bảo lãnh đã dùng và nhận ngay kết quả tự thử trên chính thư đó, thay cho lời giới thiệu. Mục tiêu trong 60 ngày là 10 đơn vị thử nghiệm, 3 đơn vị tiếp tục sử dụng.

*Kênh phát triển.* Tích hợp với chữ ký số, hóa đơn điện tử qua VNPT tỉnh, thành phố vì cùng nhóm khách hàng; hiệp hội nhà thầu; bài phân tích sai sót hồ sơ hằng tuần. Từ năm thứ hai, tài sản chính là cơ sở dữ liệu sai sót thực tế đã ẩn danh, chỉ thu thập khi khách hàng đồng ý.

## 10. Dữ liệu, rủi ro và pháp lý

*Bảng 12. Dữ liệu và quyền sử dụng*

| Dữ liệu | Nguồn | Quyền và cách xử lý |
| --- | --- | --- |
| Gói đang mời thầu | Báo Đấu thầu, cập nhật hằng ngày; hoặc người dùng nhập | Chỉ truy cập trang cho phép đọc tự động, chỉ lưu dữ kiện và liên kết. Không lấy tự động từ Hệ thống mạng đấu thầu quốc gia vì có captcha |
| Hồ sơ mời thầu, kết quả thầu | 7 bộ hồ sơ công khai; 292 gói có kết quả từ báo chí | Lưu liên kết nguồn cho từng mục |
| Văn bản pháp luật | 16 văn bản, 5 văn bản có toàn văn; văn bản mới từ Cổng văn bản Chính phủ, Công báo | Văn bản công khai của Nhà nước |
| Hồ sơ doanh nghiệp | Người dùng tải lên | Lưu trên hạ tầng của khách hàng, xóa được, có nhật ký. MVP phục vụ một doanh nghiệp mỗi bản cài và chưa mã hóa tệp; bản dùng chung phải làm xong hai việc này |

*Bảng 13. Ba rủi ro lớn nhất*

| Rủi ro | Biện pháp giảm thiểu | Phương án dự phòng |
| --- | --- | --- |
| AI tạo thông tin hoặc trích dẫn sai | Trích dẫn và số liệu phải khớp nguyên văn | Loại kết luận, chỉ hiển thị đoạn gốc |
| Bỏ sót sai sót, khách hàng bị loại | Tự thử trên từng thư; lưu vết tệp, mẫu, thời điểm, kết quả và phần chưa kiểm tra | Tái hiện, bổ sung kiểm thử, báo khách hàng |
| Quy định thay đổi hoặc diễn giải sai | Quy tắc gắn ngày hiệu lực, tự khóa khi luật đổi; mời chuyên gia thẩm định | Chuyển người xem đến khi cập nhật |

*Tuân thủ.* Dữ liệu cá nhân được xử lý theo Luật 91/2025 và Nghị định 356/2025: họ tên, số định danh, điện thoại, tài khoản được che trước khi gửi AI. Trang quét gửi đến SmartReader ở dạng ảnh nên chưa che được; giao diện có thông báo rõ. Việc sử dụng AI được thông báo cho người dùng theo khoản 1 Điều 11 Luật Trí tuệ nhân tạo [19]. ClauseBid chỉ đưa khuyến nghị; người dùng quyết định và chịu trách nhiệm nộp hồ sơ. Các rủi ro khác ở Phụ lục C.

## Phụ lục A. Bối cảnh và thị trường

*Bảng 14. Bốn nhà thầu bị loại vì thư bảo lãnh*

| Gói thầu | Sai sót | Hậu quả |
| --- | --- | --- |
| 115 tỷ đồng, Quảng Trị [1] | Số tiền bằng số và bằng chữ không khớp | Bị loại dù chào thấp hơn giá trúng 11,8 tỷ đồng |
| 90,22 tỷ đồng, Vĩnh Long [2] | Cam kết thứ 4 thiếu “hoặc không” so với mẫu | Bị loại ở bước xét tính hợp lệ |
| 12,68 tỷ đồng, Phú Thọ [7] | Ngân hàng đánh máy thiếu câu cuối “cam kết thanh toán vô điều kiện” | Bị loại dù chào 11,863 tỷ đồng, giá trúng là 11,995 tỷ đồng |
| 108,256 tỷ đồng, Quảng Ninh [8] | Thiếu nội dung về nghĩa vụ thanh toán | Bị loại, gói thầu bị hủy |

*Bảng 15. So sánh đầy đủ mười một năng lực*

| Năng lực | Thủ công | Chatbot phổ thông | ThauSo [12] | ClauseBid |
| --- | --- | --- | --- | --- |
| Tìm gói đang mời thầu | Lọc trên Hệ thống | Không | Bộ lọc, cập nhật mỗi 30 phút | Cập nhật hằng ngày, xếp hạng kèm lý do |
| Hỏi đáp hồ sơ | Đọc trực tiếp | Có thể trích dẫn sai | Có, kèm độ tin cậy | Có, trích dẫn khớp bản gốc |
| Rà soát hồ sơ dự thầu | Đọc lại từng trang | Không ổn định | Đối chiếu yêu cầu của gói | Có, đối chiếu chéo toàn bộ hồ sơ |
| Thực hiện cả quy trình | Tự làm | Theo từng câu hỏi | Theo từng tác vụ | Trợ lý nối các bước và tự kiểm tra |
| Mẫu và luật theo ngày phát hành | Theo kinh nghiệm | Không | Phát hiện căn cứ hết hiệu lực | Có, tự tìm văn bản mới |
| Đối chiếu từng từ thư bảo lãnh | Dễ sót | Không ổn định | Chưa thấy công bố | Có, theo mẫu còn hiệu lực |
| Tách nội dung riêng khỏi mẫu | Không | Không | Chưa thấy công bố | Có, đối chiếu 38 biểu mẫu |
| Chấm thử theo vòng | Theo kinh nghiệm | Không | Chưa thấy công bố | Có, kèm điều luật cho từng lỗi |
| Gợi ý đơn vị liên danh | Tự tìm | Không | Chưa thấy công bố | Có, từ kết quả thầu công khai |
| Tự thử trên hồ sơ của người dùng | Không | Không | Chưa thấy công bố | Có, mỗi thư bảo lãnh một kết quả |
| Công bố độ chính xác | Không | Không | Chưa thấy công bố | Có, kèm chương trình đo |

*Cách tính quy mô thị trường.* Năm 2025 có khoảng 163.300 gói không phải chỉ định thầu; tỷ lệ gói có một, hai và từ ba nhà thầu là 51,56%, 20,91% và 27,53% [3]. TAM = 163.300 × (0,5156 × 1 + 0,2091 × 2 + 0,2753 × 3) ≈ 287.000. SAM bỏ phần gói chỉ có một nhà thầu, còn khoảng 203.000. Gói có trên ba nhà thầu chỉ được tính là ba, nên con số thực tế cao hơn.

## Phụ lục B. Kết quả thử nghiệm bổ sung

*Bảng 16. Các phương án rà soát điều khoản, đo trên 32 câu vi phạm và 32 câu hợp lệ tự biên soạn*

| Phương án | Phát hiện đúng | Phát hiện sai | Nhận xét |
| --- | --- | --- | --- |
| Quy tắc | 17/32 | 0/32 | Nhanh, bỏ sót cách diễn đạt khác |
| Embedding (e5-small) | Xếp đúng 58% | Ngẫu nhiên: 50% | Không phân biệt được cấm và cho phép |
| Mô hình suy diễn (mDeBERTa) | 2/32 | 1/32 | Hầu như không phát hiện |
| Mô hình nhỏ (Qwen3 0.6B, 1.7B) | 19/32, 18/32 | 21/32, 13/32 | Tỷ lệ phát hiện sai quá cao |
| Quy tắc và Qwen3.5 4B | 30/32 | 3/32 | Phương án chọn, tạm thay mô hình VNPT |
| Quy tắc và mô hình VNPT | Chưa đo | Chưa đo | Đo cùng bộ câu khi có khóa truy cập |

*Bảng 17. Kết quả của các chức năng khác*

| Phép thử | Kết quả |
| --- | --- |
| Tìm gói, 100 lần thử: gói đúng trong 10 gói đầu | Đầy đủ: 66; chỉ địa bàn và quy mô: 66; chỉ từ khóa: 41; chỉ AI ngữ nghĩa: 39; ngẫu nhiên: 17. AI nâng hạng nghịch đảo trung bình từ 0,37 lên 0,41 |
| Gợi ý liên danh, thử lại trên 172 gói | 135 trên 853 đơn vị được gợi ý (15,8%) trúng tiếp gói đủ cỡ; chọn ngẫu nhiên trong đơn vị từng trúng gói đủ cỡ: 7,3%. Trong 113 liên danh thật được thử, 6 liên danh có thành viên nằm trong gợi ý, nên đây là danh sách để hỏi thêm, không phải dự đoán |
| Khoảng giảm giá, thử lại trên 177 gói | Giá trúng nằm trong khoảng dự báo ở 135 gói |
| 2.284 thư thiếu một từ bất kỳ | 1.740 cảnh báo, 376 chuyển người xem, 156 ghi chú, 12 không báo (chỉ thiếu “của” hoặc “số”, số hiệu nghị định vẫn đủ) |
| Tự tìm văn bản mới, giấu 5 văn bản trong 266 | Nhận diện 4, không đề xuất sai |
| Tốc độ đọc trên máy tính xách tay | 845 trang trong 12 giây |

Mỗi lần thử tìm gói chỉ cho hệ thống biết những gói nhà thầu đã dự trước đó, rồi xếp 60 gói công bố gần thời điểm ấy. Thử khoảng giảm giá và gợi ý liên danh cũng chỉ dùng kết quả công bố trước đó.

## Phụ lục C. Quy tắc, căn cứ pháp lý và rủi ro khác

*Bảng 18. Tám quy tắc kiểm tra và căn cứ trong Nghị định 214/2025*

| Dấu hiệu trong hồ sơ mời thầu | Căn cứ |
| --- | --- |
| Giới hạn địa bàn của hợp đồng tương tự; thiết bị phải thuộc sở hữu nhà thầu; chứng nhận gắn với địa điểm hoặc hợp đồng đang thực hiện; loại nhà thầu vì từng có hợp đồng bị chấm dứt; yêu cầu xác nhận riêng của hãng hoặc chủ đầu tư | Khoản 2 Điều 26 |
| Nêu nhãn hiệu nhưng thiếu “hoặc tương đương” | Khoản 9 Điều 26 |
| Yêu cầu giấy phép, ủy quyền bán hàng của nhà sản xuất | Khoản 12 Điều 26, trừ hàng hóa đặc thù |
| Tính uy tín tham dự thầu vào điểm kỹ thuật | Khoản 2 Điều 20 |

Năm quy tắc theo khoản 2 chỉ nêu nội dung cần làm rõ, không kết luận chủ đầu tư vi phạm. Tám quy tắc chưa được chuyên gia đấu thầu thẩm định. Quy tắc, mẫu và luật đều gắn với ngày phát hành, nên mỗi gói được xét theo đúng văn bản đang áp dụng cho gói đó.

*Hai phiên bản mẫu thư bảo lãnh.* Thông tư 168/2026 chia Mẫu 04A, 04B thành hai phiên bản: hồ sơ theo mẫu 3A, 4A, 5A, 11A, 12A dùng bản bốn cam kết, các mẫu còn lại dùng bản năm cam kết [11]. ClauseBid chọn theo số hiệu mẫu của gói.

*Bảng 19. Các rủi ro khác và biện pháp*

| Rủi ro | Mức | Biện pháp giảm thiểu | Phương án dự phòng |
| --- | --- | --- | --- |
| Thiếu dữ liệu gói thầu mới | Cao | Cập nhật hằng ngày, nhập bảng; công bố phạm vi dữ liệu | Hợp tác khai thác dữ liệu chính thức với cơ quan quản lý hoặc VNPT |
| Tài liệu chứa chỉ dẫn điều khiển AI | Vừa | Chặn trước khi gửi; mô hình không có quyền nộp, gửi, xóa | Chỉ áp dụng quy tắc với tệp đó |
| Rò rỉ dữ liệu cá nhân | Vừa | Che dữ liệu cá nhân trong văn bản trước khi gửi AI | Vận hành hoàn toàn cục bộ |
| Người dùng phụ thuộc vào kết quả | Vừa | Không kết luận “hợp lệ”; chữ ký, con dấu do người dùng xác nhận | Bắt buộc xác nhận trước khi xuất |
| Giấy phép mã nguồn mở | Vừa | PyMuPDF theo giấy phép AGPL: bản thương mại cần mua giấy phép | Thay bằng thư viện khác |

## Tài liệu tham khảo

Văn bản gốc của cơ quan nhà nước và hồ sơ mời thầu: [5], [11], [15], [19], [21]. Số liệu, khảo sát và nghiên cứu: [3], [4], [17], [18]. Báo chí: [1], [2], [6] đến [10], [16], [20]. Thông tin do nhà cung cấp công bố: [12] đến [14].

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
12. [ThauSo, trang chủ](https://thauso.vn/). Đọc ngày 26/12/2026.
13. [DauThau.info ra mắt AI tư vấn đấu thầu phiên bản mới](https://dauthau.asia/news/savefile/tin-tuc/dauthau-info-hop-tac-luatvietnam-vn-ra-mat-ai-tu-van-dau-thau-phien-ban-moi-1696.html). DauThau.info, tham khảo qua phần tóm tắt.
14. [Ứng dụng AI trong phân tích và viết hồ sơ dự thầu](https://tringhiatech.vn/vi/cau-chuyen-chuyen-doi-so/ung-dung-ai-trong-phan-tich-va-viet-ho-so-du-thau-sr85). Trí Nghĩa.
15. [Ý kiến thực hiện về đẩy nhanh ứng dụng AI trong đấu thầu, văn bản 195 năm 2026](https://www.gov.cn/zhengce/zhengceku/202602/content_7058164.htm). Ủy ban Cải cách và Phát triển Quốc gia Trung Quốc, tiếng Trung.
16. [Hàn Quốc xây nền tảng AI quản lý mua sắm phần mềm công](https://www.ddaily.co.kr/page/view/2026052614231514644). Digital Daily, 26/05/2026, tiếng Hàn.
17. [Trợ lý AI sàng lọc gói thầu cho nhà thầu tại Colombia](https://ceur-ws.org/Vol-4290/icaiw_waai_3.pdf). CEUR Workshop Proceedings 4290, 2026.
18. [Khảo sát doanh nghiệp về mua sắm công tại Croatia, Ba Lan, Romania](https://blogs.worldbank.org/en/governance/firm-level-surveys-can-inform-reform-efforts-promote-more-sme-participation-public). Ngân hàng Thế giới, khảo sát tháng 5 đến 6/2021.
19. [Luật Trí tuệ nhân tạo số 134/2025/QH15](https://congbao.chinhphu.vn/van-ban/luat-so-134-2025-qh15-468694.htm). Công báo điện tử Chính phủ.
20. [Gói thầu đường liên huyện Phù Mỹ: hợp đồng tương tự giới hạn nhà thầu?](https://baodauthau.vn/goi-thau-duong-lien-huyen-phu-my-binh-dinh-hop-dong-tuong-tu-gioi-han-nha-thau-post165475.html) Báo Đấu thầu.
21. [Nghị định 214/2025/NĐ-CP hướng dẫn Luật Đấu thầu về lựa chọn nhà thầu](https://cdn.haiphong.gov.vn/gov-hpg/6874/tintuc/2025/8/nghi-dinh-214-4.8.2025.signed638921834575839494.pdf), các Điều 29 đến 32. Bản ký số trên cổng thông tin Hải Phòng.
