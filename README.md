# ClauseBid

Trợ lý kiểm chứng hồ sơ thầu cho nhà thầu (Track 1) và harness có kiểm chứng cho agent (Track 2).

- **ClauseBid** giúp nhà thầu tìm gói hợp với công ty, tìm điều khoản cần hỏi trong hồ sơ mời thầu, soạn và kiểm giấy tờ trước khi nộp. **Trợ lý** nối các bước đó lại, tự kiểm kết quả của mình và chỉ dừng khi cần người quyết định.
- **Harness** chỉ cho agent báo xong khi cổng kiểm lại từng điều kiện của đề và đều đạt.

Bản đề xuất: [tiếng Anh](docs/ClauseBid-Proposal-EN.md) và [tiếng Việt](docs/ClauseBid-Proposal.md). Tệp Word, PDF, slide và video chỉ lưu ở máy, không đưa lên kho; tệp Word và PDF dựng lại được từ hai nguồn này.

## Cài và chạy

Đã thử với Python 3.14 trên Windows; phiên bản khác chưa thử. Mở cửa sổ lệnh trong thư mục `clausebid`:

```powershell
.venv\Scripts\python -m clausebid.app
```

Trình duyệt mở tại http://127.0.0.1:8010. Nếu chưa có `.venv`, cài một lần:

```powershell
py -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
```

Mở lên là dùng được ngay, không cần đăng nhập.

So nghĩa bằng AI khi chưa có khóa VNPT (không bắt buộc, tải khoảng 130 MB một lần):

```powershell
.venv\Scripts\python -m pip install -r requirements-ai.txt
.venv\Scripts\python tools\get_model.py
```

## Thử nhanh

1. **Tìm gói**: gói thật do Báo Đấu thầu đăng, tự lấy tin mới mỗi ngày, xếp theo hồ sơ năng lực và nêu lý do. Bấm **Tải hồ sơ** để thêm gói với thông tin điền sẵn.
2. Thử Trợ lý: ở **Gói thầu**, thả cùng lúc ba tệp `data/samples/01-road-a.pdf`, `data/bids/guarantee-missing-words.pdf`, `data/bids/price-table-errors.xlsx`. Mở gói vừa tạo, khối **Trợ lý** ở thẻ **Tổng quan** nêu việc cần quyết và các tệp đã soạn. Có thể gõ thêm một việc, ví dụ “soạn thư gửi ngân hàng”.
   Hoặc bấm **Nạp 5 gói mẫu**, rồi mở gói “đường giao thông xã Mẫu A”.
3. Thẻ **Soát HSMT**: danh sách phát hiện cạnh trang gốc. Bấm **Đưa vào đề nghị làm rõ** ở hai mục, rồi tải bản Word ở thẻ **Đề nghị làm rõ**.
4. Thẻ **Hồ sơ dự thầu**: thử các mẫu thư bảo lãnh. Hai mẫu dựng lại vụ thật báo đã nêu: thiếu hai chữ “hoặc không” (Vĩnh Long) và thiếu câu cam kết cuối (Phú Thọ).
5. Vẫn ở thẻ đó, bấm **Chọn tệp** và tải `data/extra/guarantee-photo.jpg`. Thẻ **Trang ảnh** hiện ra để chép chữ từ ảnh.
6. Vẫn ở thẻ đó, thử mẫu bảng giá có lỗi, rồi tải thư bảo lãnh soạn sẵn bản Word ở cuối trang.
7. Thẻ **Chấm thử**: hồ sơ dừng ở vòng nào trong bốn vòng xét, lỗi nào còn sửa được sau khi đóng thầu, đơn vị có thể hỏi liên danh. Bấm nút thử bộ kiểm để cài lỗi vào bản sao của chính thư bảo lãnh vừa tải và xem bộ kiểm nêu ra bao nhiêu.
8. Thẻ **Đối thủ và giá**: ai từng trúng gói giống thế này, mức giảm thường gặp, dự báo đã đúng bao nhiêu lần. Nhập giá vốn và lãi tối thiểu ở mục **Phương án giá chào** để xem giá sàn và lãi còn lại ở từng mức giảm.
9. Thẻ **Tổng quan**, nạp bản sửa đổi `data/extra/road-a-revised.pdf`. Thẻ **Bản sửa đổi** chỉ ra từng câu và con số đổi.
10. **Kế hoạch**: lịch lùi từ ngày đóng thầu, các gói dùng trùng nhân sự hoặc thiết bị.
11. Với hồ sơ thật: thêm gói từ `data/public/vista-phanmem.pdf` (171 trang), mở **Đọc nhanh** và **Soát HSMT**.
12. **Văn bản pháp luật**, ô **Có văn bản sửa đổi mới?**: tải `data/extra/amendment-sample.txt` (văn bản giả lập), xem lại rồi lưu. Các luật kiểm dựa vào điều bị sửa sẽ bị khóa, gói đã dùng chúng cần soát lại. Mở khóa từng luật ở **Luật kiểm**. Xong thì bấm **Bỏ văn bản** để trả bảng hiệu lực về như cũ.

