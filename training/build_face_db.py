import os, json, time
import numpy as np
import faiss
from deepface import DeepFace

KNOWN_DIR  = "../backend/data/known_faces"
INDEX_PATH = "../backend/data/face_index.faiss"
LABEL_PATH = "../backend/data/face_labels.json"
MODEL      = "ArcFace"

def build():
    all_embeddings = []
    all_labels     = []
    stats          = {}

    persons = [p for p in os.listdir(KNOWN_DIR)
               if os.path.isdir(os.path.join(KNOWN_DIR, p))]

    if not persons:
        print("Chua co anh nao! Chay capture_faces.py truoc.")
        return

    print(f"\nTim thay {len(persons)} nguoi: {persons}\n")

    for person_name in sorted(persons):
        person_dir = os.path.join(KNOWN_DIR, person_name)
        imgs       = [f for f in os.listdir(person_dir)
                      if f.lower().endswith((".jpg", ".png", ".jpeg"))]
        print(f"[{person_name}] Xu ly {len(imgs)} anh...")

        person_embs = []
        failed      = 0

        for idx, img_file in enumerate(imgs):
            img_path = os.path.join(person_dir, img_file)
            try:
                result = DeepFace.represent(
                    img_path,
                    model_name=MODEL,
                    enforce_detection=False,
                    detector_backend="opencv"  # nhanh nhat
                )
                emb = np.array(result[0]["embedding"], dtype="float32")
                person_embs.append(emb)
                print(f"  {idx+1}/{len(imgs)} OK", end="\r")
            except Exception as e:
                failed += 1

        print(f"  {len(person_embs)}/{len(imgs)} thanh cong, {failed} loi    ")

        if person_embs:
            all_embeddings.extend(person_embs)
            all_labels.extend([person_name] * len(person_embs))
            stats[person_name] = len(person_embs)

    if not all_embeddings:
        print("Khong co embedding nao duoc tao!")
        return

    # Build FAISS index
    embs_arr = np.array(all_embeddings, dtype="float32")
    faiss.normalize_L2(embs_arr)

    index = faiss.IndexFlatIP(512)
    index.add(embs_arr)
    faiss.write_index(index, INDEX_PATH)

    with open(LABEL_PATH, "w", encoding="utf-8") as f:
        json.dump(all_labels, f, ensure_ascii=False, indent=2)

    print(f"\n{'='*50}")
    print(f"  FAISS index: {INDEX_PATH}")
    print(f"  Labels:      {LABEL_PATH}")
    print(f"  Tong:        {len(all_embeddings)} embeddings")
    for name, cnt in stats.items():
        print(f"    {name}: {cnt} embeddings")
    print(f"{'='*50}")

if __name__ == "__main__":
    t = time.time()
    build()
    print(f"\nThoi gian: {time.time()-t:.1f}s")