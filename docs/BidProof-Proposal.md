# BidProof

*Trợ lý AI giúp doanh nghiệp chọn đúng gói thầu và không bị loại vì sai sót hồ sơ*

| Thông tin | Nội dung |
| --- | --- |
| Cuộc thi | VNPT AI Hackathon, Track 1, đề 06 |
| Tác giả | Nguyễn Văn Linh |
| Ngày | 24/12/2026 |
| Liên hệ | nguyenvanlinh1710.it@gmail.com |

## 1. Tổng quan

Muốn dự một gói thầu, doanh nghiệp phải đọc bộ hồ sơ mời thầu dài hàng trăm trang, rồi lập hồ sơ dự thầu đúng từng yêu cầu. Việc này tốn nhiều công, và chỉ một lỗi giấy tờ cũng có thể khiến doanh nghiệp bị loại [2].

BidProof giúp doanh nghiệp nhỏ và vừa ở cả ba bước: chọn gói, đọc hồ sơ mời thầu, kiểm hồ sơ trước khi nộp. Mỗi cảnh báo đều chỉ đúng dòng trong tài liệu gốc để người dùng tự kiểm lại.

![Sáu tính năng chính](figures/highlights.svg)

*Hình 1. Sáu tính năng chính. Số liệu lấy từ sản phẩm chạy trên hồ sơ thật và dữ liệu mẫu*

Kết quả đo ngày 24/12/2026, chưa nối mô hình ngôn ngữ của VNPT (cách đo ở mục 6):

<!-- kpi -->
| Số | Ý nghĩa | Số | Ý nghĩa |
| --- | --- | --- | --- |
| 70/71 | yêu cầu được đọc đúng trong 7 bộ hồ sơ mời thầu thật, 845 trang | 0 | cảnh báo nhầm khi soát điều khoản của 845 trang đó |
| 64/74 | lỗi thật được phát hiện, lấy từ các vụ việc Báo Đấu thầu đã nêu | 28/28 | câu hỏi nằm ngoài hồ sơ được trả lời là không có thông tin |

<!-- sum -->
| Mục | Nội dung |
| --- | --- |
| Tính năng bổ trợ | Hỏi hồ sơ bằng chữ hoặc giọng nói, bảng đáp ứng từng yêu cầu, so bản sửa đổi, soạn thư bảo lãnh và giấy ủy quyền, lịch các mốc phải làm |
| Công nghệ | Năm dịch vụ VNPT AI (mô hình ngôn ngữ, Embedding, SmartReader, SmartVoice, SmartBot) kết hợp lớp kiểm chứng riêng của BidProof |

## 2. Vấn đề và bối cảnh

Người chịu ảnh hưởng nhiều nhất là doanh nghiệp nhỏ và vừa: ít người làm hồ sơ, mỗi lần lại gặp một bộ tài liệu mới. Riêng thư bảo lãnh dự thầu, tức thư ngân hàng cam kết trả tiền thay nhà thầu, nếu sai thì không được bổ sung sau thời điểm đóng thầu. Báo Đấu thầu xem đây là nhóm lỗi phổ biến nhất khiến nhà thầu bị loại [2].

*Bảng 1. Ba trường hợp thực tế*

| Gói thầu | Sai sót | Hậu quả |
| --- | --- | --- |
| 115 tỷ đồng, xã Diên Sanh, Quảng Trị [1] | Số tiền bảo lãnh bằng số và bằng chữ lệch nhau | Bị loại dù chào thấp hơn giá trúng 11,8 tỷ đồng |
| 10,3 tỷ đồng, phường Bình Thạnh, TP.HCM [3] | Bảo lãnh có hiệu lực 120 ngày, yêu cầu là 150 ngày | Bị loại |
| Hai gói phát hành ngày 09 và 10/09/2026 [4] | Hồ sơ mời thầu dùng mẫu bảo lãnh đã bị sửa đổi | Phải làm rõ để đổi mẫu |

*Vì sao là lúc này.* Quy định đang thay đổi nhanh: Luật Đấu thầu mới có hiệu lực từ 01/03/2027, nên cùng một điều khoản có thể đúng với gói này mà sai với gói phát hành sau đó.

## 3. Hiện trạng và khoảng trống

*Bảng 2. Các cách làm hiện có, theo thông tin công khai đọc đến ngày 24/12/2026*