Với hồ sơ thật, điền ngày phát hành và ngày đóng thầu ở thẻ **Tổng quan**; các thông tin này thường không có trong tệp.

## Các màn hình

| Màn hình | Việc làm được |
| --- | --- |
| Việc cần làm | Số liệu chung, bước tiếp theo của từng gói, các mốc sắp tới |
| Tìm gói | Gói đang mời thầu xếp theo mức hợp với công ty; nhập bảng Excel hoặc dán thông báo mời thầu |
| Gói thầu | Tìm, lọc, xếp, thêm gói gồm nhiều tệp |
| Tổng quan | Trợ lý: việc cần quyết, tệp đã soạn, các bước đã làm, ô giao việc. Việc của gói, nạp bản sửa đổi, dấu kết quả để biết hai lần soát có giống nhau |
| Đọc nhanh | Chỉ phần riêng của gói, đã gạt chữ của mẫu ban hành |
| Hỏi hồ sơ | Hỏi bằng câu thường, trả lời kèm đoạn trích và trang; không thấy thì nói không thấy |
| Bản sửa đổi, Trang ảnh | Chỉ hiện khi gói có |
| Soát HSMT | Phát hiện cạnh trang gốc, căn cứ còn hiệu lực đúng ngày phát hành |
| Bảng đáp ứng | Mọi yêu cầu so với hồ sơ năng lực, đánh dấu từng việc, tải Excel |
| Đối thủ và giá | Nhà thầu có thể gặp, khoảng giảm giá, phương án giá chào theo giá vốn, các gói tương tự kèm link bài báo |
| Đề nghị làm rõ | Văn bản Word gửi chủ đầu tư |
| Hồ sơ dự thầu | So từng chữ thư bảo lãnh với mẫu đang có hiệu lực; kiểm đơn, liên danh, bảng giá; soạn thư bảo lãnh, giấy ủy quyền và văn bản đề nghị ngân hàng phát hành lại |
| Chấm thử | Xét theo bốn vòng của Điều 32 Nghị định 214/2025, gợi ý đơn vị liên danh, thử bộ kiểm trên chính thư bảo lãnh. Vòng kỹ thuật chỉ liệt kê điều kiện để người xem |
| Kế hoạch | Lịch lùi, trùng nguồn lực giữa các gói, tổ hợp gói nên làm, xuất lịch `.ics` |
| Thị trường | Thống kê kết quả thầu, thêm bảng kết quả của công ty |
| Hồ sơ năng lực | Doanh thu, hợp đồng, nhân sự, thiết bị, chứng chỉ |
| Văn bản pháp luật | Trạng thái từng văn bản; thêm, sửa, bỏ văn bản |
| Luật kiểm | Soạn, chạy thử, duyệt, tắt, mở khóa luật |

## Tài liệu nhận vào

| Loại | Cách đọc |
| --- | --- |
| PDF có chữ, Word `.docx`, TXT | Đọc thẳng. Ảnh chèn trong Word được báo là chưa đọc |
| Excel `.xlsx`, `.xlsm`, CSV | Mỗi trang tính là một trang. Ô công thức chưa lưu kết quả được báo lại |
| PDF scan, ảnh PNG, JPG, WebP, BMP, TIFF, chữ viết tay | SmartReader nếu đã có khóa. Chưa có thì người dùng chép chữ cạnh ảnh gốc |
| `.doc`, `.xls`, `.heic` | Chưa nhận. Công cụ chỉ cách lưu lại sang định dạng nhận được |

