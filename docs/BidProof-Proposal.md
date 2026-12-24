# BidProof

*Trợ lý AI giúp nhà thầu chọn đúng gói và không mất gói vì sai sót hồ sơ*

| Thông tin | Nội dung |
| --- | --- |
| Cuộc thi | VNPT AI Hackathon, Track 1, đề 06: AI giúp doanh nghiệp tiếp cận nhiều cơ hội đấu thầu hơn, nâng cao khả năng thắng thầu |
| Đại diện nhóm | Linh, ngày 24/12/2026 |

## 1. BidProof trong một trang

**Một chữ sai làm mất gói thầu 115 tỷ đồng.** Nhà thầu chào thấp hơn giá trúng 11,8 tỷ đồng vẫn bị loại, vì thư bảo lãnh ghi 2,5 tỷ đồng bằng số nhưng “hai tỷ, năm triệu” bằng chữ [1].

**BidProof** đi cùng nhà thầu nhỏ và vừa từ lúc chọn gói đến lúc nộp hồ sơ: chỉ ra gói nên theo, điều khoản cần hỏi lại và lỗi phải sửa. Nguyên tắc: **AI đề cử, mã kiểm chứng, con người quyết định.**

![Sáu điểm nổi bật](figures/highlights.svg)

*Hình 1. Sáu điểm nổi bật. Số liệu lấy từ sản phẩm chạy trên hồ sơ thật và dữ liệu mẫu*

| **845 trang** | **8 trên 8** | **28 trên 28** | **2 giây** |
| --- | --- | --- | --- |
| hồ sơ mời thầu thật, không báo nhầm vi phạm nào | lỗi cài trong thư bảo lãnh mẫu đều bị bắt | câu hỏi hồ sơ không có đáp án: nói không có, không đoán | để đọc và soát xong một bộ hồ sơ thật dài 171 trang |

**Còn có:** hỏi hồ sơ bằng câu gõ hoặc giọng nói, so bản sửa đổi của chủ đầu tư, soạn sẵn thư bảo lãnh và giấy ủy quyền, kiểm bảng giá Excel, bảng đáp ứng từng yêu cầu, lịch các mốc phải làm.

**Dùng năm dịch vụ VNPT AI:** mô hình ngôn ngữ, Embedding, SmartReader, SmartVoice, SmartBot.

**Hiện trạng.** Sản phẩm đã chạy trọn quy trình trên giao diện web. Phần kết nối VNPT đã viết xong, chờ khóa truy cập để chạy thật. Các số trên đo khi chưa nối mô hình; cách đo và giới hạn ở mục 5.

## 2. Vấn đề

Mỗi gói thầu buộc nhà thầu đọc hàng trăm trang, hỏi lại đúng hạn và viết đúng từng chữ. Bảo đảm dự thầu sai thì không được bổ sung sau thời điểm đóng thầu; Báo Đấu thầu xem đây là nhóm lỗi phổ biến nhất khiến nhà thầu bị loại [2].

*Bảng 1. Ba trường hợp thực tế*

| Gói thầu | Sai sót | Hậu quả |
| --- | --- | --- |
| 115 tỷ đồng, xã Diên Sanh, Quảng Trị [1] | Số tiền bảo lãnh bằng số và bằng chữ lệch nhau | Bị loại dù chào giá thấp hơn |
| 10,3 tỷ đồng, phường Bình Thạnh, TP.HCM [3] | Bảo lãnh có hiệu lực 120 ngày, yêu cầu là 150 ngày | Bị loại |
| Hai gói phát hành ngày 09 và 10/09/2026 [4] | Hồ sơ mời thầu dùng mẫu bảo lãnh đã bị sửa đổi | Phải làm rõ để đổi mẫu |

## 3. Tính năng

![Bản đồ tính năng](figures/feature-map.svg)

*Hình 2. Toàn bộ tính năng, xếp theo ba giai đoạn của một gói thầu*

### 3.1 Chọn gói: biết đối thủ, biết sức mình

**Đối thủ và giá.** BidProof tìm các gói cùng lĩnh vực, cùng cỡ, nêu nhà thầu có thể gặp và mức giảm thường thấy. Trong hình 3, giảm 2% là thấp hơn giá trúng của 17 trên 28 gói có cạnh tranh. Mỗi gói đều kèm liên kết nguồn. Có sẵn 292 gói đã có kết quả; công ty nạp thêm bảng riêng được.

