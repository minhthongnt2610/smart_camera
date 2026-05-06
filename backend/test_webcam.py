# import cv2
# import numpy as np
# import faiss
# import json
# import time
# from collections import deque
# from deepface import DeepFace
# from ultralytics import YOLO

# # ── Cấu hình ────────────────────────────────────────────────────────────────
# INDEX_PATH = "data/face_index.faiss"
# LABEL_PATH = "data/face_labels.json"
# THRESHOLD  = 0.45        # bắt đầu từ thấp, nhấn T/G để chỉnh
# MODEL_NAME = "ArcFace"   # ổn định hơn Facenet512 với ánh sáng thay đổi
# SMOOTH_N   = 5           # trung bình trượt 5 frame
# RECOG_INTERVAL = 0.5     # nhận diện mỗi 0.5 giây / người

# # ── Load face database ───────────────────────────────────────────────────────
# print("=" * 55)
# print("  Smart Camera — Test Webcam")
# print("=" * 55)
# print(f"\n  Model    : {MODEL_NAME}")
# print(f"  Threshold: {THRESHOLD}")
# print()

# if not __import__("os").path.exists(INDEX_PATH):
#     print("  [LOI] Khong tim thay face_index.faiss!")
#     print("  Hay chay: python ../training/build_face_db.py truoc")
#     exit(1)

# print("  Dang load face database...")
# index = faiss.read_index(INDEX_PATH)
# with open(LABEL_PATH, encoding="utf-8") as f:
#     labels = json.load(f)
# unique_persons = list(set(labels))
# print(f"  Da load {len(unique_persons)} nguoi: {unique_persons}")

# # ── Load YOLO ────────────────────────────────────────────────────────────────
# print("\n  Dang load YOLOv8...")
# model = YOLO("yolov8n.pt")
# print("  Da load YOLOv8")

# print("\n  Webcam dang khoi dong...")
# print("  Phim: Q=thoat | T=tang nguong | G=giam nguong | R=reset cache\n")

# # ── Nhận diện khuôn mặt ─────────────────────────────────────────────────────
# def recognize(crop, threshold):
#     """Nhận diện 1 khuôn mặt, trả về (tên, score thô)"""
#     if crop is None or crop.size == 0:
#         return "unknown", 0.0
#     # Bỏ qua crop quá nhỏ (dễ gây nhiễu)
#     if crop.shape[0] < 60 or crop.shape[1] < 60:
#         return "too_small", 0.0
#     try:
#         result = DeepFace.represent(
#             crop,
#             model_name=MODEL_NAME,
#             enforce_detection=False,
#             detector_backend="opencv"
#         )
#         q = np.array([result[0]["embedding"]], dtype="float32")
#         faiss.normalize_L2(q)
#         scores, idxs = index.search(q, k=1)

#         if idxs[0][0] == -1:
#             return "stranger", 0.0

#         score = float(scores[0][0])
#         name  = labels[idxs[0][0]] if score >= threshold else "stranger"
#         return name, score
#     except Exception as e:
#         return "unknown", 0.0

# # ── State tracking ───────────────────────────────────────────────────────────
# recog_cache   = {}   # {track_id: {name, score, smooth, last_time}}
# score_history = {}   # {track_id: deque([...])}

# cap = cv2.VideoCapture(0)
# cap.set(cv2.CAP_PROP_FRAME_WIDTH,  1280)
# cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
# cap.set(cv2.CAP_PROP_FPS, 30)

# fps_time    = time.time()
# fps_count   = 0
# fps_display = 0

# # ── Vòng lặp chính ───────────────────────────────────────────────────────────
# while True:
#     ret, frame = cap.read()
#     if not ret:
#         print("Khong mo duoc camera!")
#         break

#     # FPS
#     fps_count += 1
#     if time.time() - fps_time >= 1.0:
#         fps_display = fps_count
#         fps_count   = 0
#         fps_time    = time.time()

#     # YOLO track
#     results = model.track(
#         frame,
#         persist=True,
#         classes=[0],          # chỉ người
#         conf=0.45,
#         verbose=False,
#         tracker="bytetrack.yaml"
#     )

