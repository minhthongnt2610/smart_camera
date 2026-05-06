# training/capture_faces.py — Thu thập dữ liệu train
import cv2, os, time

def capture_training_data(person_name, num_photos=100):
    """Chụp ảnh khuôn mặt để train nhận diện"""
    save_dir = f"dataset/known_faces/{person_name}"
    os.makedirs(save_dir, exist_ok=True)
    
    cap = cv2.VideoCapture(0)
    face_cascade = cv2.CascadeClassifier(
        cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
    
    count = 0
    print(f"Chụp {num_photos} ảnh cho {person_name}. Nhìn thẳng vào camera...")
    
    while count < num_photos:
        ret, frame = cap.read()
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = face_cascade.detectMultiScale(gray, 1.1, 5, minSize=(80, 80))
        
        for (x, y, w, h) in faces:
            face = frame[y:y+h, x:x+w]
            cv2.imwrite(f"{save_dir}/{count:04d}.jpg", face)
            count += 1
            cv2.rectangle(frame, (x,y), (x+w,y+h), (0,255,0), 2)
        
        cv2.putText(frame, f"{count}/{num_photos}", (10,30),
                    cv2.FONT_HERSHEY_SIMPLEX, 1, (0,255,0), 2)
        cv2.imshow("Thu thập dữ liệu", frame)
        
        if cv2.waitKey(50) & 0xFF == ord('q'): break
        time.sleep(0.1)  # 10 FPS để đa dạng góc độ
    
    cap.release()
    cv2.destroyAllWindows()
    print(f"Đã lưu {count} ảnh vào {save_dir}")