**Kế hoạch nhiều gói.** Nhân sự kê trùng thời gian ở gói khác có thể bị đánh giá không đạt. BidProof tìm người và máy bị trùng, thử các cách ghép rồi chọn nhóm gói có tổng giá trị lớn nhất mà công ty còn đủ nguồn lực.

![Đối thủ và giá](figures/screen-price.png) ![Kế hoạch nhiều gói](figures/screen-plan.png)

*Hình 3. Trái: mức giảm giá, tính từ kết quả thầu thật. Phải: gói nào nên theo cùng lúc (gói mẫu)*

### 3.2 Đọc hồ sơ mời thầu: thấy ngay điều phải làm và điều phải hỏi

![Soát hồ sơ mời thầu](figures/screen-review.png)

> (1) Vấn đề tìm thấy. (2) Đoạn trích nguyên văn, kèm số trang. (3) Căn cứ còn hiệu lực vào ngày phát hành hồ sơ. (4) Câu hỏi soạn sẵn. (5) Người dùng chọn có hỏi hay không. (6) Đúng dòng đó được tô trên trang gốc.

*Hình 4. Soát điều khoản: hồ sơ dẫn mẫu bảo lãnh đã bị sửa (dữ liệu mẫu)*

**Đọc nhanh** so hồ sơ với 38 mẫu ban hành và chỉ giữ phần viết riêng: một bộ 171 trang [5] có 93% là chữ của mẫu. **Hỏi hồ sơ** nhận câu gõ hoặc câu nói, trả lời kèm đoạn trích và số trang.

![Bảng đáp ứng](figures/screen-requirements.png) ![Bản sửa đổi](figures/screen-changes.png)

*Hình 5. Trái: từng yêu cầu của gói so với năng lực công ty. Phải: chủ đầu tư vừa sửa những gì (dữ liệu mẫu)*

### 3.3 Trước khi nộp: bắt lỗi khi còn sửa được

![Kiểm hồ sơ dự thầu](figures/screen-bid-check.png)

> (1) Kết luận chung. (2) Lỗi: hai cách ghi số tiền lệch nhau. (3) Câu chữ đúng để gửi ngân hàng. (4) Chỗ có lỗi.

*Hình 6. Dựng lại lỗi của gói 115 tỷ đồng (dữ liệu mẫu)*

BidProof còn kiểm **bảng giá Excel** theo quy định về sửa lỗi số học tại Nghị định 214/2025: nhân sai, cộng sai, lệch hàng thập phân, thiếu hạng mục. **Soạn giấy tờ** điền sẵn thư bảo lãnh và giấy ủy quyền theo mẫu của Thông tư 79/2025, chỗ chưa có dữ liệu được tô vàng.

## 4. Công nghệ

![Quy trình xử lý](figures/workflow.svg)

*Hình 7. Quy trình xử lý. Ô xanh đậm là dịch vụ AI của VNPT*

*Bảng 2. Năm dịch vụ VNPT và vai trò trong BidProof*

| Dịch vụ | Làm gì | Khi dịch vụ gián đoạn |
| --- | --- | --- |
| Mô hình ngôn ngữ | Đọc nghĩa điều khoản, đề cử điểm cần hỏi, trả lời câu hỏi | Dùng mẫu câu và trích nguyên văn |
| Embedding | Tìm đoạn văn theo nghĩa | Tìm theo từ khóa |
| SmartReader | Đọc trang quét, ảnh chụp, bảng | Ghi là chưa kiểm, người dùng chép chữ cạnh ảnh |
| SmartVoice | Nghe câu hỏi, đọc tóm tắt thành tiếng | Dùng bàn phím và màn hình |
| SmartBot | Phương án dự phòng cho mô hình ngôn ngữ | Không ảnh hưởng |

Phần kết nối đã viết theo tài liệu công bố và thử với máy chủ mô phỏng; sẽ chạy thật khi Ban tổ chức cấp khóa truy cập.

**Ba nguyên tắc giữ độ tin cậy**

1. **Tính được thì tính bằng mã.** Số tiền, ngày tháng, tỷ lệ không giao cho mô hình ngôn ngữ, nên cùng một hồ sơ luôn cho cùng kết quả ở phần này.
2. **Không có bằng chứng thì không có kết luận.** Hệ thống đọc lại đúng vị trí đã trích; không khớp thì loại, trang chưa đọc được thì ghi là chưa kiểm.
3. **Luật theo thời điểm.** Mỗi văn bản có ngày bắt đầu và ngày hết hiệu lực. Luật Đấu thầu mới có hiệu lực từ 01/03/2027, và BidProof đã có toàn văn cả hai luật.