#     if (results[0].boxes is not None and
#             results[0].boxes.id is not None):

#         boxes     = results[0].boxes.xyxy.cpu().numpy()
#         track_ids = results[0].boxes.id.cpu().numpy().astype(int)

#         for box, tid in zip(boxes, track_ids):
#             x1, y1, x2, y2 = map(int, box)

#             # Thêm padding để lấy đủ mặt
#             pad_x = int((x2 - x1) * 0.15)
#             pad_y = int((y2 - y1) * 0.15)
#             cx1 = max(0, x1 - pad_x)
#             cy1 = max(0, y1 - pad_y)
#             cx2 = min(frame.shape[1], x2 + pad_x)
#             cy2 = min(frame.shape[0], y2 + pad_y)
#             crop = frame[cy1:cy2, cx1:cx2]

#             # ── Nhận diện với interval ──────────────────────────────
#             now   = time.time()
#             cache = recog_cache.get(tid, {})

#             if now - cache.get("last_time", 0) > RECOG_INTERVAL:
#                 name, raw_score = recognize(crop, THRESHOLD)

#                 # Smoothing — trung bình trượt N frame
#                 if tid not in score_history:
#                     score_history[tid] = deque(maxlen=SMOOTH_N)
#                 score_history[tid].append(raw_score)
#                 smooth_score = float(np.mean(score_history[tid]))

#                 # Quyết định dựa trên smooth_score
#                 if smooth_score >= THRESHOLD and name not in ("stranger", "unknown", "too_small"):
#                     final_name = name
#                 else:
#                     final_name = "stranger"

#                 recog_cache[tid] = {
#                     "name":      final_name,
#                     "raw":       raw_score,
#                     "smooth":    smooth_score,
#                     "last_time": now
#                 }
#             else:
#                 final_name   = cache.get("name",   "...")
#                 raw_score    = cache.get("raw",    0.0)
#                 smooth_score = cache.get("smooth", 0.0)

#             # ── Vẽ lên frame ───────────────────────────────────────
#             is_stranger = final_name == "stranger"
#             color = (0, 0, 255) if is_stranger else (0, 200, 0)

#             if is_stranger:
#                 label = f"NGUOI LA  #{tid}"
#             elif final_name == "...":
#                 label = f"Dang nhan dien... #{tid}"
#             else:
#                 label = f"{final_name}  ({smooth_score:.2f})  #{tid}"

#             # Box chính
#             cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)

#             # Nền label phía trên box
#             (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.65, 2)
#             cv2.rectangle(frame,
#                           (x1, max(0, y1 - th - 14)),
#                           (x1 + tw + 10, y1),
#                           color, -1)
#             cv2.putText(frame, label,
#                         (x1 + 5, max(th, y1 - 5)),
#                         cv2.FONT_HERSHEY_SIMPLEX, 0.65, (255, 255, 255), 2)

#             # Score chi tiết phía dưới box
#             score_text = f"raw={raw_score:.3f}  smooth={smooth_score:.3f}  thresh={THRESHOLD:.2f}"
#             cv2.putText(frame, score_text,
#                         (x1, min(frame.shape[0] - 5, y2 + 22)),
#                         cv2.FONT_HERSHEY_SIMPLEX, 0.48,
#                         (0, 220, 220), 1)

#     # ── HUD góc trên trái ────────────────────────────────────────────────────
#     hud_h = 100
#     overlay = frame.copy()
#     cv2.rectangle(overlay, (0, 0), (420, hud_h), (0, 0, 0), -1)
#     cv2.addWeighted(overlay, 0.55, frame, 0.45, 0, frame)

#     cv2.putText(frame, f"FPS: {fps_display}",
#                 (10, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
#     cv2.putText(frame, f"THRESHOLD: {THRESHOLD:.2f}    [ T ] tang  [ G ] giam",
#                 (10, 52), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 220, 255), 1)
#     cv2.putText(frame, f"Model: {MODEL_NAME}   Smooth: {SMOOTH_N} frames",
#                 (10, 74), cv2.FONT_HERSHEY_SIMPLEX, 0.48, (180, 180, 180), 1)
#     cv2.putText(frame, f"DB: {unique_persons}",
#                 (10, 94), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (150, 220, 150), 1)

