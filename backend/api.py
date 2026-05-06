import threading
import time
import cv2
import os
import json
import base64
import numpy as np
from flask import Flask, Response, jsonify, request, send_file
from flask_socketio import SocketIO
from detector import SmartDetector
from flask import send_file
import shutil
from faiss_utils import remove_person_from_index
import faiss
from deepface import DeepFace
import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
INDEX_PATH = os.path.join(BASE_DIR, "data/face_index.faiss")
LABEL_PATH = os.path.join(BASE_DIR, "data/face_labels.json")
KNOWN_DIR = os.path.join(BASE_DIR, "data/known_faces")
app = Flask(__name__)
socketio = SocketIO(app, cors_allowed_origins="*", async_mode="threading")

# ── Cấu hình — chỉnh ở đây ───────────────────────────────────────────────────
STREAM_FPS     = 25     # FPS gửi ra browser/Flutter
STREAM_QUALITY = 60     # JPEG quality (thấp = nhỏ hơn = nhanh hơn)
STREAM_WIDTH   = 640    # resize trước khi encode
STREAM_HEIGHT  = 480
DETECT_EVERY   = 2      # chỉ chạy YOLO 1/N frame — tăng lên 3 nếu vẫn chậm

detector      = None
cam_reader    = None
frame_lock    = threading.Lock()
output_frame  = None    # frame annotate để stream
encoded_lock  = threading.Lock()
encoded_frame = None    # JPEG bytes đã encode sẵn


# --- globals ---
index = None
labels = None

def load_index():
    global index, labels
    index = faiss.read_index(INDEX_PATH)
    with open(LABEL_PATH, "r", encoding="utf-8") as f:
        labels = json.load(f)
    print(f"[LOAD] index={index.ntotal}, labels={len(labels)}")
    
# ═══════════════════════════════════════════════════════
#  THREAD 1 — Camera reader
# ═══════════════════════════════════════════════════════
class CameraReader(threading.Thread):
    def __init__(self, src=0):
        super().__init__(daemon=True)
        self.cap = cv2.VideoCapture(src, cv2.CAP_DSHOW)
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH,  1280)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
        self.cap.set(cv2.CAP_PROP_FPS,          30)
        self.cap.set(cv2.CAP_PROP_BUFFERSIZE,   1)
        self._frame = None
        self._lock  = threading.Lock()
        self.active = True
        print(f"  Camera: {'OK' if self.cap.isOpened() else 'KHONG MO DUOC'}")

    def run(self):
        while self.active:
            ret, frame = self.cap.read()
            if ret:
                with self._lock:
                    self._frame = frame
            else:
                time.sleep(0.01)

    def read(self):
        with self._lock:
            return self._frame.copy() if self._frame is not None else None

    def stop(self):
        self.active = False
        self.cap.release()

