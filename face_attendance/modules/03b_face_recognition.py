import cv2
import numpy as np
import os, sys, time
import importlib
from datetime import datetime
from typing import Tuple, List

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from utils.config import (
    CAMERA, FACE_DIR, EMBED_DIR,
    RECOGNITION, FACE_ALIGNMENT, ATTENDANCE
)
from utils.Database import AttendanceDB
from utils.Location import get_location_async, get_location

_det = importlib.import_module("modules.01_face_detection")
FaceDetector = _det.FaceDetector

_enh = importlib.import_module("modules.03_enhancement")
ImageEnhancer = _enh.ImageEnhancer

OUTPUT_SIZE = FACE_ALIGNMENT["output_size"]
MODEL_PATH  = os.path.join(EMBED_DIR, "lbph_model.xml")
LABEL_PATH  = os.path.join(EMBED_DIR, "labels.txt")
THRESHOLD   = RECOGNITION.get("threshold_lbph", 130)


def imread_unicode(path: str):
    try:
        buf = np.fromfile(path, dtype=np.uint8)
        img = cv2.imdecode(buf, cv2.IMREAD_COLOR)
        return img
    except Exception:
        return None


def imwrite_unicode(path: str, img: np.ndarray) -> bool:
    try:
        ext = os.path.splitext(path)[1].lower()
        ret, buf = cv2.imencode(ext, img)
        if ret:
            buf.tofile(path)
            return True
        return False
    except Exception:
        return False

class FaceTrainer:
    def train(self):
        print("\n[Train] Đọc dữ liệu...")

        if not os.path.exists(FACE_DIR):
            raise FileNotFoundError(f"Không tìm thấy: {FACE_DIR}")

        persons = sorted([
            d for d in os.listdir(FACE_DIR)
            if os.path.isdir(os.path.join(FACE_DIR, d))
        ])
        if not persons:
            raise ValueError("Chưa có ai đăng ký!")

        print(f"  {len(persons)} người: {persons}")
        faces, labels, valid_persons = [], [], []
        enhancer = ImageEnhancer()

        for lid, person in enumerate(persons):
            pdir   = os.path.join(FACE_DIR, person)
            images = [f for f in os.listdir(pdir)
                      if f.lower().endswith((".jpg",".jpeg",".png"))]
            print(f"  [{lid}] {person}: {len(images)} ảnh")

            ok_count = 0
            for fn in images:
                fpath = os.path.join(pdir, fn)
                img   = imread_unicode(fpath)
                if img is None:
                    continue
                try:
                    enhanced = enhancer.enhance(img, "auto")
                    gray     = cv2.cvtColor(enhanced, cv2.COLOR_BGR2GRAY)
                    gray     = cv2.resize(gray, OUTPUT_SIZE)
                    faces.append(gray)
                    labels.append(lid)
                    ok_count += 1
                except Exception as e:
                    print(f"    ⚠ Lỗi xử lý {fn}: {e}")

            print(f"    → OK: {ok_count} ảnh")
            if ok_count > 0:
                valid_persons.append(person)

        if not faces:
            raise ValueError(
                "Không đọc được ảnh nào!\n"
                "Nguyên nhân thường gặp:\n"
                "  - Tên thư mục có dấu tiếng Việt (đổi thành không dấu)\n"
                "  - Thư mục rỗng\n"
                "  - Ảnh bị lỗi"
            )

        if len(valid_persons) < len(persons):
            print(f"\n  ⚠ Bỏ qua người không có ảnh hợp lệ")
            name_to_id = {n:i for i,n in enumerate(valid_persons)}
            # Rebuild với valid IDs
            new_faces, new_labels = [], []
            all_persons_ordered = persons
            for f, l in zip(faces, labels):
                name = all_persons_ordered[l]
                if name in name_to_id:
                    new_faces.append(f)
                    new_labels.append(name_to_id[name])
            faces, labels = new_faces, new_labels
            persons = valid_persons

        print(f"\n[Train] {len(faces)} ảnh từ {len(persons)} người — đang train LBPH...")
        t0 = time.time()

        rec = cv2.face.LBPHFaceRecognizer_create(
            radius=1, neighbors=8, grid_x=8, grid_y=8, threshold=200.0)
        rec.train(faces, np.array(labels))

        os.makedirs(EMBED_DIR, exist_ok=True)
        rec.save(MODEL_PATH)
        with open(LABEL_PATH, "w", encoding="utf-8") as f:
            f.write("\n".join(persons))

        print(f"[Train] Xong trong {time.time()-t0:.2f}s!")
        print(f"  Model: {MODEL_PATH}")
        print(f"  Nhãn : {persons}")
        return len(faces), persons