#     cv2.imshow("Smart Camera - Test Webcam  |  Q = thoat", frame)

#     # ── Xử lý phím ──────────────────────────────────────────────────────────
#     key = cv2.waitKey(1) & 0xFF

#     if key == ord('q'):
#         break

#     elif key == ord('t'):
#         THRESHOLD = min(0.95, round(THRESHOLD + 0.05, 2))
#         print(f"  [+] THRESHOLD tang: {THRESHOLD}")

#     elif key == ord('g'):
#         THRESHOLD = max(0.10, round(THRESHOLD - 0.05, 2))
#         print(f"  [-] THRESHOLD giam: {THRESHOLD}")

#     elif key == ord('r'):
#         recog_cache.clear()
#         score_history.clear()
#         print("  [R] Da reset cache nhan dien")

# cap.release()
# cv2.destroyAllWindows()

# print(f"\n{'='*55}")
# print(f"  Nguong tot nhat cua ban: THRESHOLD = {THRESHOLD}")
# print(f"  Copy gia tri nay vao:")
# print(f"    backend/detector.py  dong: THRESHOLD = {THRESHOLD}")
# print(f"{'='*55}")
import cv2
import numpy as np
import faiss
import json
import time
import threading
from collections import deque
from deepface import DeepFace
from ultralytics import YOLO

# ── Cấu hình ────────────────────────────────────────────────────────────────
INDEX_PATH     = "data/face_index.faiss"
LABEL_PATH     = "data/face_labels.json"
THRESHOLD      = 0.45
MODEL_NAME     = "ArcFace"
SMOOTH_N       = 5
RECOG_INTERVAL = 1.0   # giây — nhận diện mỗi Ns / người
YOLO_SIZE      = 480   # resize frame trước khi cho YOLO (nhỏ hơn = nhanh hơn)
                       # 480 là điểm cân bằng tốt, đổi 320 nếu muốn nhanh hơn nữa

# ── Load face database ───────────────────────────────────────────────────────
print("=" * 55)
print("  Smart Camera — High FPS Mode")
print("=" * 55)

import os
if not os.path.exists(INDEX_PATH):
    print("  [LOI] Khong tim thay face_index.faiss!")
    print("  Chay: python ../training/build_face_db.py truoc")
    exit(1)

print(f"\n  Dang load face database...")
index = faiss.read_index(INDEX_PATH)
with open(LABEL_PATH, encoding="utf-8") as f:
    labels = json.load(f)
unique_persons = list(set(labels))
print(f"  Da load {len(unique_persons)} nguoi: {unique_persons}")

print(f"  Dang load YOLOv8n...")
yolo = YOLO("yolov8n.pt")
# Warm up GPU — tránh lag frame đầu tiên
dummy = np.zeros((480, 640, 3), dtype=np.uint8)
yolo(dummy, verbose=False)
print(f"  GPU warm up xong\n")

# ═══════════════════════════════════════════════════════
#  THREAD 1 — Camera reader
#  Đọc frame liên tục vào buffer, không block main thread
# ═══════════════════════════════════════════════════════
class CameraReader(threading.Thread):
    def __init__(self, src=0):
        super().__init__(daemon=True)
        self.cap = cv2.VideoCapture(src)
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH,  1280)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
        self.cap.set(cv2.CAP_PROP_FPS,          30)
        self.cap.set(cv2.CAP_PROP_BUFFERSIZE,   1)   # buffer nhỏ = frame mới nhất
        self.frame  = None
        self.lock   = threading.Lock()
        self.active = True

    def run(self):
        while self.active:
            ret, frame = self.cap.read()
            if ret:
                with self.lock:
                    self.frame = frame

    def read(self):
        with self.lock:
            return self.frame.copy() if self.frame is not None else None

    def stop(self):
        self.active = False
        self.cap.release()

# ═══════════════════════════════════════════════════════
#  THREAD 2 — Face recognition worker
#  Nhận crop từ queue, trả kết quả — không block YOLO
# ═══════════════════════════════════════════════════════
import queue