# ═══════════════════════════════════════════════════════
#  THREAD 2 — Detection + annotate
# ═══════════════════════════════════════════════════════
def detection_loop():
    global output_frame

    fcm_enabled = os.path.exists("serviceAccountKey.json")
    if fcm_enabled:
        try:
            import firebase_admin
            from firebase_admin import credentials
            cred = credentials.Certificate("serviceAccountKey.json")
            firebase_admin.initialize_app(cred)
            print("  Firebase: OK")
        except Exception as e:
            print(f"  Firebase loi: {e}")
            fcm_enabled = False
    else:
        print("  Firebase: tat (chua co serviceAccountKey.json)")

    print("  Detection loop: bat dau\n")

    frame_count     = 0
    last_detections = []

    while True:
        frame = cam_reader.read() if cam_reader else None
        if frame is None:
            time.sleep(0.02)
            continue

        frame_count += 1

        if frame_count % DETECT_EVERY == 0:
            # Chạy YOLO + FaceNet đầy đủ
            annotated, detections = detector.process_frame(frame)
            last_detections = detections
        else:
            # Vẽ lại bbox cũ — không chạy YOLO → nhanh hơn nhiều
            annotated = frame.copy()
            for det in last_detections:
                x1, y1, x2, y2 = det["box"]
                name       = det["name"]
                is_stranger = name == "stranger"
                color = (0, 0, 255) if is_stranger else (0, 200, 0)
                label = f"NGUOI LA #{det['track_id']}" if is_stranger \
                        else f"{name} #{det['track_id']}"
                cv2.rectangle(annotated, (x1, y1), (x2, y2), color, 2)
                (tw, th), _ = cv2.getTextSize(
                    label, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 2)
                cv2.rectangle(annotated,
                              (x1, max(0, y1 - th - 10)),
                              (x1 + tw + 6, y1), color, -1)
                cv2.putText(annotated, label,
                            (x1 + 3, max(th, y1 - 4)),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255,255,255), 2)
            detections = last_detections

        # Resize về kích thước stream
        out = cv2.resize(annotated, (STREAM_WIDTH, STREAM_HEIGHT))

        with frame_lock:
            output_frame = out

        # Alert người lạ
        for det in detections:
            if det["name"] != "stranger":
                continue
            track_id = det["track_id"]
            if not detector.should_alert(track_id):
                continue
            filename, meta = detector.save_intruder_shot(
                track_id, det["face_crop"])
            print(f"  [ALERT] Nguoi la! #{track_id} -> {filename}")
            socketio.emit("alert", meta)
            if fcm_enabled:
                _send_push(filename, track_id)

