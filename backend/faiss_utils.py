import faiss
import json
import numpy as np
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

INDEX_PATH = os.path.join(BASE_DIR, "data/face_index.faiss")
LABEL_PATH = os.path.join(BASE_DIR, "data/face_labels.json")
print("Đang dùng index:", INDEX_PATH)

def remove_person_from_index(name):
    if not os.path.exists(INDEX_PATH) or not os.path.exists(LABEL_PATH):
        print("Index hoặc labels không tồn tại")
        return

    # load
    index = faiss.read_index(INDEX_PATH)

    with open(LABEL_PATH, "r", encoding="utf-8") as f:
        labels = json.load(f)

    print(f"Tổng embeddings trước: {len(labels)}")

    # tìm index cần xoá
    keep_indices = [i for i, l in enumerate(labels) if l != name]
    print("Đang xoá:", name)
    print("Index path:", INDEX_PATH)
    print("Labels path:", LABEL_PATH)
    if len(keep_indices) == len(labels):
        print("Không tìm thấy người cần xoá")
        return

    # lấy vectors còn lại
    vectors = index.reconstruct_n(0, index.ntotal)
    vectors = vectors[keep_indices]

    # tạo index mới
    new_index = faiss.IndexFlatIP(vectors.shape[1])
    new_index.add(vectors)

    # labels mới
    new_labels = [labels[i] for i in keep_indices]

    # save lại
    faiss.write_index(new_index, INDEX_PATH)

    with open(LABEL_PATH, "w", encoding="utf-8") as f:
        json.dump(new_labels, f, ensure_ascii=False, indent=2)

    print(f"Đã xoá {name}")
    print(f"Còn lại: {len(new_labels)} embeddings")