| Giải pháp | Làm được gì | Còn thiếu | BidProof khác ở chỗ |
| --- | --- | --- | --- |
| Tự đọc, tự kiểm | Hiểu rõ công ty mình | Tốn công, dễ bỏ sót khi gấp thời hạn | Hệ thống rà soát trước, người dùng quyết định |
| Chatbot chung | Hỏi đáp tự do, viết trôi chảy | Có thể trích sai mà người dùng khó nhận ra | Trích dẫn được đối chiếu với trang gốc; số tiền và ngày do chương trình tính, không do AI suy diễn |
| ThauSo [6] | Lịch sử trúng thầu, tóm tắt hồ sơ, phân tích đối thủ, rà soát hồ sơ dự thầu | Trang chủ không nêu việc kiểm thư bảo lãnh hay chọn luật theo ngày phát hành | Đối chiếu chi tiết thư bảo lãnh; chọn nhóm gói theo nhân sự và thiết bị; công khai độ chính xác |
| DauThau.info [7] | Dữ liệu gói thầu, hỏi đáp pháp luật | Tập trung vào tra cứu | Kiểm hồ sơ của chính nhà thầu trước khi nộp |
| Trí Nghĩa [8] | Phân tích yêu cầu, hỗ trợ viết hồ sơ | Bài giới thiệu không nêu cách kiểm lại trích dẫn | Căn cứ theo ngày phát hành; so bản sửa đổi |

*Khoảng trống:* nhà thầu cần một công cụ kiểm chính hồ sơ của mình, đúng luật tại ngày phát hành, và chứng minh được từng kết luận.

## 4. Mục tiêu và tiêu chí thành công

*Mục tiêu chung:* giảm công làm hồ sơ và giảm nguy cơ bị loại vì lỗi giấy tờ, mà người dùng vẫn tự kiểm được mọi kết luận.

*Bảng 3. Bốn mục tiêu cụ thể*

| Chỉ số | Hiện tại | Cần đạt | Cách đo | Hạn |
| --- | --- | --- | --- | --- |
| Vi phạm trong hồ sơ mời thầu được phát hiện | 17/32 câu thử nghiệm | Từ 70% | 120 điều khoản mới, nhãn do người có chuyên môn đấu thầu rà lại | Tuần 3 |
| Cảnh báo là đúng | 17/17 câu thử nghiệm | Từ 85% | Cùng bộ 120 điều khoản | Tuần 3 |
| Yêu cầu được đọc đúng | 70/71, bộ đã dùng khi phát triển | Từ 90% | 5 bộ hồ sơ chưa từng dùng | Tuần 3 |
| Thời gian rà một bộ hồ sơ | Chưa đo | Giảm từ 30% | 3 đến 5 người làm thầu, có và không có BidProof | Tuần 4 |

## 5. Giải pháp

### 5.1 Người dùng làm gì với BidProof

![Bản đồ tính năng](figures/feature-map.svg)

*Hình 2. Các tính năng theo ba bước của một gói thầu*

*Bước 1. Chọn gói.* Công ty khai năng lực một lần. BidProof so với từng gói, nêu nhà thầu có thể gặp, mức giảm giá thường thấy và những gói bị trùng nhân sự, thiết bị.

![Đối thủ và giá](figures/screen-price.png) ![Kế hoạch nhiều gói](figures/screen-plan.png)

*Hình 3. Trái: mức giảm giá, tính từ kết quả thầu thật. Phải: gói nào nên theo cùng lúc (gói mẫu)*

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

### 5.2 Công nghệ bên trong

BidProof gồm bốn lớp. AI đọc hiểu và đề cử; lớp kiểm chứng đối chiếu lại rồi mới đưa kết quả cho người dùng.

![Kiến trúc](figures/architecture.svg)

*Hình 7. Bốn lớp công nghệ. Lớp viền đậm là phần kiểm chứng do BidProof tự xây dựng*

*Bảng 4. Kỹ thuật dùng trong từng việc*

