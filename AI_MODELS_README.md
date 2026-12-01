# Hệ thống AI cục bộ Nhà Yến – OpenCV + KNN

Bản này chỉ mở rộng phần AI, không thay đổi luồng tài khoản, designer, mẫu thiệp, QR, nhạc, xuất link hay database đơn hàng.

## 1. KNN tư vấn mẫu

- Mô hình: `KNeighborsClassifier` của scikit-learn.
- Dữ liệu: `data/knn_training.json` gồm 100 hồ sơ ban đầu.
- Hồ sơ 5 mẫu: `data/template_profiles.json`.
- Phản hồi tư vấn: `data/approved_feedback.json`.
- 7 đặc trưng: phong cách, màu, số ảnh, họa tiết, kiểu chữ, phần nổi bật, hiệu ứng.
- Kết quả: xếp hạng đủ 5 mẫu, hiển thị Top 3, phần trăm thống nhất, lý do phù hợp và điểm cần cân nhắc.
- Nếu scikit-learn chưa sẵn sàng, hệ thống dùng KNN Python dự phòng để chat không bị trắng.

Phản hồi của khách được lưu trạng thái `pending`. Chỉ dòng có `status: "approved"` mới được tự đưa vào dữ liệu huấn luyện ở lần chạy tiếp theo.

## 2. OpenCV kiểm tra ảnh

Không dùng nhận diện khuôn mặt. Mô hình kiểm tra:

- Kích thước và hướng ảnh.
- Điểm chất lượng 0–100.
- Độ nét, độ sáng, tương phản và nhiễu.
- Vùng tối mất chi tiết và vùng sáng bị cháy.
- Màu chủ đạo và mẫu thiệp phù hợp.
- Gợi ý cắt theo khung 12×17, bìa 18×13, vuông và story 9×16.
- Phát hiện ảnh trùng hoặc gần trùng khi chọn nhiều ảnh.

## 3. API mới

- `GET /api/ai/status`
- `POST /api/ai/analyze-image` – tương thích code cũ.
- `POST /api/ai/analyze-images` – phân tích nhiều ảnh và tìm ảnh trùng.
- `POST /api/ai/recommend-template`
- `POST /api/ai/compare-templates`
- `POST /api/ai/calculate-price`
- `POST /api/ai/feedback`

## 4. Các file AI

```text
ai/
├── data_store.py
├── feedback_manager.py
├── image_analyzer.py
├── knn_model.py
├── price_engine.py
└── recommendation_engine.py

data/
├── approved_feedback.json
├── knn_training.json
└── template_profiles.json
```

`ai_models.py` được giữ làm lớp tương thích để code cũ vẫn import bình thường.

## 5. Cài thư viện

```bat
py -m pip install -r requirements.txt
py app.py
```

Trên Render cần Clear build cache & deploy sau khi cập nhật `requirements.txt`.
