# 🎯 Hệ Thống Chấm Công Nhận Diện Khuôn Mặt

> Đề tài khóa luận tốt nghiệp — Đại học Đà Nẵng  
> Ngành: Công nghệ Thông tin

---

## 📋 Giới thiệu

Hệ thống chấm công tự động sử dụng công nghệ nhận diện khuôn mặt, tích hợp kiểm tra chống giả mạo (Anti-Spoofing) và ghi nhận vị trí GPS. Hệ thống hỗ trợ hai giao diện: ứng dụng di động Flutter (Android/iOS).

---

## ✨ Tính năng chính

| Tính năng              | Mô tả                                    |
| Phát hiện khuôn mặt    | Haar Cascade (OpenCV)                    |
| Nhận diện danh tính    | LBPH Face Recognizer                     |
| Chống giả mạo          | SVM + LBP Texture Analysis               |
| Vị trí GPS             | Tích hợp tọa độ khi chấm công            |
| Mobile App             | Flutter (Android + iOS)                  |
| Cơ sở dữ liệu          | SQLite lưu trữ lịch sử chấm công         |
| Báo cáo                | Xem theo ngày/tháng, xuất CSV            |

---

## 🏗️ Kiến trúc hệ thống

## 🚀 Hướng dẫn cài đặt

### Yêu cầu hệ thống

- Python 3.8+
- Flutter 3.0+
- Android SDK (để build Android)

### Backend Python

```bash
# 1. Clone project
cd face_attendance

# 2. Cài thư viện
pip install opencv-python opencv-contrib-python flask requests \
            numpy pillow scikit-learn imutils scipy

# 3. Đăng ký khuôn mặt nhân viên
python modules/03a_register_face.py --name TenNhanVien

# 4. Train model nhận diện
python modules/03b_face_recognition.py --train

# 5. (Tùy chọn) Train Anti-Spoofing
python modules/04a_collect_spoof_data.py --type real
python modules/04a_collect_spoof_data.py --type fake
python modules/04b_anti_spoofing.py --train

# 6. Chạy server
python app.py
```

### Flutter App

```bash
cd flutter_app

# Cài dependencies
flutter pub get

# Chạy trên thiết bị Android
flutter run

# Build APK
flutter build apk --release
```

---

## 📱 Hướng dẫn sử dụng

### Chạy hệ thống hàng ngày

**Chấm công qua điện thoại (cùng WiFi):**
```bash
# Terminal 1: Chạy server
python app.py

```
Mở app Flutter → Cài đặt → Nhập URL trên server→ Chấm công

### Quản lý dữ liệu

```bash
# Xem báo cáo hôm nay
python utils/database.py --report today

# Xem tổng hợp tháng
python utils/database.py --report month

# Xuất CSV
python utils/database.py --export

# Danh sách nhân viên
python utils/database.py --list

# Thêm nhân viên mới
python modules/03a_register_face.py --name TenMoi
python modules/03b_face_recognition.py --train
```

---

## 🔌 API Endpoints

| Method | Endpoint                 | Mô tả                 |
| GET    | `/api/status`            | Kiểm tra server       |
| POST   | `/api/checkin`           | Chấm công (ảnh + GPS) |
| POST   | `/api/register`          | Đăng ký khuôn mặt mới |
| GET    | `/api/attendance/today`  | Danh sách hôm nay     |
| GET    | `/api/attendance/month`  | Tổng hợp tháng        |
| GET    | `/api/employees`         | Danh sách nhân viên   |
| DELETE | `/api/attendance/delete` | Xóa bản ghi           |
| POST   | `/api/reload`            | Reload model          |

### Ví dụ gọi API chấm công

```json
POST /api/checkin
{
  "image"    : "<base64 string>",
  "latitude" : 16.06778,
  "longitude": 108.22083,
  "address"  : "Đại học Đà Nẵng",
  "city"     : "Đà Nẵng"
}
```

