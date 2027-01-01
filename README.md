# Trang chỉ báo

Tự sàng lọc cổ phiếu (thanh khoản, P/B, xu hướng) kèm chấm bi khung ngày, tuần, tháng rồi đăng lên GitHub Pages dưới dạng đã mã hóa. Phải có mật khẩu mới xem được.

- `tao_du_lieu.py` tải giá và tính, `khoa.mjs` mã hóa, `trang/` là trang xem.
- Hai secret bắt buộc: `DANH_SACH` (các mã, cách nhau bằng dấu phẩy) và `MAT_KHAU` (từ 12 ký tự, nên dài hơn).
- Hai secret tùy chọn: `MA_THEM` (mã khác, xem ở nút Mọi mã) và `NHAN_DINH` (câu tóm tắt đã nén).
- Đổi danh sách hoặc mật khẩu: sửa secret rồi chạy lại workflow "Cap nhat chi bao".
- Ngày nghỉ giao dịch thêm vào `ngay_nghi.txt`.

Kết quả để theo dõi vùng giá, không phải khuyến nghị mua bán.
