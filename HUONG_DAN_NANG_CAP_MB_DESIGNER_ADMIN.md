# HƯỚNG DẪN BẢN NÂNG CẤP — THIỆP CƯỚI NHÀ YẾN

Ngày cập nhật: 11/11/2026. Đây là **bản sao hoàn chỉnh trong thư mục riêng**, không ghi đè dự án gốc.

## 1. Cài đặt / chạy (Windows 10)

1. Giữ nguyên thư mục web cũ; giải nén file ZIP mới ra thư mục mới `THIEPCUOINHAYEN_NANG_CAP_20261111`.
2. Tắt server web cũ đang dùng cổng 8000 (nếu có). Mở thư mục mới, nhấp đúp `CHAY_NGAY.bat` (hoặc trong CMD: `cd /d "D:\duong-dan\THIEPCUOINHAYEN_NANG_CAP_20261111"`, sau đó gõ `python app.py`).
3. Mở `http://127.0.0.1:8000`.
4. Đăng nhập Admin bằng tài khoản Admin **đã có trong database.sqlite được cung cấp**. Vào `/admin` → **Bảo mật tài khoản Admin** để đổi ngay mật khẩu trước khi đưa web lên mạng.
5. Bản ZIP giữ nguyên dữ liệu `database/database.sqlite`, `storage/`, `data/`, các file mẫu, ảnh, nhạc, và các chức năng cũ của bản ZIP em gửi. Các cột và bảng mới được bổ sung tự động khi chạy.

**Lưu ý về dữ liệu:** Đây là bản sao dữ liệu tại thời điểm file ZIP gốc được gửi, không tự đồng bộ những đơn phát sinh sau đó trên thư mục web cũ. Nếu đang vận hành bản cũ, sao lưu database và storage trước khi chuyển sang bản mới; không mở hai bản phục vụ cùng một đơn rồi mong dữ liệu tự gộp.

## 2. MB Bank — QR có số tiền chính xác

- Ngân hàng: **MB Bank** (mã BIN 970422).
- Số tài khoản nhận: **0364778330002**.
- Chủ tài khoản: **TRAN NGOC MAN**.
- Khách đăng ký/đăng nhập tại `/login`, vào `/account/topup`.
- Nhập số tiền theo đơn vị **đồng (VND)**: nhập `100` → QR ghi **100đ**; nhập `100000` → **100.000đ**. Không có phép nhân 1.000 hoặc tự làm tròn. Số tiền từ 1đ đến 999.999.999đ được web cho phép; **ngân hàng có thể áp dụng hạn mức riêng**.
- Mỗi lần mở trang, web sinh **một nội dung chuyển khoản riêng** (ví dụ `NY...`) để Admin đối chiếu. Không thay đổi nội dung khi chuyển tiền.
- Ảnh QR động sử dụng Quick Link của **VietQR** tại `img.vietqr.io`; trình duyệt cần Internet để lấy ảnh QR. Nếu dịch vụ ảnh không tải, khách vẫn có thể sao chép số tài khoản, số tiền và nội dung chuyển khoản để nhập thủ công.
- Sau khi chuyển tiền, khách gửi biểu mẫu số tiền/người gửi/mã giao dịch/biên lai. Yêu cầu có trạng thái **chờ duyệt**, số dư **không** tự tăng.
- Admin vào `/admin` → **Duyệt chuyển khoản**, so khớp sao kê MB Bank **đúng người nhận, số tiền, nội dung, và giao dịch thực tế**; nhập **mã giao dịch thật trên sao kê** rồi bấm duyệt. Web không cộng tiền nếu mã này đã được duyệt trước đó. Có thể từ chối yêu cầu.
- **Chưa kết nối API/sao kê MB Bank.** QR chỉ điền thông tin chuyển khoản. Web không tự nhận biết đã chuyển tiền thành công, và không tự duyệt.

## 3. Tài khoản Designer độc lập và phân công

