import cv2, numpy as np, time, json, os
import faiss
from deepface import DeepFace
from ultralytics import YOLO

INDEX_PATH = "data/face_index.faiss"
LABEL_PATH = "data/face_labels.json"
SHOTS_DIR  = "data/intruder_shots"
THRESHOLD  = 0.45   # cosine similarity — tăng nếu nhận nhầm, giảm nếu bỏ sót

class SmartDetector:
    
    def add_face(self, name, image_path):
        try:
            # encode face
            result = DeepFace.represent(
                image_path,
                model_name="ArcFace",
                enforce_detection=False,
                detector_backend="opencv"
            )

            emb = np.array(result[0]["embedding"], dtype="float32")
            emb = np.expand_dims(emb, axis=0)
            faiss.normalize_L2(emb)

            # nếu chưa có index
            if self.index is None:
                self.index = faiss.IndexFlatIP(512)
                self.labels = []

            # add vào index
            self.index.add(emb)
            self.labels.append(name)

            # save lại
            faiss.write_index(self.index, INDEX_PATH)

            with open(LABEL_PATH, "w", encoding="utf-8") as f:
                json.dump(self.labels, f, ensure_ascii=False)

            print(f"✅ Added face: {name}")
            return True

        except Exception as e:
            print(f"❌ Add face error: {e}")
            return False
    
    def __init__(self, camera_source=0, model_path="yolov8n.pt"):
        print("Dang khoi dong SmartDetector...")

        self.model = YOLO(model_path)
        print(f"  YOLO: {model_path}")

        self.cap = cv2.VideoCapture(camera_source)
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
        self.cap.set(cv2.CAP_PROP_FPS, 30)

        self.track_states   = {}  # {track_id: {name, conf, last_recog, alerted}}
        self.alert_cooldown = {}  # {track_id: timestamp}

        os.makedirs(SHOTS_DIR, exist_ok=True)
        self._load_face_db()
        print("  San sang!\n")

    def _load_face_db(self):
        if not os.path.exists(INDEX_PATH) or not os.path.exists(LABEL_PATH):
            print("  [WARN] Chua co face database! Chay build_face_db.py truoc.")
            self.index  = None
            self.labels = []
            return

        self.index = faiss.read_index(INDEX_PATH)
        with open(LABEL_PATH, encoding="utf-8") as f:
            self.labels = json.load(f)
        print(f"  Face DB: {len(set(self.labels))} nguoi, {len(self.labels)} embeddings")

    def reload_face_db(self):
        """Goi sau khi them nguoi moi — khong can restart server"""
        self._load_face_db()

    def recognize_face(self, face_crop):
        if self.index is None or len(self.labels) == 0:
            return "stranger", 0.0
        if face_crop is None or face_crop.size == 0:
            return "unknown", 0.0

        try:
            result = DeepFace.represent(
                face_crop,
                model_name="ArcFace",
                enforce_detection=False,
                detector_backend="opencv"
            )
            query = np.array([result[0]["embedding"]], dtype="float32")
            faiss.normalize_L2(query)

            scores, idxs = self.index.search(query, k=1)
            if idxs[0][0] == -1:
                return "stranger", 0.0

            score = float(scores[0][0])
            if score >= THRESHOLD:
                return self.labels[idxs[0][0]], score
            return "stranger", score

        except Exception as e:
            return "unknown", 0.0

    def read_frame(self):
        ret, frame = self.cap.read()
        return frame if ret else None

    def process_frame(self, frame):
        results = self.model.track(
            frame,
            persist=True,
            classes=[0],        # chỉ detect người
            conf=0.45,
            iou=0.5,
            tracker="bytetrack.yaml",
            verbose=False
        )

        detections = []

        if (results[0].boxes is not None and
                results[0].boxes.id is not None):

            boxes     = results[0].boxes.xyxy.cpu().numpy()
            track_ids = results[0].boxes.id.cpu().numpy().astype(int)
            confs     = results[0].boxes.conf.cpu().numpy()

            for box, track_id, det_conf in zip(boxes, track_ids, confs):
                x1, y1, x2, y2 = map(int, box)
                face_crop = frame[y1:y2, x1:x2]

                # Nhận diện mỗi 0.8s để tiết kiệm CPU
                now   = time.time()
                state = self.track_states.get(track_id, {})

                if now - state.get("last_recog", 0) > 0.8:
                    name, conf = self.recognize_face(face_crop)
                    state = {
                        "name":       name,
                        "conf":       conf,
                        "last_recog": now,
                        "alerted":    state.get("alerted", False)
                    }
                    self.track_states[track_id] = state

                name = state.get("name", "unknown")
                conf = state.get("conf", 0.0)

                # Vẽ bounding box
                is_stranger = name == "stranger"
                color       = (0, 0, 255) if is_stranger else (0, 200, 0)
                label       = f"NGUOI LA #{track_id}" if is_stranger else f"{name} ({conf:.2f})"

                cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
                # Nền cho text
                (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 2)
                cv2.rectangle(frame, (x1, y1 - th - 10), (x1 + tw + 6, y1), color, -1)
                cv2.putText(frame, label,
                            (x1 + 3, y1 - 5),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)

                detections.append({
                    "track_id":  int(track_id),
                    "name":      name,
                    "conf":      float(conf),
                    "box":       [x1, y1, x2, y2],
                    "face_crop": face_crop.copy(),
                    "alerted":   state.get("alerted", False)
                })

        return frame, detections

    def should_alert(self, track_id, cooldown_sec=30):
        """Trả về True nếu cần gửi alert cho track_id này"""
        now = time.time()
        if now - self.alert_cooldown.get(track_id, 0) > cooldown_sec:
            self.alert_cooldown[track_id] = now
            return True
        return False

    def save_intruder_shot(self, track_id, face_crop):
        from datetime import datetime
        ts       = datetime.now()
        filename = f"intruder_{ts.strftime('%Y%m%d_%H%M%S')}_{track_id}.jpg"
        filepath = os.path.join(SHOTS_DIR, filename)
        cv2.imwrite(filepath, face_crop)

        meta = {
            "filename":  filename,
            "timestamp": ts.isoformat(),
            "track_id":  track_id,
            "url":       f"/api/alerts/{filename}"
        }
        with open(filepath.replace(".jpg", ".json"), "w") as f:
            json.dump(meta, f)
        return filename, meta

    def release(self):
        self.cap.release()