Chữ lấy từ ảnh luôn ghi ai đọc, và phát hiện dựa trên nó không bao giờ ở mức “Đã xác định”. Trang chưa đọc được ghi là **chưa kiểm**, không coi là đạt.

## Đăng nhập (đang tắt)

Mặc định không có đăng nhập và chỉ máy đang chạy mở được. Khi cần nhiều người dùng chung, đặt `CLAUSEBID_LOGIN=1` trong `.env` rồi khởi động lại: lần đầu mở sẽ yêu cầu tạo tài khoản quản trị, có bốn vai trò (Quản trị, Người duyệt, Nhân viên hồ sơ, Chỉ xem), và nhật ký ghi tên người làm. Dùng qua mạng nội bộ thì xem thêm `CLAUSEBID_HOST` và `CLAUSEBID_HTTPS` trong `.env.example`. Quên mật khẩu quản trị: `.venv\Scripts\python -m clausebid.app reset-password <tên đăng nhập>`.

## Bổ sung luật

- **Văn bản:** tải toàn văn, công cụ điền sẵn số hiệu, ngày hiệu lực và các điều bị sửa; bạn xem lại rồi lưu. Luật kiểm dựa vào điều bị sửa tự khóa vào ngày văn bản có hiệu lực.
- **Luật kiểm:** soạn bằng cụm từ, không cần viết mã. Bản nháp phải qua ví dụ tự kiểm, trích dẫn khớp với toàn văn (nếu đã nạp) và được duyệt mới chạy.
- Phần người dùng thêm nằm trong `var/`; bộ gốc ở `rules/` và `data/` không bị ghi đè.
- **Văn bản mới:** mỗi ngày công cụ đọc danh sách trên Cổng văn bản Chính phủ và Công báo, văn bản về đấu thầu chưa có trong bảng thì hiện ở mục **Văn bản mới cần xem**. Bấm **Đọc và điền sẵn** để tải toàn văn; chỉ thành căn cứ soát sau khi bạn lưu.

## Tự cập nhật

| Nguồn | Lấy gì | Ghi chú |
| --- | --- | --- |
| baodauthau.vn | Gói đang mời thầu | Giữ dữ kiện và liên kết, không giữ bài. Bài không ghi giá hoặc ngày thì để trống |
| vanban.chinhphu.vn | Luật, nghị định, thông tư mới | Đăng trong ngày; tệp thường là bản ký số, có khi chỉ là ảnh |
| congbao.chinhphu.vn | Cùng loại văn bản | Đăng chậm hơn, có tệp Word và ngày hiệu lực |

Cả ba trang cho phép đọc tự động theo `robots.txt` (kiểm ngày 25/12/2026). Mỗi lượt khoảng nửa phút, có nghỉ giữa hai lần gọi, không gửi dữ liệu của công ty đi. Tắt bằng ô **Tự cập nhật mỗi ngày** hoặc đặt `CLAUSEBID_OFFLINE=1`. Mã ở `clausebid/tender/feed.py`, dữ liệu lấy về nằm trong `var/tu-dong/`.

Giao diện viết bằng HTML, CSS và JavaScript thuần, không cần bước build và không tải gì từ Internet. Chữ dùng phông IBM Plex Sans đóng kèm (giấy phép OFL, `static/fonts/LICENSE.txt`), chỉ bốn cỡ 22, 16, 14, 12 px khai báo ở đầu `static/app.css`. Track 2 chạy qua dòng lệnh, không có giao diện.

## Bật mô hình

Chép `.env.example` thành `.env` rồi điền khóa của VNPT AI. Điền dịch vụ nào thì dịch vụ đó bật; trang **Hướng dẫn** cho biết cái nào đang chạy.

| Dịch vụ | Dùng để | Khi chưa có khóa |
| --- | --- | --- |
| Mô hình ngôn ngữ | Trả lời câu hỏi, đề cử điều khoản cho luật kiểm | Dùng mẫu câu và trích nguyên văn |
| Embedding | So nghĩa khi tìm gói và khi hỏi hồ sơ | multilingual-e5-small tại máy nếu đã tải, nếu không thì so từ |
| SmartReader | Đọc trang quét, ảnh, bảng | Người dùng chép chữ cạnh ảnh |
| SmartVoice | Đọc tóm tắt, hỏi bằng giọng nói | Tắt |
| SmartBot | Trả lời thay khi chưa có mô hình ngôn ngữ | Tắt |

