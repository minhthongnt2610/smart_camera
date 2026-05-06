# training\evaluate.py — chạy sau khi build_face_db.py xong
import os, json
import numpy as np
import faiss
from deepface import DeepFace

INDEX_PATH = "../backend/data/face_index.faiss"
LABEL_PATH = "../backend/data/face_labels.json"
TEST_DIR   = "test_set"
MODEL_NAME = "ArcFace"

index = faiss.read_index(INDEX_PATH)
with open(LABEL_PATH, encoding="utf-8") as f:
    labels = json.load(f)

persons = [p for p in os.listdir(TEST_DIR)
           if os.path.isdir(os.path.join(TEST_DIR, p))]

print(f"\nDanh gia tren {len(persons)} nguoi\n")
print(f"{'Threshold':<12} {'Precision':<12} {'Recall':<12} {'F1':<10}")
print("-" * 50)

# Thử nhiều ngưỡng để tìm ngưỡng tốt nhất
for threshold in [0.35, 0.40, 0.45, 0.50, 0.55, 0.60, 0.65]:
    tp = fp = fn = tn = 0

    for true_name in persons:
        person_dir = os.path.join(TEST_DIR, true_name)
        imgs = [f for f in os.listdir(person_dir)
                if f.lower().endswith((".jpg",".png"))]

        for img_file in imgs:
            img_path = os.path.join(person_dir, img_file)
            try:
                result = DeepFace.represent(img_path, model_name=MODEL_NAME,
                                             enforce_detection=False,
                                             detector_backend="opencv")
                q = np.array([result[0]["embedding"]], dtype="float32")
                faiss.normalize_L2(q)
                scores, idxs = index.search(q, k=1)
                score     = float(scores[0][0])
                pred_name = labels[idxs[0][0]] if score >= threshold else "stranger"

                if pred_name == true_name:     tp += 1   # nhận đúng người quen
                elif pred_name == "stranger":  fn += 1   # bỏ sót người quen
                else:                          fp += 1   # nhận nhầm
            except:
                fn += 1

    precision = tp / (tp + fp) if (tp + fp) > 0 else 0
    recall    = tp / (tp + fn) if (tp + fn) > 0 else 0
    f1        = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0

    marker = " <-- TOT NHAT" if f1 == max(
        2*(tp/(tp+fp+1e-9))*(tp/(tp+fn+1e-9)) /
        ((tp/(tp+fp+1e-9))+(tp/(tp+fn+1e-9))+1e-9)
        for _ in [1]  # placeholder
    ) else ""

    print(f"{threshold:<12.2f} {precision:<12.3f} {recall:<12.3f} {f1:<10.3f}{marker}")

# print("\nGiai thich:")
# print("  Precision cao = it nhan nham nguoi la thanh nguoi quen")
# print("  Recall cao    = it bo sot nguoi quen (it hien NGUOI LA sai)")
# print("  F1 = trung binh harmonic cua 2 chi so tren")
# print("\n  Cho do an: uu tien Recall cao hon — bo sot nguoi la nguy hiem hon")