## 5. Kết quả đo

![Kết quả trước và sau](figures/results.svg)

*Hình 8. Bản đầu và bản hiện tại trên dữ liệu thật. Số báo nhầm trên 845 trang giảm từ 11 xuống 0*

*Bảng 3. Kết quả ngày 24/12/2026, chưa nối mô hình của VNPT*

| Nội dung thử | Kết quả |
| --- | --- |
| 7 bộ hồ sơ mời thầu thật, 845 trang | Trích đúng 70 trên 71 yêu cầu, tìm ra 1 điều khoản đáng hỏi, không báo nhầm |
| Lỗi thật do Báo Đấu thầu nêu, tập giữ riêng | Bắt được 64 trên 74 |
| Hỏi hồ sơ thật | Trả lời đúng 22 trên 22; từ chối đúng 28 trên 28 câu hồ sơ không có |
| 10 thư bảo lãnh mẫu | Bắt đủ 8 thư có lỗi, chuyển người xem thư kèm điều kiện, không báo lỗi thư đúng |
| Vi phạm trong bộ câu nhóm tự soạn | Bắt được 17 trên 32, không báo nhầm |
| Dự báo đối thủ, kiểm ngược 192 gói | Nhà thầu trúng nằm trong 8 tên được nêu ở 30 gói. Tính riêng nhà thầu đã có trong dữ liệu: 30 trên 57 |

**Giới hạn.** Bảy bộ hồ sơ thật cũng được dùng khi cải tiến bộ đọc, nên hồ sơ mới có thể cho kết quả thấp hơn. Nhãn do nhóm tự gán. Phần đọc điều khoản mới bắt được khoảng một nửa số vi phạm tự soạn vì chỉ dùng quy tắc; đây là chỗ cần mô hình ngôn ngữ của VNPT.

## 6. So với giải pháp hiện có

*Bảng 4. So sánh theo thông tin công khai của từng sản phẩm*

| Giải pháp | Thế mạnh | BidProof khác ở chỗ |
| --- | --- | --- |
| Chatbot chung | Hỏi đáp tự do, viết trôi chảy | Trích dẫn được máy đọc lại trên trang gốc; tiền và ngày tính bằng mã; luật theo ngày phát hành |
| ThauSo [6] | Lịch sử trúng thầu từ 2015, tóm tắt hồ sơ, phân tích đối thủ, rà soát hồ sơ dự thầu | So từng chữ của thư bảo lãnh với hồ sơ mời thầu; chọn nhóm gói theo người và máy; công khai độ đúng của dự báo |
| DauThau.info [7] | Dữ liệu gói thầu, hỏi đáp pháp luật đấu thầu | Kiểm hồ sơ của chính nhà thầu trước khi nộp |
| Trí Nghĩa [8] | Phân tích yêu cầu, hỗ trợ viết hồ sơ dự thầu | Căn cứ theo ngày phát hành; so bản sửa đổi |
| test-dau-thau [9] | Thẩm định bằng đồ thị tri thức, mã nguồn mở | Tự khóa luật kiểm khi quy định thay đổi |

## 7. Giá trị và triển khai

**Người dùng.** Bộ phận làm hồ sơ và người quyết định dự thầu ở doanh nghiệp nhỏ và vừa.

**Nhu cầu.** Năm 2025 có 548.789 gói thầu được đăng tải, khoảng 163.300 gói không phải chỉ định thầu; 51,56% số gói chỉ có một nhà thầu tham dự [10]. Nhóm ước tính có ít nhất 287.000 lượt hồ sơ dự thầu mỗi năm.

**Doanh thu.** Thuê bao tháng, kèm một số lượt kiểm miễn phí. Với giả định 200.000 đến 500.000 đồng mỗi lượt kiểm, thị trường tối đa khoảng 57 đến 144 tỷ đồng mỗi năm. Đơn giá sẽ được kiểm lại bằng phỏng vấn nhà thầu.

**Kết hợp với VNPT.** Bán kèm chữ ký số và hóa đơn điện tử, vì cùng tệp khách hàng doanh nghiệp.

**Bảo mật.** Bản hiện tại chạy trên máy người dùng. Khi bật dịch vụ AI, giao diện báo rõ nội dung nào được gửi đi.

## 8. Kế hoạch và rủi ro