recog_queue   = queue.Queue(maxsize=4)  # crop cần nhận diện
result_store  = {}                      # {track_id: {name, raw, smooth, ts}}
result_lock   = threading.Lock()
score_history = {}                      # {track_id: deque}

def recognize_worker():
    """Chạy mãi, lấy job từ queue và nhận diện"""
    while True:
        try:
            track_id, crop = recog_queue.get(timeout=1)
        except queue.Empty:
            continue

        if crop is None or crop.size == 0:
            recog_queue.task_done()
            continue
        if crop.shape[0] < 60 or crop.shape[1] < 60:
            recog_queue.task_done()
            continue

        try:
            result = DeepFace.represent(
                crop,
                model_name=MODEL_NAME,
                enforce_detection=False,
                detector_backend="opencv"
            )
            q = np.array([result[0]["embedding"]], dtype="float32")
            faiss.normalize_L2(q)
            scores, idxs = index.search(q, k=1)

            raw_score = float(scores[0][0]) if idxs[0][0] != -1 else 0.0
            raw_name  = labels[idxs[0][0]] if (idxs[0][0] != -1 and raw_score >= THRESHOLD) else "stranger"

        except Exception:
            raw_score = 0.0
            raw_name  = "unknown"

        # Smoothing
        with result_lock:
            if track_id not in score_history:
                score_history[track_id] = deque(maxlen=SMOOTH_N)
            score_history[track_id].append(raw_score)
            smooth = float(np.mean(score_history[track_id]))

            final_name = raw_name if (smooth >= THRESHOLD and raw_name not in ("stranger", "unknown")) else "stranger"

            result_store[track_id] = {
                "name":   final_name,
                "raw":    raw_score,
                "smooth": smooth,
                "ts":     time.time()
            }

        recog_queue.task_done()

# ── Khởi động threads ────────────────────────────────────────────────────────
cam = CameraReader(src=0)
cam.start()

recog_thread = threading.Thread(target=recognize_worker, daemon=True)
recog_thread.start()

print("  Camera va recognition thread da khoi dong")
print("  Phim: Q=thoat | T=tang nguong | G=giam nguong | R=reset\n")

# ── State ────────────────────────────────────────────────────────────────────
last_recog_time = {}  # {track_id: timestamp}
fps_time    = time.time()
fps_count   = 0
fps_display = 0