class FaceRecognizer:
    def __init__(self):
        if not os.path.exists(MODEL_PATH):
            raise FileNotFoundError(
                "Chưa có model! Chạy: python modules/06b_face_recognition.py --train")

        self._recognizer = cv2.face.LBPHFaceRecognizer_create()
        self._recognizer.read(MODEL_PATH)
        with open(LABEL_PATH, "r", encoding="utf-8") as f:
            self._labels = [l.strip() for l in f if l.strip()]

        self._enhancer = ImageEnhancer()
        self._db        = AttendanceDB()
        self._threshold = THRESHOLD

        print(f"[FaceRecognizer] OK — {len(self._labels)} người: {self._labels}")

    def predict(self, face_bgr: np.ndarray) -> Tuple[str, float]:
        enhanced = self._enhancer.enhance(face_bgr, "auto")
        gray     = cv2.cvtColor(enhanced, cv2.COLOR_BGR2GRAY)
        gray     = cv2.resize(gray, OUTPUT_SIZE)
        lid, conf = self._recognizer.predict(gray)
        if conf > self._threshold:
            return RECOGNITION["unknown_label"], conf
        if 0 <= lid < len(self._labels):
            return self._labels[lid], conf
        return RECOGNITION["unknown_label"], conf

    def log_attendance(self, name: str, confidence: float, location=None) -> dict:
        return self._db.log(name=name, confidence=confidence, location=location)

    def get_cooldown_left(self, name: str) -> int:
        return self._db.get_cooldown_left(name)

def demo_webcam():
    detector   = FaceDetector()
    recognizer = FaceRecognizer()
    cap        = cv2.VideoCapture(CAMERA["source"])
    cap.set(cv2.CAP_PROP_FRAME_WIDTH,  CAMERA["width"])
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, CAMERA["height"])

    current_location = [None]
    def on_loc(loc):
        current_location[0] = loc
        if loc: print(f"[Vị trí] {loc.address or loc.city}")
    get_location_async(on_loc)

    print("\n[Demo] Module 6 — Nhận diện + GPS")
    print("Nhấn Q để thoát")

    fc, t0, pred_every = 0, time.time(), 6
    cached = []

    while True:
        ret, frame = cap.read()
        if not ret: break
        if CAMERA.get("flip", True):
            frame = cv2.flip(frame, 1)

        fc += 1
        display = frame.copy()
        boxes   = detector.detect(frame)

        if fc % pred_every == 0:
            cached = []
            for box in boxes:
                x,y,w,h = box
                Hi,Wi   = frame.shape[:2]
                face = frame[max(0,y):min(Hi,y+h), max(0,x):min(Wi,x+w)]
                if face.size == 0: continue
                name, conf = recognizer.predict(face)
                cached.append((name, conf, box))
                if name != RECOGNITION["unknown_label"]:
                    recognizer.log_attendance(name, conf, current_location[0])

        for (name, conf, box) in cached:
            x,y,w,h  = box
            is_known = name != RECOGNITION["unknown_label"]
            color    = (0,200,100) if is_known else (0,0,220)
            cv2.rectangle(display,(x,y),(x+w,y+h),color,2)
            cd = recognizer.get_cooldown_left(name)
            status = f"Da cham ({cd}s)" if (is_known and cd>0) \
                     else (f"conf={conf:.0f}" if is_known else "UNKNOWN")
            label = f"{name} [{status}]"
            (tw,th),_ = cv2.getTextSize(label,cv2.FONT_HERSHEY_SIMPLEX,0.55,1)
            cv2.rectangle(display,(x,y-th-12),(x+tw+8,y),color,-1)
            cv2.putText(display,label,(x+4,y-4),
                        cv2.FONT_HERSHEY_SIMPLEX,0.55,
                        (0,0,0) if is_known else (255,255,255),1,cv2.LINE_AA)

        fps = fc/(time.time()-t0)
        cv2.putText(display,f"FPS: {fps:.1f}",(10,30),
                    cv2.FONT_HERSHEY_SIMPLEX,0.65,(180,180,180),1)
        cv2.imshow("Module 6 - Face Recognition", display)
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--train", action="store_true")
    parser.add_argument("--log",   action="store_true")
    args = parser.parse_args()

    if args.train:
        FaceTrainer().train()
    elif args.log:
        AttendanceDB().report_today()
    else:
        demo_webcam()