# ═══════════════════════════════════════════════════════
#  THREAD 3 — JPEG encoder (encode sẵn, stream chỉ copy)
# ═══════════════════════════════════════════════════════
def encoder_loop():
    global encoded_frame

    # Placeholder khi chưa có frame
    ph = np.zeros((STREAM_HEIGHT, STREAM_WIDTH, 3), dtype=np.uint8)
    cv2.putText(ph, "Dang khoi dong...",
                (STREAM_WIDTH//2 - 120, STREAM_HEIGHT//2 - 15),
                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
    cv2.putText(ph, "Vui long cho 5-10 giay",
                (STREAM_WIDTH//2 - 140, STREAM_HEIGHT//2 + 20),
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (180, 180, 180), 1)
    _, buf = cv2.imencode(".jpg", ph)
    with encoded_lock:
        encoded_frame = buf.tobytes()

    while True:
        with frame_lock:
            frame = output_frame

        if frame is not None:
            ok, buf = cv2.imencode(
                ".jpg", frame,
                [cv2.IMWRITE_JPEG_QUALITY, STREAM_QUALITY]
            )
            if ok:
                with encoded_lock:
                    encoded_frame = buf.tobytes()

        time.sleep(1 / (STREAM_FPS + 5))

# ═══════════════════════════════════════════════════════
#  THREAD 4 — WebSocket frame broadcaster
# ═══════════════════════════════════════════════════════
def websocket_stream_loop():
    while True:
        with encoded_lock:
            data = encoded_frame

        if data:
            socketio.emit("camera_frame", {
                "frame": base64.b64encode(data).decode("ascii")
            })

        time.sleep(0.1)  # ~10 FPS

# ── Routes ────────────────────────────────────────────────────────────────────
@app.route("/")
def index():
    return jsonify({
        "status": "running",
        "stream_fps": STREAM_FPS,
        "routes": {
            "stream":   "GET  /stream",
            "alerts":   "GET  /api/alerts",
            "image":    "GET  /api/alerts/<filename>",
            "faces":    "GET  /api/faces",
            "register": "POST /api/faces",
            "token":    "POST /api/fcm-token",
        }
    })

@socketio.on("connect")
def ws_connect():
    print("  [WS] Client connected")
    socketio.emit("stream_info", {
        "event": "camera_frame",
        "format": "jpeg_base64",
        "fps": STREAM_FPS,
        "width": STREAM_WIDTH,
        "height": STREAM_HEIGHT
    })

@socketio.on("disconnect")
def ws_disconnect():
    print("  [WS] Client disconnected")



@app.route("/api/faces/<name>")
def get_face_image(name):
    person_dir = os.path.join(KNOWN_DIR, name)

    if not os.path.exists(person_dir):
        return {"error": "Not found"}, 404

    images = [f for f in os.listdir(person_dir)
              if f.lower().endswith((".jpg", ".png"))]

    if not images:
        return {"error": "No image"}, 404

    # lấy ảnh đầu tiên
    img_path = os.path.join(person_dir, images[0])

    return send_file(img_path)

@app.route("/api/faces/<name>/images")
def get_face_images(name):
    person_dir = os.path.join(KNOWN_DIR, name)

    if not os.path.exists(person_dir):
        return {"error": "Not found"}, 404

    images = [
        f"/api/faces/{name}/{img}"
        for img in os.listdir(person_dir)
        if img.lower().endswith((".jpg", ".png"))
    ]

    return images

# @app.route("/api/faces/<name>", methods=["DELETE"])
# def delete_face(name):
#     person_dir = os.path.join(KNOWN_DIR, name)

#     try:
#         if os.path.exists(person_dir):
#             shutil.rmtree(person_dir)

#         remove_person_from_index(name)

#         load_index()  # 🔥 reload RAM

#         return {"message": "Deleted successfully"}, 200

#     except Exception as e:
#         print("❌ DELETE ERROR:", e)
#         return {"error": str(e)}, 500
def add_embedding(img_path, name):
    global index, labels

    result = DeepFace.represent(
        img_path,
        model_name="ArcFace",
        enforce_detection=False
    )

    emb = np.array(result[0]["embedding"], dtype="float32")

    # normalize
    faiss.normalize_L2(emb.reshape(1, -1))

    # add vào index
    index.add(emb.reshape(1, -1))
    labels.append(name)

    # save lại
    faiss.write_index(index, INDEX_PATH)

    with open(LABEL_PATH, "w", encoding="utf-8") as f:
        json.dump(labels, f, ensure_ascii=False, indent=2)

    print(f"✔ Added embedding for {name}")
    
@app.route("/api/faces/<name>", methods=["DELETE"])
def delete_face(name):
    try:
        person_dir = os.path.join(KNOWN_DIR, name)

        if os.path.exists(person_dir):
            shutil.rmtree(person_dir)

        from faiss_utils import remove_person_from_index
        remove_person_from_index(name)

        # 🔥 reload RAM
        load_index()

        # 🔥 sync detector
        if detector is not None:
            detector.labels = labels

        return {"message": "Deleted successfully"}, 200

    except Exception as e:
        print("❌ DELETE ERROR:", e)
        return {"error": str(e)}, 500
    
@app.route("/api/faces/<name>/<filename>")
def serve_image(name, filename):
    path = os.path.join(KNOWN_DIR, name, filename)
    return send_file(path)

@app.route("/stream")
def stream():
    def generate():
        while True:
            with encoded_lock:
                data = encoded_frame
            if data:
                yield (
                    b"--frame\r\n"
                    b"Content-Type: image/jpeg\r\n\r\n"
                    + data + b"\r\n"
                )
            time.sleep(1 / STREAM_FPS)
    return Response(
        generate(),
        mimetype="multipart/x-mixed-replace; boundary=frame"
    )

@app.route("/api/alerts")
def get_alerts():
    shots_dir = "data/intruder_shots"
    os.makedirs(shots_dir, exist_ok=True)
    metas = []
    for f in sorted(os.listdir(shots_dir), reverse=True):
        if not f.endswith(".json"):
            continue
        try:
            with open(os.path.join(shots_dir, f), encoding="utf-8") as mf:
                metas.append(json.load(mf))
        except Exception:
            pass
    return jsonify(metas[:50])

@app.route("/api/alerts/<filename>")
def get_alert_image(filename):
    path = os.path.join("data/intruder_shots", filename)
    if not os.path.exists(path):
        return jsonify({"error": "not found"}), 404
    return send_file(path)

@app.route("/api/faces", methods=["GET"])
def list_faces():
    global labels
    return jsonify(sorted(list(set(labels))))

@app.route("/api/faces", methods=["POST"])
def register_face():
    try:
        name = request.form.get("name")
        file = request.files.get("image")

        if not name or not file:
            return {"error": "Missing name or image"}, 400

        save_dir = os.path.join(KNOWN_DIR, name)
        os.makedirs(save_dir, exist_ok=True)

        filepath = os.path.join(save_dir, file.filename)
        file.save(filepath)

        # 🔥 ADD embedding ngay lập tức
        add_embedding(filepath, name)

        # 🔥 sync detector (quan trọng)
        if detector is not None:
            detector.labels = labels

        return {"message": "Uploaded"}, 200

    except Exception as e:
        print("❌ UPLOAD ERROR:", e)
        return {"error": str(e)}, 500

@app.route("/api/fcm-token", methods=["POST"])
def save_fcm_token():
    data  = request.get_json()
    token = (data.get("token", "") if data else "").strip()
    if not token:
        return jsonify({"error": "missing token"}), 400
    os.makedirs("data", exist_ok=True)
    with open("data/fcm_token.txt", "w") as f:
        f.write(token)
    print(f"  [FCM] Token luu: {token[:20]}...")
    return jsonify({"success": True})

def _send_push(filename, track_id):
    try:
        from firebase_admin import messaging as fb_msg
        token_path = "data/fcm_token.txt"
        if not os.path.exists(token_path):
            return
        token = open(token_path).read().strip()
        if not token:
            return
        fb_msg.send(fb_msg.Message(
            notification=fb_msg.Notification(
                title="Phat hien nguoi la!",
                body="Co nguoi xam nhap vao nha"
            ),
            data={"filename": filename, "track_id": str(track_id)},
            token=token,
            android=fb_msg.AndroidConfig(priority="high"),
        ))
        print("  [FCM] Da gui push")
    except Exception as e:
        print(f"  [FCM] Loi: {e}")

# ── Main ──────────────────────────────────────────────────────────────────────
if __name__ == "__main__":

    # 🔥 1. LOAD FAISS TRƯỚC
    load_index()

    # 🔥 2. Tìm camera
    CAMERA_INDEX = 0
    print("  Dang tim camera...")
    for i in range(4):
        cap = cv2.VideoCapture(i, cv2.CAP_DSHOW)
        ret, _ = cap.read()
        cap.release()
        if ret:
            CAMERA_INDEX = i
            print(f"  Camera OK tai index {i}")
            break

    # 🔥 3. Tạo detector SAU khi có labels
    detector = SmartDetector(camera_source=CAMERA_INDEX)

    # 🔥 (OPTIONAL - nếu cần sync)
    detector.labels = labels

    # Thread camera
    cam_reader = CameraReader(src=CAMERA_INDEX)
    cam_reader.start()

    print("  Cho camera san sang...", end="", flush=True)
    for _ in range(30):
        if cam_reader.read() is not None:
            break
        time.sleep(0.2)
        print(".", end="", flush=True)
    print(" OK")

    # Threads
    threading.Thread(target=detection_loop, daemon=True).start()
    threading.Thread(target=encoder_loop, daemon=True).start()
    threading.Thread(target=websocket_stream_loop, daemon=True).start()

    print("=" * 45)
    print(f"  Stream : http://localhost:5000/stream")
    print("=" * 45 + "\n")

    # 🔥 4. RUN SERVER
    socketio.run(
        app,
        host="0.0.0.0",
        port=5000,
        debug=False,
        use_reloader=False
    )