| Việc | Kỹ thuật | Hiểu đơn giản |
| --- | --- | --- |
| Đọc tài liệu | PyMuPDF, python-docx, openpyxl cho PDF, Word, Excel; SmartReader cho trang quét và ảnh | Chuyển mọi định dạng thành văn bản, giữ số trang và vị trí |
| Đọc nhanh | So từng cụm 6 âm tiết với 38 mẫu của Thông tư 79/2025 và 134/2026 | Ẩn phần theo mẫu, giữ phần riêng của gói |
| Hỏi hồ sơ | RAG (tìm đoạn liên quan rồi mới trả lời): BM25 tìm theo từ, Embedding tìm theo nghĩa, trộn hai thứ hạng | Tìm được cả khi gõ không dấu; câu trả lời không khớp nguyên văn bị loại |
| Soát điều khoản | 8 luật kiểm viết thành quy tắc, có ví dụ tự kiểm; mô hình ngôn ngữ đề cử thêm | Quy tắc phát hiện lỗi đã biết, AI nhận ra các cách diễn đạt khác |
| Kiểm giấy tờ, bảng giá | Chương trình chuyển số tiền bằng chữ thành số, đối chiếu ngày và tỷ lệ; quy tắc sửa lỗi số học của Nghị định 214/2025 | Số liệu do chương trình tính nên luôn cho cùng kết quả |
| Đối thủ và giá | Thống kê gói cùng lĩnh vực, địa phương, quy mô; kiểm ngược theo thời gian | Dự báo quá khứ rồi so với kết quả đã biết |
| Kế hoạch nhiều gói | Tìm trùng nguồn lực theo thời gian; xét mọi tổ hợp khi có tối đa 14 gói | Chọn nhóm gói có giá trị lớn nhất trong khả năng nhân sự, thiết bị |

![Cổng kiểm chứng](figures/gate.svg)

*Hình 8. Cổng kiểm chứng: một nghi vấn phải qua các tầng này trước khi thành cảnh báo*

Tầng 1 là bước đối chiếu tự động, không dùng AI. Kết luận “Đã xác định” do quy tắc đưa ra nên chỉ cần qua tầng 1. Tầng 2 và 3 cần mô hình ngôn ngữ; tầng 3 cần đủ ba mô hình, hiện cấu hình mới có hai mô hình của VNPT nên tầng này chưa bật.

*Bảng 5. Năm dịch vụ VNPT AI trong BidProof*

| Dịch vụ | Làm gì | Khi dịch vụ gián đoạn |
| --- | --- | --- |
| Mô hình ngôn ngữ | Hiểu điều khoản, đề cử điểm cần hỏi, viết câu trả lời | Dùng quy tắc và trích nguyên văn |
| Embedding | Tìm đoạn văn theo nghĩa | Tìm theo từ khóa |
| SmartReader | Đọc trang quét, ảnh chụp, bảng | Ghi là chưa kiểm, người dùng chép chữ cạnh ảnh |
| SmartVoice | Nghe câu hỏi, đọc tóm tắt thành tiếng | Dùng bàn phím và màn hình |
| SmartBot | Dự phòng cho mô hình ngôn ngữ | Không ảnh hưởng |

*Điểm mới* nằm ở cách kết hợp và ứng dụng, không phải ở một thuật toán mới: AI đọc hiểu, chương trình đối chiếu lại bằng chứng, luật áp dụng theo ngày phát hành của từng gói. Cách làm này được chọn vì trong đấu thầu, một cảnh báo không chứng minh được thì người dùng không thể dựa vào.

*Nền tảng.* Máy chủ FastAPI (Python), giao diện web HTML, CSS, JavaScript. Ứng dụng chạy trên máy người dùng, dùng được cả khi không có mạng; khi đó các việc cần AI chuyển sang phương án ở bảng 5.

## 6. Bằng chứng khả thi

*Bảng 6. Phần đã có và chưa có*

| Đã có, chạy được | Chưa có |
| --- | --- |
| Trọn quy trình ba bước trên giao diện web, 295 bài kiểm thử tự động đều đạt | Kết quả với dịch vụ VNPT thật: phần kết nối đã viết, mới thử với máy chủ mô phỏng, chờ khóa truy cập |
| Bộ đọc PDF, Word, Excel; 14 văn bản luật được theo dõi, 5 văn bản có toàn văn | Số đo trên bản quét và chữ viết tay |
| Dữ liệu 292 gói đã có kết quả, kèm liên kết nguồn | Thử nghiệm với người làm đấu thầu |

![Kết quả trước và sau](figures/results.svg)