Mô hình chỉ đề cử. Kết luận do quy tắc tất định đưa ra. Khi bật, **nội dung điều khoản được gửi tới VNPT**; họ tên sau danh xưng, số định danh, điện thoại, email và số tài khoản được che trước khi gửi. Ảnh gửi SmartReader và âm thanh thì chưa che được.

## Trợ lý

Vòng làm việc: lập kế hoạch, gọi một trong 12 công cụ, tự kiểm, làm lại khi tệp thay đổi, rồi chuyển người. Mã ở `clausebid/tender/agent.py`.

- Không nộp thầu, không gửi thư, không duyệt, không xóa. Mỗi lượt tối đa 24 bước và 90 giây.
- Chưa có khóa VNPT thì kế hoạch theo thứ tự định sẵn. Có khóa thì mô hình được đổi thứ tự và nêu lý do, không được thêm công cụ, và không thấy chữ của tài liệu khi lập kế hoạch.
- Câu trong tài liệu nhằm điều khiển AI bị chặn ở `clausebid/core/shield.py` trước khi gửi mô hình. Thử với `data/extra/hidden-instruction.pdf`.

## Track 2

```bash
python -m clausebid.harness --task task.txt --workdir /app --out /app/output --log /tmp/clausebid-log
```

`--no-gate` chạy cấu hình không có cổng để so sánh. `--allow-host` cho phép máy chủ dịch vụ của nhiệm vụ.

## Kiểm tra và dựng tài liệu

```powershell
.venv\Scripts\python tests\run_all.py       # 389 bài kiểm
.venv\Scripts\python bench\eval_real.py     # hồ sơ thật và lỗi thật do báo chỉ ra
.venv\Scripts\python bench\eval_letter.py   # thư bảo lãnh bị bỏ từng chữ
.venv\Scripts\python bench\eval_selftest.py # cài lỗi vào 16 thư theo tên gói thật rồi đếm số lỗi nêu ra
.venv\Scripts\python bench\eval_ai.py       # tìm gói, và vì sao quy tắc cần thêm mô hình ngôn ngữ
.venv\Scripts\python bench\eval_llm.py       # soát điều khoản có và không có mô hình, cần llama-server chạy tại máy, xem đầu tệp
.venv\Scripts\python bench\eval_rules.py    # precision và recall trên bộ câu tự soạn
.venv\Scripts\python bench\run_samples.py   # kết quả trên toàn bộ dữ liệu mẫu
```

Kết quả đo ngoại tuyến. Qwen3.5 4B chỉ thay thế tạm cho mô hình của VNPT; các dòng không ghi mô hình là chạy không có mô hình:

| Phép đo | Kết quả |
| --- | --- |
| 7 hồ sơ mời thầu thật, 845 trang: trích đủ yêu cầu | 70/71 |
| Cùng bộ đó: trích đúng; báo nhầm vi phạm | 70/70; 0 |
| Lỗi thật báo nêu, tập giữ riêng: giấy phép bán hàng, uy tín, hợp đồng tương tự, nguồn lực | 21/21, 17/17, 25/35, 1/1 |
| Hỏi hồ sơ: trả lời đúng; từ chối đúng khi hồ sơ không có | 22/22; 28/28 |
| Tìm gói, 100 lần thử, gói đúng nằm trong 10 trên 60 gói: ghép tất cả, chỉ địa phương và quy mô, chỉ so từ, chỉ so nghĩa, ngẫu nhiên | 66, 66, 41, 39, 17 |
| 272 thư bảo lãnh bị bỏ một chữ “hoặc, không, từ, chối, phải”: báo lỗi; chuyển người xem; lọt | 264; 8; 0 |
| 2.284 thư bị bỏ một chữ bất kỳ trong phần cam kết: báo lỗi; chuyển người xem; ghi chú chữ phụ; không báo | 1.740; 376; 156; 12 |
| Tên bên mời thầu, tên gói, tên nhà thầu của 16 gói thật: bỏ một chữ; sai dấu một chữ | báo lỗi 1.364/1.364; 1.055/1.055 |
| 112 thư viết khác cách nhưng đủ ý, hoặc ghi đúng tên: báo nhầm | 0 |
| Tự thử trên 16 thư theo tên gói thật, 1.671 lỗi cài vào: báo lỗi; chuyển người xem; lọt; báo nhầm trên 80 cách viết vô hại | 1.622; 49; 0; 0 |
| Gợi ý liên danh, kiểm ngược 172 gói: đơn vị được gợi ý trúng tiếp gói đủ cỡ; chọn ngẫu nhiên trong đơn vị từng trúng gói đủ cỡ | 135/853 (15,8%); 7,3% |
| Cùng phép thử: liên danh thật có thành viên nằm trong gợi ý | 6/113 |
| Trợ lý trên 7 hồ sơ thật: số bước, số tệp soạn, số việc còn lại, giây | 7 đến 9; 3 đến 5; 2 đến 7; 1 đến 3,5 |
| Tìm văn bản mới: giấu 5 văn bản đã biết rồi cho tự tìm trong 266 văn bản | thấy 4, đề xuất thừa 0; 1 văn bản cũ hơn khoảng danh sách hiển thị |
| Bộ câu tự soạn, chỉ quy tắc: cảnh báo đúng; phát hiện vi phạm | 17/17; 17/32 |
| 32 câu mới (`bench/labels-fresh.yaml`), chỉ quy tắc: phát hiện; nhắc thừa | 0/16; 0/16 |
| 32 câu mới, thêm Qwen3.5 4B chạy tại máy, tính cả mức “Chưa chắc”: phát hiện; nhắc thừa | 15/16; 4/16 |
| 32 câu mới, chỉ tính cảnh báo đã qua cổng kiểm chứng: phát hiện; nhắc thừa | 3/16; 0/16 |
| 7 câu hồ sơ thật báo nêu: chỉ quy tắc; thêm mô hình | 4/7; 7/7 |
| 62 điều khoản từ 7 hồ sơ thật, không có vi phạm đã biết, thêm mô hình: nhắc thừa | 10/62 |
| Dự báo đối thủ, kiểm ngược 192 gói: nhà thầu trúng nằm trong 8 tên | 30/192, tính riêng nhà thầu từng xuất hiện: 30/57 |
| Khoảng giảm giá 80% chứa đúng kết quả | 135/177 |

Trong phép thử tìm gói, phần đóng góp chính là địa phương và quy mô; so nghĩa bằng mô hình nhỏ chưa hơn so từ. Nhãn yêu cầu và bộ câu do tác giả tự gán, chưa có chuyên gia duyệt. Thư bảo lãnh trong phép đo là lỗi tạo có hệ thống từ mẫu, không phải thư ngân hàng thật. Bảy hồ sơ này cũng được dùng khi sửa bộ trích, nên hồ sơ mới có thể cho kết quả thấp hơn.

Dựng lại bản đề xuất (cần Chrome hoặc Edge; có Microsoft Word thì xuất thêm PDF):

```powershell
.venv\Scripts\python tools\build_figures.py
.venv\Scripts\python tools\build_docx.py docs\ClauseBid-Proposal.docx docs\ClauseBid-Proposal-EN.md docs\ClauseBid-Proposal.md
```

## Đưa lên máy chủ

`Dockerfile` đóng gói bản web và bật đăng nhập. Tạo tài khoản quản trị đầu tiên bằng `python -m clausebid.app create-admin <tên đăng nhập>`. Đặt sau HTTPS, gắn ổ đĩa bền cho `var/`, truyền khóa qua biến môi trường. **Chưa build thử** vì máy phát triển không có Docker.

## Giả định và giới hạn

