# 🎥 Smart Camera — Hệ thống Camera Giám Sát Thông Minh

> **Hệ thống nhận diện khuôn mặt thời gian thực** tích hợp AI, cảnh báo người lạ qua push notification và quản lý khuôn mặt qua ứng dụng di động Flutter.

---

## 📋 Mục lục

1. [Giới thiệu](#-giới-thiệu)
2. [Kiến trúc hệ thống](#-kiến-trúc-hệ-thống)
3. [Công nghệ sử dụng](#-công-nghệ-sử-dụng)
4. [Cấu trúc project](#-cấu-trúc-project)
5. [Yêu cầu hệ thống](#-yêu-cầu-hệ-thống)
6. [Cài đặt & Chạy Backend](#-cài-đặt--chạy-backend)
7. [Đăng ký khuôn mặt (Training)](#-đăng-ký-khuôn-mặt-training)
8. [Cài đặt & Chạy Flutter App](#-cài-đặt--chạy-flutter-app)
9. [API Reference](#-api-reference)
10. [Cấu hình Firebase (Push Notification)](#-cấu-hình-firebase-push-notification)
11. [Luồng hoạt động](#-luồng-hoạt-động)
12. [Tham số điều chỉnh](#-tham-số-điều-chỉnh)

---

## 🌟 Giới thiệu

**Smart Camera** là hệ thống camera giám sát thông minh sử dụng AI để:

- 🔍 **Phát hiện người** trong khung hình theo thời gian thực bằng **YOLOv8**
- 👤 **Nhận diện khuôn mặt** với độ chính xác cao bằng **ArcFace + FAISS**
- 🚨 **Cảnh báo tức thì** khi phát hiện người lạ (lưu ảnh + gửi FCM push notification)
- 📱 **Quản lý qua app mobile** (xem stream, thêm/xoá khuôn mặt, xem lịch sử cảnh báo)

---

## 🏗️ Kiến trúc hệ thống

```
┌─────────────────────────────────────────────────────────────┐
│                        FLUTTER APP                          │
│   ┌──────────┐   ┌──────────────┐   ┌──────────────────┐   │
│   │  Camera  │   │ Face Manager │   │   Alert History  │   │
│   │  Screen  │   │(Thêm/Xoá)   │   │  (Lịch sử cảnh) │   │
│   └────┬─────┘   └──────┬───────┘   └────────┬─────────┘   │
│        │  WebSocket      │  REST API           │  REST API   │
└────────┼─────────────────┼────────────────────┼─────────────┘
         │                 │                     │
┌────────▼─────────────────▼─────────────────────▼────────────┐
│                     PYTHON BACKEND (Flask)                   │
│                                                              │
│  ┌──────────────┐  ┌───────────────┐  ┌──────────────────┐  │
│  │ Thread 1:    │  │ Thread 2:     │  │  Thread 3 & 4:   │  │
│  │ CameraReader │→ │ Detection Loop│→ │ Encoder + WS     │  │
│  │ (OpenCV)     │  │ (YOLO+ArcFace)│  │ Broadcaster      │  │
│  └──────────────┘  └──────┬────────┘  └──────────────────┘  │
│                           │                                  │
│                    ┌──────▼──────────────────────┐           │
│                    │  FAISS Index (cosine search) │           │
│                    │  + ArcFace Embeddings (512D) │           │
│                    └─────────────────────────────┘           │
└──────────────────────────────────────────────────────────────┘
         │ FCM Push Notification
         ▼
    Firebase Cloud Messaging → Flutter App
```

---

## 🔧 Công nghệ sử dụng

### Backend (Python)

| Thành phần | Công nghệ | Mục đích |
|------------|-----------|----------|
| Web framework | Flask + Flask-SocketIO | REST API + WebSocket streaming |
| Object Detection | YOLOv8n (Ultralytics) | Phát hiện và tracking người |
| Face Recognition | ArcFace (DeepFace) | Trích xuất embedding 512 chiều |
| Vector Search | FAISS (IndexFlatIP) | Tìm kiếm embedding nhanh (cosine) |
| Object Tracking | ByteTrack | Theo dõi đối tượng xuyên frame |
| Push Notification | Firebase Admin SDK | Gửi cảnh báo đến điện thoại |
| Camera | OpenCV | Đọc và xử lý video |

### Frontend (Flutter)

| Thành phần | Package | Mục đích |
|------------|---------|----------|
| HTTP Client | `http` | Gọi REST API |
| Real-time Stream | `socket_io_client` | Nhận camera frame qua WebSocket |
| Camera | `camera` + `image_picker` | Chụp ảnh đăng ký khuôn mặt |
| Face Detection | `google_mlkit_face_detection` | Xác nhận có khuôn mặt trước khi upload |

---

## 📂 Cấu trúc project

```
smart_camera/
├── backend/                        # Python AI Backend
│   ├── api.py                      # Flask server (Routes + Threads)
│   ├── detector.py                 # SmartDetector (YOLO + ArcFace + FAISS)
│   ├── faiss_utils.py              # Tiện ích FAISS (xoá người)
│   ├── yolov8n.pt                  # Model YOLOv8 (không push lên Git)
│   └── data/
│       ├── face_index.faiss        # FAISS vector index (tự tạo)
│       ├── face_labels.json        # Nhãn tương ứng với embeddings (tự tạo)
│       ├── known_faces/            # Ảnh khuôn mặt đã đăng ký (tự tạo)
│       │   └── <TenNguoi>/
│       │       └── *.jpg
│       └── intruder_shots/         # Ảnh chụp người lạ + metadata JSON (tự tạo)
│
├── training/                       # Scripts thu thập dữ liệu & xây dựng DB
│   ├── capture_faces.py            # Thu thập ảnh khuôn mặt qua webcam
│   ├── build_face_db.py            # Build FAISS index từ ảnh đã thu thập
│   ├── evaluate.py                 # Đánh giá độ chính xác nhận diện
│   └── dataset/                    # Dữ liệu ảnh training (không push lên Git)
│
└── app_flutter/
    └── flutter_app/                # Flutter Mobile App
        ├── lib/
        │   ├── main.dart
        │   ├── my_app.dart
        │   ├── core/               # Config, constants
        │   ├── features/
        │   │   ├── camera/         # Màn hình xem camera stream
        │   │   ├── faces/          # Quản lý khuôn mặt (thêm/xoá)
        │   │   └── history/        # Lịch sử cảnh báo người lạ
        │   ├── navigation/         # Bottom navigation
        │   └── shared/             # Widgets dùng chung
        └── pubspec.yaml
```

---

## 💻 Yêu cầu hệ thống

### Backend
- **Python** 3.9 – 3.11 (khuyến nghị 3.10)
- **Webcam** hoặc IP Camera
- **RAM** ≥ 4 GB (8 GB khuyến nghị)
- **GPU** (tùy chọn, tăng tốc YOLO/ArcFace)
- **OS**: Windows 10/11, Ubuntu 20.04+

### Frontend
- **Flutter SDK** ≥ 3.8
- **Dart SDK** ≥ 3.8
- **Android** API 21+ / **iOS** 13+
- **Android Studio** hoặc **VS Code** với Flutter extension

---

## 🚀 Cài đặt & Chạy Backend

### Bước 1: Clone repository

```bash
git clone https://github.com/<username>/smart_camera.git
cd smart_camera
```

### Bước 2: Tạo môi trường ảo Python

```bash
# Tạo venv
python -m venv venv

# Kích hoạt (Windows)
venv\Scripts\activate

# Kích hoạt (Linux/macOS)
source venv/bin/activate
```

### Bước 3: Cài đặt thư viện

```bash
pip install flask flask-socketio
pip install ultralytics          # YOLOv8
pip install deepface             # ArcFace
pip install faiss-cpu            # FAISS (dùng faiss-gpu nếu có GPU)
pip install opencv-python
pip install firebase-admin       # (Tùy chọn) FCM push notification
```

> **Lưu ý:** DeepFace sẽ tự tải model ArcFace (~250MB) lần đầu chạy.

### Bước 4: Tải model YOLOv8

```bash
cd backend
# Model tự tải khi chạy lần đầu, hoặc tải thủ công:
python -c "from ultralytics import YOLO; YOLO('yolov8n.pt')"
```

### Bước 5: Tạo cấu trúc thư mục data

```bash
mkdir -p backend/data/known_faces
mkdir -p backend/data/intruder_shots
```

### Bước 6: Chạy server

```bash
cd backend
python api.py
```

Server khởi động tại: **`http://localhost:5000`**

```
  Dang khoi dong SmartDetector...
  YOLO: yolov8n.pt
  Camera OK tai index 0
  ========================================
  Stream : http://localhost:5000/stream
  ========================================
```

> ⚠️ Lần đầu chạy cần có FAISS index. Hãy đăng ký ít nhất 1 khuôn mặt trước (xem phần tiếp theo).

---

## 👤 Đăng ký khuôn mặt (Training)

Có **2 cách** để đăng ký khuôn mặt mới:

### Cách 1: Qua Flutter App (Khuyến nghị)

Sử dụng app để chụp/chọn ảnh và upload trực tiếp lên server — **không cần dừng server**.

### Cách 2: Qua script (capture_faces.py + build_face_db.py)

#### Bước 1: Thu thập ảnh khuôn mặt

```bash
cd training

# Chụp 60 ảnh cho người tên "Nguyen_Van_A"
python capture_faces.py -n Nguyen_Van_A -c 60
```

**Hướng dẫn chụp:**
- `SPACE` — Chụp thủ công
- `A` — Bật chế độ tự động chụp
- `Q` — Thoát

Script sẽ hướng dẫn bạn thay đổi góc mặt (6 góc: thẳng, trái, phải, ngước, cúi, biểu cảm).

#### Bước 2: Build FAISS index

```bash
cd training
python build_face_db.py
```

Kết quả:
```
Tim thay 2 nguoi: ['Nguyen_Van_A', 'Tran_Thi_B']

[Nguyen_Van_A] Xu ly 60 anh...
  60/60 thanh cong, 0 loi

FAISS index: ../backend/data/face_index.faiss
Labels:      ../backend/data/face_labels.json
Tong:        120 embeddings
```

#### Bước 3: Khởi động lại server

```bash
cd backend
python api.py
```

---

## 📱 Cài đặt & Chạy Flutter App

### Bước 1: Cài Flutter SDK

Tải Flutter SDK tại: https://flutter.dev/docs/get-started/install

```bash
# Kiểm tra cài đặt
flutter doctor
```

### Bước 2: Cài dependencies

```bash
cd app_flutter/flutter_app
flutter pub get
```

### Bước 3: Cấu hình địa chỉ server

Mở file cấu hình trong `lib/core/` và cập nhật IP của máy chủ backend:

```dart
// Thay bằng IP thực của máy chạy backend
const String BASE_URL = 'http://192.168.x.x:5000';
```

> 💡 Lấy IP bằng lệnh `ipconfig` (Windows) hoặc `ifconfig` (Linux/macOS).  
> Điện thoại và máy tính phải **cùng mạng WiFi**.

### Bước 4: Cấp quyền Android

Đảm bảo `android/app/src/main/AndroidManifest.xml` có các quyền:

```xml
<uses-permission android:name="android.permission.INTERNET" />
<uses-permission android:name="android.permission.CAMERA" />
```

### Bước 5: Chạy app

```bash
# Kết nối điện thoại hoặc mở emulator
flutter run
```

---

## 📡 API Reference

Base URL: `http://<server-ip>:5000`

### Camera Stream

| Method | Endpoint | Mô tả |
|--------|----------|-------|
| `GET` | `/stream` | MJPEG stream (dùng cho browser) |
| WebSocket | `camera_frame` event | JPEG base64 frame (~10 FPS) |

**WebSocket events:**
```
connect    → nhận "stream_info" (fps, width, height)
camera_frame → { frame: "<base64 jpeg>" }
alert        → { filename, timestamp, track_id, url }
```

### Quản lý khuôn mặt

| Method | Endpoint | Mô tả |
|--------|----------|-------|
| `GET` | `/api/faces` | Danh sách tên đã đăng ký |
| `POST` | `/api/faces` | Đăng ký khuôn mặt mới |
| `GET` | `/api/faces/<name>` | Lấy ảnh đại diện |
| `GET` | `/api/faces/<name>/images` | Danh sách tất cả ảnh |
| `DELETE` | `/api/faces/<name>` | Xoá khuôn mặt |

**POST `/api/faces` — Đăng ký khuôn mặt:**
```
Content-Type: multipart/form-data
Body:
  name  = "Nguyen_Van_A"
  image = <file.jpg>
```

### Lịch sử cảnh báo

| Method | Endpoint | Mô tả |
|--------|----------|-------|
| `GET` | `/api/alerts` | Danh sách 50 cảnh báo mới nhất |
| `GET` | `/api/alerts/<filename>` | Ảnh người lạ |

**Response `/api/alerts`:**
```json
[
  {
    "filename": "intruder_20260505_143022_3.jpg",
    "timestamp": "2026-05-05T14:30:22.123456",
    "track_id": 3,
    "url": "/api/alerts/intruder_20260505_143022_3.jpg"
  }
]
```

### FCM Token

| Method | Endpoint | Mô tả |
|--------|----------|-------|
| `POST` | `/api/fcm-token` | Lưu FCM token của điện thoại |

```json
{ "token": "<firebase-fcm-token>" }
```

---

## 🔥 Cấu hình Firebase (Push Notification)

> Bỏ qua bước này nếu không cần push notification.

### Bước 1: Tạo Firebase project

1. Truy cập [Firebase Console](https://console.firebase.google.com/)
2. Tạo project mới
3. Bật **Cloud Messaging**

### Bước 2: Tải Service Account Key

1. **Project Settings** → **Service accounts**
2. Click **Generate new private key**
3. Lưu file JSON tải về thành: `backend/serviceAccountKey.json`

> ⚠️ File này đã được `.gitignore` — **KHÔNG** commit lên Git!

### Bước 3: Thêm Firebase vào Flutter App

```bash
# Cài FlutterFire CLI
dart pub global activate flutterfire_cli

# Cấu hình cho Android/iOS
cd app_flutter/flutter_app
flutterfire configure
```

### Bước 4: Gửi FCM token khi app khởi động

Trong Flutter app, sau khi lấy được FCM token, gửi lên server:

```dart
final token = await FirebaseMessaging.instance.getToken();
await http.post(
  Uri.parse('$BASE_URL/api/fcm-token'),
  headers: {'Content-Type': 'application/json'},
  body: jsonEncode({'token': token}),
);
```

---

## 🔄 Luồng hoạt động

```
Camera (30 FPS)
    │
    ▼
Thread 1: CameraReader
    │ Frame buffer (latest only)
    ▼
Thread 2: Detection Loop
    ├─ Mỗi 2 frame: chạy YOLOv8 → detect + ByteTrack
    │   └─ Mỗi 0.8s/người: chạy ArcFace → embedding 512D
    │       └─ FAISS cosine search → tên (score ≥ 0.45 = quen)
    ├─ Vẽ bounding box (xanh = quen, đỏ = người lạ)
    └─ Người lạ: save ảnh + emit WebSocket alert + send FCM
    │
    ▼
Thread 3: JPEG Encoder (25 FPS)
    │
    ▼
Thread 4: WebSocket Broadcaster → Flutter App
```

---

## ⚙️ Tham số điều chỉnh

### Backend (`api.py`)

```python
STREAM_FPS     = 25     # FPS gửi ra app (giảm nếu chậm)
STREAM_QUALITY = 60     # Chất lượng JPEG (0-100, thấp = nhỏ hơn)
STREAM_WIDTH   = 640    # Độ phân giải stream
STREAM_HEIGHT  = 480
DETECT_EVERY   = 2      # Chạy YOLO mỗi N frame (tăng nếu CPU yếu)
```

### Backend (`detector.py`)

```python
THRESHOLD = 0.45   # Ngưỡng cosine similarity
                   # Tăng → chặt hơn (ít nhận nhầm, dễ bỏ sót)
                   # Giảm → lỏng hơn (nhận nhiều hơn, dễ nhận nhầm)
```

### Detection Loop (`detector.py`)

```python
# Thời gian giữa hai lần nhận diện của cùng 1 người (giây)
if now - state.get("last_recog", 0) > 0.8:
    ...

# Cooldown giữa 2 lần alert cùng 1 người lạ
def should_alert(self, track_id, cooldown_sec=30):
    ...
```

---

## 📸 Screenshots

> Thêm ảnh chụp màn hình của app và luồng detection tại đây.

---

## 🐛 Troubleshooting

### Camera không mở được
```python
# Thử đổi index camera (0, 1, 2...)
CAMERA_INDEX = 1
```

### FAISS index không tồn tại
```
[WARN] Chua co face database!
```
→ Chạy `training/build_face_db.py` hoặc đăng ký qua app trước.

### Flutter không kết nối được server
- Kiểm tra IP: `ipconfig` (Windows) / `ifconfig` (Linux)
- Điện thoại và PC phải cùng mạng WiFi
- Tắt tường lửa cho port 5000

### ArcFace chạy chậm
- Dùng `faiss-gpu` thay `faiss-cpu`
- Tăng `DETECT_EVERY` lên 3-4
- Giảm `STREAM_FPS` xuống 15

---

## 📄 License

MIT License — free for academic and personal use.

---

## 👨‍💻 Tác giả

Dự án được phát triển phục vụ mục đích học thuật và nghiên cứu.
