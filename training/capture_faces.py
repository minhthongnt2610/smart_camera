import cv2, os, time, argparse

def capture(person_name, num_photos=60):
    save_dir = f"../backend/data/known_faces/{person_name}"
    os.makedirs(save_dir, exist_ok=True)

    cap = cv2.VideoCapture(0)  # 0 = webcam mặc định
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

    face_cascade = cv2.CascadeClassifier(
        cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
    )

    count = 0
    angles = [
        "Nhin THANG vao camera",
        "Quay MAT TRAI nhe (~30 do)",
        "Quay MAT PHAI nhe (~30 do)",
        "NGUOC len nhe",
        "CUI xuong nhe",
        "Bieu cam tu nhien / cuoi"
    ]
    photos_per_angle = num_photos // len(angles)

    print(f"\n{'='*50}")
    print(f"  Chup anh cho: {person_name}")
    print(f"  Muc tieu: {num_photos} anh ({photos_per_angle} anh/goc)")
    print(f"  Phim: SPACE = chup | A = auto chup | Q = thoat")
    print(f"{'='*50}\n")

    while count < num_photos:
        ret, frame = cap.read()
        if not ret:
            print("Khong mo duoc camera!")
            break

        gray  = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = face_cascade.detectMultiScale(gray, 1.1, 5, minSize=(100, 100))

        # Goc do hien tai
        angle_idx   = min(count // photos_per_angle, len(angles) - 1)
        angle_count = count % photos_per_angle

        # Ve UI
        overlay = frame.copy()
        cv2.rectangle(overlay, (0, 0), (frame.shape[1], 80), (0, 0, 0), -1)
        cv2.addWeighted(overlay, 0.6, frame, 0.4, 0, frame)

        cv2.putText(frame, f"Huong dan: {angles[angle_idx]}",
                    (10, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.75, (0, 255, 255), 2)
        cv2.putText(frame, f"Da chup: {count}/{num_photos}   Goc nay: {angle_count}/{photos_per_angle}",
                    (10, 62), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (255, 255, 255), 2)

        face_found = len(faces) > 0
        for (x, y, w, h) in faces:
            pad = int(min(w, h) * 0.25)
            cv2.rectangle(frame,
                          (max(0, x - pad), max(0, y - pad)),
                          (min(frame.shape[1], x + w + pad), min(frame.shape[0], y + h + pad)),
                          (0, 255, 0), 2)

        status = "San sang chup!" if face_found else "KHONG THAY KHUON MAT - lai gan hon"
        color  = (0, 255, 0) if face_found else (0, 0, 255)
        cv2.putText(frame, status,
                    (10, frame.shape[0] - 15),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)

        cv2.imshow(f"Thu thap anh - {person_name}", frame)
        key = cv2.waitKey(1) & 0xFF

        if key == ord(' ') and face_found:
            # Chup thu cong
            x, y, w, h = faces[0]
            pad  = int(min(w, h) * 0.25)
            x1   = max(0, x - pad);          y1 = max(0, y - pad)
            x2   = min(frame.shape[1], x + w + pad)
            y2   = min(frame.shape[0], y + h + pad)
            crop = frame[y1:y2, x1:x2]
            path = f"{save_dir}/{count:04d}.jpg"
            cv2.imwrite(path, crop)
            count += 1
            print(f"  [{count:03d}] Luu: {path}")

        elif key == ord('a') and face_found:
            # Auto chup lien tuc
            print(f"\n  [AUTO] Bat dau tu dong chup... doi goc mat tu tu\n")
            while count < num_photos:
                ret, frame = cap.read()
                if not ret: break
                gray  = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                faces = face_cascade.detectMultiScale(gray, 1.1, 5, minSize=(100, 100))
                if len(faces) > 0:
                    x, y, w, h = faces[0]
                    pad  = int(min(w, h) * 0.25)
                    crop = frame[max(0,y-pad):min(frame.shape[0],y+h+pad),
                                 max(0,x-pad):min(frame.shape[1],x+w+pad)]
                    cv2.imwrite(f"{save_dir}/{count:04d}.jpg", crop)
                    count += 1
                    print(f"  [{count:03d}] auto", end="\r")
                cv2.imshow(f"Thu thap anh - {person_name}", frame)
                if cv2.waitKey(120) & 0xFF == ord('q'):
                    break

        elif key == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()
    print(f"\n  Hoan tat! Da luu {count} anh vao: {save_dir}")
    return count

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("-n", "--name",  required=True, help="Ten nguoi (VD: Nguyen_Van_A)")
    ap.add_argument("-c", "--count", default=60, type=int, help="So anh can chup")
    args = ap.parse_args()
    capture(args.name, args.count)