# ── Vòng lặp chính — CHỈ làm YOLO + vẽ, KHÔNG chờ FaceNet ─────────────────
while True:
    frame = cam.read()
    if frame is None:
        time.sleep(0.01)
        continue

    # FPS counter
    fps_count += 1
    if time.time() - fps_time >= 1.0:
        fps_display = fps_count
        fps_count   = 0
        fps_time    = time.time()

    # Resize nhỏ hơn để YOLO chạy nhanh hơn
    h_orig, w_orig = frame.shape[:2]
    scale   = YOLO_SIZE / max(h_orig, w_orig)
    w_small = int(w_orig * scale)
    h_small = int(h_orig * scale)
    small   = cv2.resize(frame, (w_small, h_small))

    # YOLO track trên frame nhỏ
    results = yolo.track(
        small,
        persist=True,
        classes=[0],
        conf=0.45,
        verbose=False,
        tracker="bytetrack.yaml"
    )

    if (results[0].boxes is not None and
            results[0].boxes.id is not None):

        boxes     = results[0].boxes.xyxy.cpu().numpy()
        track_ids = results[0].boxes.id.cpu().numpy().astype(int)

        for box, tid in zip(boxes, track_ids):
            # Scale box về kích thước gốc
            x1 = int(box[0] / scale);  y1 = int(box[1] / scale)
            x2 = int(box[2] / scale);  y2 = int(box[3] / scale)

            # Crop từ frame gốc (chất lượng cao hơn cho FaceNet)
            pad_x = int((x2 - x1) * 0.15)
            pad_y = int((y2 - y1) * 0.15)
            cx1 = max(0, x1 - pad_x);       cy1 = max(0, y1 - pad_y)
            cx2 = min(w_orig, x2 + pad_x);  cy2 = min(h_orig, y2 + pad_y)
            crop = frame[cy1:cy2, cx1:cx2]

            # Đẩy crop vào recognition queue theo interval
            now = time.time()
            if now - last_recog_time.get(tid, 0) > RECOG_INTERVAL:
                if not recog_queue.full():
                    recog_queue.put_nowait((tid, crop.copy()))
                    last_recog_time[tid] = now

            # Lấy kết quả mới nhất (non-blocking)
            with result_lock:
                res = result_store.get(tid, None)

            if res:
                final_name   = res["name"]
                raw_score    = res["raw"]
                smooth_score = res["smooth"]
            else:
                final_name   = "..."
                raw_score    = 0.0
                smooth_score = 0.0

            # ── Vẽ ──────────────────────────────────────────────────
            is_stranger = final_name in ("stranger", "...")
            color = (0, 0, 255) if is_stranger else (0, 200, 0)

            if final_name == "...":
                label = f"Dang nhan dien #{tid}"
            elif is_stranger:
                label = f"NGUOI LA  #{tid}"
            else:
                label = f"{final_name}  ({smooth_score:.2f})  #{tid}"

            cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)

            (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.65, 2)
            cv2.rectangle(frame,
                          (x1, max(0, y1 - th - 14)),
                          (x1 + tw + 10, y1), color, -1)
            cv2.putText(frame, label,
                        (x1 + 5, max(th, y1 - 5)),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.65, (255, 255, 255), 2)

            score_text = f"raw={raw_score:.3f}  smooth={smooth_score:.3f}  thresh={THRESHOLD:.2f}"
            cv2.putText(frame, score_text,
                        (x1, min(h_orig - 5, y2 + 22)),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.48, (0, 220, 220), 1)

    # ── HUD góc trên trái ────────────────────────────────────────────────────
    overlay = frame.copy()
    cv2.rectangle(overlay, (0, 0), (480, 112), (0, 0, 0), -1)
    cv2.addWeighted(overlay, 0.55, frame, 0.45, 0, frame)

    fps_color = (0, 255, 0) if fps_display >= 20 else \
                (0, 165, 255) if fps_display >= 10 else (0, 0, 255)
    cv2.putText(frame, f"FPS: {fps_display}",
                (10, 26), cv2.FONT_HERSHEY_SIMPLEX, 0.8, fps_color, 2)
    cv2.putText(frame, f"YOLO: {YOLO_SIZE}px   Queue: {recog_queue.qsize()}/4",
                (115, 26), cv2.FONT_HERSHEY_SIMPLEX, 0.52, (180, 180, 180), 1)
    cv2.putText(frame, f"THRESHOLD: {THRESHOLD:.2f}    [ T ] tang  [ G ] giam",
                (10, 52), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 220, 255), 1)
    cv2.putText(frame, f"Model: {MODEL_NAME}   Smooth: {SMOOTH_N}f   Interval: {RECOG_INTERVAL}s",
                (10, 74), cv2.FONT_HERSHEY_SIMPLEX, 0.46, (180, 180, 180), 1)
    cv2.putText(frame, f"DB: {unique_persons}",
                (10, 96), cv2.FONT_HERSHEY_SIMPLEX, 0.44, (150, 220, 150), 1)

    cv2.imshow("Smart Camera - High FPS  |  Q = thoat", frame)

    key = cv2.waitKey(1) & 0xFF
    if key == ord('q'):
        break
    elif key == ord('t'):
        THRESHOLD = min(0.95, round(THRESHOLD + 0.05, 2))
        print(f"  [+] THRESHOLD: {THRESHOLD}")
    elif key == ord('g'):
        THRESHOLD = max(0.10, round(THRESHOLD - 0.05, 2))
        print(f"  [-] THRESHOLD: {THRESHOLD}")
    elif key == ord('r'):
        with result_lock:
            result_store.clear()
            score_history.clear()
        last_recog_time.clear()
        print("  [R] Reset cache")

# ── Dọn dẹp ─────────────────────────────────────────────────────────────────
cam.stop()
cv2.destroyAllWindows()

print(f"\n{'='*55}")
print(f"  Nguong tot nhat: THRESHOLD = {THRESHOLD}")
print(f"  Copy vao backend/detector.py dong: THRESHOLD = {THRESHOLD}")
print(f"{'='*55}")