*Hình 9. Bản đầu và bản hiện tại trên dữ liệu thật. Số cảnh báo nhầm trên 845 trang giảm từ 11 xuống 0*

*Bảng 7. Kết quả ngày 24/12/2026, chưa nối mô hình của VNPT*

| Nội dung thử | Kết quả |
| --- | --- |
| 7 bộ hồ sơ mời thầu thật, 845 trang | Đọc đúng 70/71 yêu cầu, tìm ra 1 điều khoản đáng hỏi, không có cảnh báo nhầm |
| Lỗi thật do Báo Đấu thầu nêu, tập giữ riêng | Phát hiện 64/74 |
| Hỏi hồ sơ thật | Trả lời đúng 22/22; từ chối đúng 28/28 câu hồ sơ không có |
| 10 thư bảo lãnh mẫu | Phát hiện đủ 8 thư có lỗi, chuyển người xem 1 thư kèm điều kiện, không báo lỗi 1 thư đúng |
| Vi phạm trong bộ câu thử nghiệm tự xây dựng | Phát hiện 17/32, không có cảnh báo nhầm |
| Dự báo đối thủ, kiểm ngược 192 gói | Nhà thầu trúng nằm trong 8 tên được nêu ở 30 gói; tính riêng nhà thầu đã có trong dữ liệu là 30/57 |
| Tốc độ | Đọc và soát bộ 171 trang [5] trong khoảng 2 giây |

*Giới hạn.* Bảy bộ hồ sơ thật cũng được dùng khi cải tiến bộ đọc, nên hồ sơ mới có thể cho kết quả thấp hơn. Nhãn do tác giả tự gán. Phần soát điều khoản mới phát hiện khoảng một nửa số vi phạm trong bộ câu thử nghiệm vì chỉ dùng quy tắc; đây là chỗ cần mô hình ngôn ngữ của VNPT.

## 7. Phạm vi

*Làm trong cuộc thi:* gói xây lắp, mua sắm hàng hóa và dịch vụ phi tư vấn trong nước; hồ sơ tiếng Việt dạng PDF, Word, Excel, ảnh.

*Không làm:* nộp thầu thay người dùng, kết luận chữ ký hay con dấu là thật, thay tư vấn pháp lý.

## 8. Kế hoạch và cột mốc

![Kế hoạch bốn tuần](figures/plan.svg)

*Hình 10. Kế hoạch bốn tuần, tính từ ngày có khóa truy cập VNPT AI*

*Cột mốc cuối tuần 2.* Đo thử trên phần điều khoản đã gắn nhãn. Nếu ít nhất 85% cảnh báo đúng và phát hiện hơn mức của quy tắc hiện tại thì đi tiếp. Nếu không, mô hình chỉ dùng để gợi ý đoạn cần đọc, còn cảnh báo chỉ lấy từ quy tắc.

## 9. Rủi ro

*Bảng 8. Rủi ro chính và cách xử lý*

| Rủi ro | Khả năng, ảnh hưởng | Dấu hiệu sớm | Cách giảm | Phương án B |
| --- | --- | --- | --- | --- |
| Mô hình không giúp phát hiện thêm vi phạm | Vừa, cao | Kết quả tuần 2 không hơn quy tắc | Thử nhiều cách hỏi, giữ cổng kiểm chứng | Tập trung vào kiểm giấy tờ, phần không cần mô hình |
| Người dùng tin tuyệt đối vào kết quả | Vừa, cao | Bỏ qua mục chưa kiểm | Luôn hiện phần chưa kiểm; chữ ký, con dấu chuyển người xem | Bắt buộc xác nhận trước khi xuất |
| Luật kiểm hiểu sai quy định | Vừa, cao | Chuyên gia bác cảnh báo | Mời người có chuyên môn duyệt | Khóa luật kiểm đó |
| Dữ liệu kết quả thầu còn ít, chủ yếu xây lắp | Cao, vừa | Ít gói tương tự | Ghi rõ số gói làm căn cứ; nhận bảng của công ty | Chỉ hiện thống kê, không nêu tên đối thủ |
| Quy định thay đổi | Cao, vừa | Có văn bản mới | Luật kiểm liên quan tự khóa | Chuyển người xem đến khi cập nhật |

## 10. Tác động và duy trì