**Response thành công:**
```json
{
  "success"   : true,
  "name"      : "Nguyen Van A",
  "time_in"   : "08:30:15",
  "date"      : "20/04/2026",
  "confidence": 42.3,
  "address"   : "Đại học Đà Nẵng",
  "message"   : "Chấm công thành công lúc 08:30:15"
}
```

---

## ⚙️ Cấu hình hệ thống

Chỉnh sửa `utils/config.py`:

```python
"threshold_lbph": 139,

# Cooldown chấm công (giây)
"cooldown_seconds": 60,

# Vị trí cố định (nếu không dùng GPS)
LOCATION = {
    "use_fixed" : True,
    "latitude"  : 16.07397,
    "longitude" : 108.21042,
    "address"   : "Đại học Đà Nẵng",
    "city"      : "Đà Nẵng",
}
```

---

## 🛠️ Công nghệ sử dụng

### Backend
| Thư viện     | Phiên bản | Mục đích                      |
| Python       | 3.8+      | Ngôn ngữ chính                |
| OpenCV       | 4.x       | Xử lý ảnh, Haar Cascade, LBPH |
| Flask        | 3.x       | REST API Server               |
| scikit-learn | 1.x       | SVM Anti-Spoofing             |
| SQLite3      | Built-in  | Cơ sở dữ liệu                 |
| NumPy        | 2.x       | Xử lý ma trận                 |
| Pillow       | 10.x      | Hiển thị tiếng Việt           |

### Frontend
| Công nghệ        | Mục đích                 |
| Flutter (Dart)   | Mobile App Android/iOS   |
| HTML5/CSS3/JS    | Web App trên trình duyệt |
| Geolocation API  | Lấy GPS từ trình duyệt   |
| MediaDevices API | Truy cập camera          |

### Công cụ hỗ trợ
| Công cụ         | Mục đích          |
| ip-api.com      | IP Geolocation    |
| Nominatim (OSM) | Reverse geocoding |

---

## 📊 Cơ sở dữ liệu

### Bảng `employees`
| Cột        | Kiểu        | Mô tả         |
| id         | INTEGER PK  | Khóa chính    |
| name       | TEXT UNIQUE | Tên nhân viên |
| department | TEXT        | Phòng ban     |
| created_at | TEXT        | Ngày tạo      |

### Bảng `attendance`
| Cột           | Kiểu       | Mô tả              |
| id            | INTEGER PK | Khóa chính         |
| name          | TEXT       | Tên nhân viên      |
| date          | TEXT       | Ngày (DD/MM/YYYY)  |
| time_in       | TEXT       | Giờ vào (HH:MM:SS) |
| confidence    | REAL       | Độ tin cậy LBPH    |
| latitude      | REAL       | Vĩ độ GPS          |
| longitude     | REAL       | Kinh độ GPS        |
| address       | TEXT       | Địa chỉ            |
| city          | TEXT       | Thành phố          |
| location_type | TEXT       | gps / ip / fixed   |

---

## 🔒 Bảo mật

- **Anti-Spoofing:** Phát hiện ảnh giả bằng SVM + LBP Texture
- **Cooldown:** Ngăn chấm công trùng lặp trong vòng 60 giây
- **Admin Panel:** Bảo vệ bằng mật khẩu (mặc định: `admin123`)

> ⚠️ **Lưu ý:** Đổi mật khẩu admin trong `lib/screens/admin_screen.dart` trước khi deploy thực tế.

---

## 📈 Kết quả thực nghiệm

| Tiêu chí                               | Kết quả        |
| Độ chính xác nhận diện (cùng thiết bị) | ~85-95%        |
| Tốc độ xử lý mỗi request               | < 500ms        |
| FPS trên Desktop (CPU)                 | 18-27 FPS      |
| Anti-Spoofing (ảnh in/màn hình)        | Phát hiện được |

---

## 👨‍💻 Tác giả

- **Sinh viên:** Lê Trung Tiến  
- **Trường:** Đại học Đà Nẵng  
- **Ngành:** Công nghệ Thông tin  
- **Năm:** 2026