1. Admin vào `/admin` → **Tài khoản Designer**, nhập họ tên, username, mật khẩu (ít nhất 8 ký tự) → **Tạo tài khoản Designer**.
2. Admin có thể khóa/mở khóa nhân viên, đặt lại mật khẩu (phiên đăng nhập cũ bị hủy).
3. Admin vào **Phân công & duyệt thiết kế**, chọn đơn và nhân viên → **Giao đơn**. Không giao trực tiếp đơn đang là **Mẫu chính**; tạo **Mẫu phụ** trước để tránh sửa hỏng bản nguồn.
4. Nhân viên đăng nhập `/login` với tài khoản riêng, mở `/designer`. Tài khoản Designer **chỉ xem/chỉnh đơn được Admin giao**; không tạo đơn mới, không xóa đơn, không đặt mẫu chính, không xuất link giao khách, không truy cập quản trị và không duyệt/cộng tiền.
5. Nhân viên chỉnh thiệp bằng editor/preview/ảnh/nhạc đã có, lưu rồi bấm **Gửi Admin duyệt thiết kế**. Khi chờ duyệt hoặc đã duyệt, nhân viên không được sửa đơn cho đến khi Admin yêu cầu sửa.
6. Admin bấm **Duyệt thiết kế** hoặc **Yêu cầu sửa** (kèm ghi chú). Chỉ Admin được thực hiện.
7. Dashboard Admin có số đơn **đã giao, đang làm, chờ duyệt, đã duyệt** theo từng tài khoản, mã đơn/mẫu và **lịch sử công việc**. Lịch sử giao, nộp, duyệt, chuyển đơn vẫn được lưu sau khi thu hồi/chuyển nhân viên.

**Tài khoản Designer thử nghiệm cũ trong database:** nếu không muốn dùng nữa, Admin vào mục nhân viên và bấm **Khóa**. Bản nâng cấp không tự tạo thêm tài khoản Designer thử nghiệm mới khi khởi tạo cơ sở dữ liệu.

## 4. Những chức năng cũ vẫn giữ

- Trang khách, đăng ký/đăng nhập, ví khách hàng, xem mẫu và gửi yêu cầu.
- Bộ 5 mẫu thiệp, các hiệu ứng, ảnh/nhạc, chỉnh chữ, tự lưu, kéo/zoom ảnh, AI, khách xem thiệp, tạo link/QR thiệp cưới.
- Cấu trúc và dữ liệu SQLite cũ; chỉ bổ sung cột bảng cần thiết, không xóa đơn hay mẫu có sẵn.
- Khu Admin cũ vẫn xem khách, giao dịch, điều chỉnh số dư; chức năng mới gắn thêm.
- Tất cả người dùng vẫn dùng **một trang đăng nhập** và phân quyền trên server.

## 5. Kiểm thử đã chạy trên bản sao dữ liệu

- Khởi tạo và nâng cấp DB hai lần: không xóa 4 đơn, 4 user, 1 yêu cầu nạp tiền, giao dịch và ảnh có sẵn của bản nguồn.
- Nhân viên chỉ nhìn thấy đơn được giao và bị chặn HTTP 403 ở các URL Admin, sửa đơn khác, xóa, xuất link và tạo mẫu chính.
- Quy trình giao → nộp → Admin duyệt; khóa tài khoản có hiệu lực với phiên đăng nhập cũ.
- Nạp **100đ**: không tự tăng ví; Admin duyệt thì tăng đúng **100đ**, duyệt lần hai không cộng nữa.
- Một mã sao kê đã duyệt không thể dùng để duyệt một yêu cầu khác.
- Script QR cập nhật 100đ → 100.000đ, không hiển thị mã QR cho giá trị không hợp lệ.
- Lịch sử một nhân viên vẫn còn sau khi thu hồi đơn.

## 6. An toàn triển khai

- Khi chạy công khai, hãy cấu hình HTTPS, sao lưu SQLite + thư mục `storage`, đổi mật khẩu Admin mặc định và khóa tài khoản thử nghiệm nếu không dùng. Bản web hiện dùng máy chủ HTTP Python cũ, chưa được kiểm định bảo mật toàn diện cho môi trường Internet công cộng.
- Không dựa riêng vào ảnh biên lai hoặc thông báo khách gửi để cộng tiền. Cần đối chiếu sao kê MB Bank thật trước khi duyệt.