| Phần | Trạng thái |
| --- | --- |
| API VNPT | **Chưa gọi thật dịch vụ nào.** Viết theo tài liệu công bố, thử bằng máy chủ giả. Sửa ở `clausebid/core/vnpt.py` |
| Giọng nói, chữ viết tay | Chưa thử với bản ghi âm và ảnh chữ viết tay thật |
| Docker | `Dockerfile` và `Dockerfile.harness` **chưa build thử** |
| Gói đang mời thầu | 64 gói có sẵn, thêm gói tự lấy từ Báo Đấu thầu; nhiều gói báo không ghi giá và ngày đóng. Trang đổi cấu trúc thì phải sửa bộ đọc. Không lấy tự động từ Hệ thống mạng đấu thầu quốc gia vì ô tìm kiếm có captcha |
| Bộ luật có sẵn | 8 luật kiểm, 16 văn bản theo dõi. Chưa có chuyên gia duyệt |
| Kết quả thầu có sẵn | 292 gói từ bài công khai của Báo Đấu thầu, chủ yếu xây lắp. Đây là gói báo chọn đăng, không phải toàn thị trường |
| Dự báo đối thủ, phương án giá chào | Đếm từ gói đã có kết quả, không phải xác suất trúng thầu. Giá vốn do người dùng nhập, không lưu và không ghi nhật ký |
| Mẫu thư bảo lãnh, giấy ủy quyền | Chọn theo ngày phát hành: Thông tư 168/2026 từ 14/11/2026, trước đó là Thông tư 79/2025. Câu chữ theo Thông tư 134/2026 (gói phát hành từ 09/09 đến 13/11/2026) chưa đối chiếu. Hồ sơ mời thầu có mẫu riêng thì dùng mẫu đó |
| Kiểm bảng giá, so bản sửa đổi | Mới thử với tệp tự tạo |
| Lịch nghỉ lễ | `data/holidays.yaml` có ngày giả định, ảnh hưởng hạn đề nghị làm rõ |
| Dữ liệu mẫu | Gói Mẫu A đến E là hư cấu, tạo bằng `data/make_samples.py`. Hồ sơ trong `data/public/` là thật, nguồn ở `sources.yaml` |

Công cụ hỗ trợ rà soát, không thay ý kiến pháp lý. “Không có phát hiện” không có nghĩa là hồ sơ hợp lệ.

## Giấy phép thành phần mã nguồn mở

| Thành phần | Giấy phép |
| --- | --- |
| PyMuPDF | AGPL 3.0 hoặc giấy phép thương mại của Artifex. Bản thương mại phải mua giấy phép hoặc thay thư viện |
| python-docx, openpyxl, FastAPI, PyYAML, markdown-it-py, pytest, onnxruntime | MIT |
| uvicorn, httpx, NumPy | BSD 3 điều khoản (NumPy kèm vài giấy phép tương thích) |
| python-multipart, tokenizers | Apache 2.0 |
| Mô hình multilingual-e5-small | MIT |
| Phông IBM Plex Sans | OFL |

## Cấu trúc

```text
clausebid/core/       sổ bằng chứng, cổng ba tầng, ngân sách, nhật ký, gateway
clausebid/tender/     đọc hồ sơ, luật kiểm, hiệu lực văn bản, năng lực, kiểm và soạn hồ sơ dự thầu,
                     kết quả thầu, kế hoạch, so bản sửa đổi, trợ lý
clausebid/harness/    vòng chạy agent, hợp đồng, công cụ, chính sách
clausebid/app/        máy chủ và giao diện
  auth.py                tài khoản và vai trò, chỉ dùng khi bật đăng nhập
  static/app.css         kiểu dáng
  static/js/app.js       định tuyến và sự kiện
  static/js/api.js       mọi lời gọi máy chủ
  static/js/ui.js        nhãn, ngày, tiền, thông báo
  static/js/views/       mỗi màn hình một tệp
rules/               luật kiểm YAML kèm ví dụ tự kiểm
data/                luật, mẫu ban hành, kết quả thầu, hồ sơ thật, dữ liệu mẫu
bench/  tests/       phép đo và test
tools/               dựng bản đề xuất, tải mô hình, dựng dữ liệu luật, mẫu và kết quả thầu
docs/                bản đề xuất và hình
```

Gói mẫu có ngày cố định quanh tháng 12/2026. Khi chúng đã đóng thầu, dời ngày bằng `.venv\Scripts\python data\make_samples.py 30` rồi nạp lại mẫu.

Dữ liệu chạy, gồm cả văn bản và luật đã thêm, nằm ở `var/`. Sao lưu thư mục này; xóa nó là làm lại từ đầu.