*Bảng 5. Bốn tuần, tính từ khi có khóa truy cập dịch vụ VNPT*

| Tuần | Công việc | Kết quả cần đạt |
| --- | --- | --- |
| 1 | Chạy thật năm dịch vụ VNPT; đối chiếu mẫu bảo lãnh của Thông tư 134/2026 | Trọn quy trình với dịch vụ thật |
| 2 | Lập bộ 120 điều khoản từ hồ sơ mới, hai người gắn nhãn độc lập; tăng từ 8 lên 12 luật kiểm | Bộ đánh giá khách quan |
| 3 | Đo lại, so với cách hỏi thẳng mô hình; thử thư bảo lãnh quét và chữ viết tay | Ít nhất 85% cảnh báo là đúng |
| 4 | Đo thời gian làm việc với 3 đến 5 người làm đấu thầu; hoàn thiện sản phẩm | Số giờ công tiết kiệm được |

*Bảng 6. Rủi ro chính*

| Rủi ro | Cách xử lý |
| --- | --- |
| Người dùng tin tuyệt đối vào kết quả | Luôn hiện phần chưa kiểm; chữ ký và con dấu luôn chuyển người xem |
| Luật kiểm chưa được chuyên gia duyệt | Mời người có chuyên môn đấu thầu duyệt trước khi cho người ngoài dùng |
| Dữ liệu kết quả thầu còn ít, chủ yếu xây lắp | Nhận bảng của công ty; luôn ghi số gói làm căn cứ và độ đúng đã đo |
| Quy định thay đổi | Luật kiểm liên quan tự khóa; mỗi căn cứ ghi ngày đối chiếu |

## Tài liệu tham khảo

1. [Gói thầu 115 tỷ tại Ban QLDA ĐTXD xã Diên Sanh, Quảng Trị](https://baodauthau.vn/goi-thau-115-ty-tai-ban-qlda-dtxd-xa-dien-sanh-quang-tri-bao-lanh-sai-mot-ly-truot-ca-goi-thau-post211385.html). Báo Đấu thầu.
2. [Bị loại vì mắc lỗi sơ đẳng, tính chuyên nghiệp của nhà thầu ở đâu](https://baodauthau.vn/bi-loai-vi-mac-loi-so-dang-tinh-chuyen-nghiep-cua-nha-thau-o-dau-post202856.html). Báo Đấu thầu.
3. [Sơ suất tính hợp lệ, nhà thầu mất cơ hội cạnh tranh](https://baodauthau.vn/so-suat-tinh-hop-le-nha-thau-mat-co-hoi-canh-tranh-post207730.html). Báo Đấu thầu.
4. [Thông tư 134/2026/TT-BTC: một số gói thầu chưa cập nhật quy định mới](https://baodauthau.vn/thong-tu-1342026tt-btc-mot-so-goi-thau-chua-cap-nhat-quy-dinh-moi-post209324.html). Báo Đấu thầu.
5. [Hồ sơ mời thầu điện tử gói bản quyền phần mềm](https://www.vista.gov.vn/vn-uploads/dau-thau/2025_07/e-hsmt-ban-quyen-pm.pdf). vista.gov.vn, 07/2025.
6. [ThauSo](https://thauso.vn/). Trang chủ, đọc ngày 24/12/2026.
7. [DauThau.info ra mắt AI tư vấn đấu thầu phiên bản mới](https://dauthau.asia/news/savefile/tin-tuc/dauthau-info-hop-tac-luatvietnam-vn-ra-mat-ai-tu-van-dau-thau-phien-ban-moi-1696.html). DauThau.info (tham khảo qua phần tóm tắt).
8. [Ứng dụng AI trong phân tích và viết hồ sơ dự thầu](https://tringhiatech.vn/vi/cau-chuyen-chuyen-doi-so/ung-dung-ai-trong-phan-tich-va-viet-ho-so-du-thau-sr85). Trí Nghĩa.
9. [vha06/test-dau-thau](https://github.com/vha06/test-dau-thau). GitHub.
10. [Quản lý nhà nước về đấu thầu qua mạng: thách thức và cơ hội](https://www.quanlynhanuoc.vn/2026/12/01/quan-ly-nha-nuoc-ve-dau-thau-qua-mang-thach-thuc-va-co-hoi-trong-boi-canh-chinh-quyen-dia-phuong-hai-cap-tai-viet-nam/). Tạp chí Quản lý nhà nước, 01/12/2026.