*Người dùng.* Bộ phận làm hồ sơ và người quyết định dự thầu ở doanh nghiệp nhỏ và vừa.

*Nhu cầu.* Năm 2025 có 548.789 gói thầu được đăng tải, khoảng 163.300 gói không phải chỉ định thầu; 51,56% số gói chỉ có một nhà thầu tham dự [9]. Ước tính có ít nhất 287.000 lượt hồ sơ dự thầu mỗi năm.

*Doanh thu.* Thuê bao tháng, kèm một số lượt kiểm miễn phí. Với giả định 200.000 đến 500.000 đồng mỗi lượt kiểm, thị trường tối đa khoảng 57 đến 144 tỷ đồng mỗi năm. Đơn giá này cần kiểm lại bằng phỏng vấn nhà thầu.

*Kết hợp với VNPT.* Có thể bán kèm chữ ký số và hóa đơn điện tử, vì cùng tệp khách hàng doanh nghiệp.

*Duy trì.* Văn bản luật, mẫu hồ sơ và luật kiểm nằm ngoài mã nguồn, nên cập nhật được mà không phải viết lại ứng dụng.

## 11. Dữ liệu và pháp lý

Hồ sơ mời thầu dùng để thử là tài liệu công khai; kết quả thầu lấy từ báo, mỗi gói có liên kết nguồn. Hồ sơ của công ty nằm trên máy người dùng. Khi bật dịch vụ AI, giao diện báo rõ nội dung nào được gửi đi. BidProof chỉ đưa khuyến nghị, người dùng quyết định và chịu trách nhiệm nộp.

## Tài liệu tham khảo

1. [Gói thầu 115 tỷ tại Ban QLDA ĐTXD xã Diên Sanh, Quảng Trị](https://baodauthau.vn/goi-thau-115-ty-tai-ban-qlda-dtxd-xa-dien-sanh-quang-tri-bao-lanh-sai-mot-ly-truot-ca-goi-thau-post211385.html). Báo Đấu thầu.
2. [Bị loại vì mắc lỗi sơ đẳng, tính chuyên nghiệp của nhà thầu ở đâu](https://baodauthau.vn/bi-loai-vi-mac-loi-so-dang-tinh-chuyen-nghiep-cua-nha-thau-o-dau-post202856.html). Báo Đấu thầu.
3. [Sơ suất tính hợp lệ, nhà thầu mất cơ hội cạnh tranh](https://baodauthau.vn/so-suat-tinh-hop-le-nha-thau-mat-co-hoi-canh-tranh-post207730.html). Báo Đấu thầu.
4. [Thông tư 134/2026/TT-BTC: một số gói thầu chưa cập nhật quy định mới](https://baodauthau.vn/thong-tu-1342026tt-btc-mot-so-goi-thau-chua-cap-nhat-quy-dinh-moi-post209324.html). Báo Đấu thầu.
5. [Hồ sơ mời thầu điện tử gói bản quyền phần mềm](https://www.vista.gov.vn/vn-uploads/dau-thau/2025_07/e-hsmt-ban-quyen-pm.pdf). vista.gov.vn, 07/2025.
6. [ThauSo](https://thauso.vn/). Trang chủ, đọc ngày 24/12/2026.
7. [DauThau.info ra mắt AI tư vấn đấu thầu phiên bản mới](https://dauthau.asia/news/savefile/tin-tuc/dauthau-info-hop-tac-luatvietnam-vn-ra-mat-ai-tu-van-dau-thau-phien-ban-moi-1696.html). DauThau.info (tham khảo qua phần tóm tắt).
8. [Ứng dụng AI trong phân tích và viết hồ sơ dự thầu](https://tringhiatech.vn/vi/cau-chuyen-chuyen-doi-so/ung-dung-ai-trong-phan-tich-va-viet-ho-so-du-thau-sr85). Trí Nghĩa.
9. [Quản lý nhà nước về đấu thầu qua mạng: thách thức và cơ hội](https://www.quanlynhanuoc.vn/2026/12/01/quan-ly-nha-nuoc-ve-dau-thau-qua-mang-thach-thuc-va-co-hoi-trong-boi-canh-chinh-quyen-dia-phuong-hai-cap-tai-viet-nam/). Tạp chí Quản lý nhà nước, 01/12/2026.
