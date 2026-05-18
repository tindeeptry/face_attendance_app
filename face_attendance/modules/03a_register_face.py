import cv2
import numpy as np
import os, sys, time

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from utils.config import CAMERA, FACE_DIR, FACE_ALIGNMENT
import importlib

_det = importlib.import_module("modules.01_face_detection")
FaceDetector = _det.FaceDetector

_enh = importlib.import_module("modules.03_enhancement")
ImageEnhancer = _enh.ImageEnhancer

OUTPUT_SIZE = FACE_ALIGNMENT["output_size"]
N_SAMPLES   = 150  


def register(name: str = None):
   
    if not name:
        name = input("\n[Dang ky] Nhap ten nhan vien: ").strip()
    if not name:
        print("[Loi] Ten khong duoc de trong!")
        return

    save_dir = os.path.join(FACE_DIR, name)
    os.makedirs(save_dir, exist_ok=True)

    existing = len([f for f in os.listdir(save_dir) if f.endswith(".jpg")])

    detector = FaceDetector()
    enhancer = ImageEnhancer()
    cap      = cv2.VideoCapture(CAMERA["source"])
    cap.set(cv2.CAP_PROP_FRAME_WIDTH,  CAMERA["width"])
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, CAMERA["height"])

    if not cap.isOpened():
        print("[Loi] Khong mo duoc camera!")
        return

    print(f"\n[Dang ky] Dang thu thap anh cho: '{name}'")
    print(f"  → Luu vao: {save_dir}")
    print(f"  → Can thu thap: {N_SAMPLES} anh")
    if existing > 0:
        print(f"  → Da co san: {existing} anh")
    print("\n  Nhìn thẳng vào camera, từ từ xoay mặt nhẹ.")
    print("  Nhan SPACE de chup | Q de huy")
    print("─" * 150)

    count      = 0
    auto_mode  = False  
    last_cap   = 0

    while count < N_SAMPLES:
        ret, frame = cap.read()
        if not ret:
            break
        if CAMERA.get("flip", True):
            frame = cv2.flip(frame, 1)

        boxes = detector.detect(frame)
        display = frame.copy()

        face_found = False

        for box in boxes[:1]:
            x, y, w, h = box
            face_found = True

            pad   = int(max(w, h) * 0.1)
            H_img, W_img = frame.shape[:2]
            x1 = max(0, x-pad);    y1 = max(0, y-pad)
            x2 = min(W_img, x+w+pad); y2 = min(H_img, y+h+pad)
            face_crop = frame[y1:y2, x1:x2]

            if face_crop.size == 0:
                continue

            face_enhanced = enhancer.enhance(face_crop, "auto")
            face_resized  = cv2.resize(face_enhanced, OUTPUT_SIZE)

            now = time.time()
            if auto_mode and (now - last_cap) >= 0.3:
                idx      = existing + count
                filename = os.path.join(save_dir, f"{name}_{idx:04d}.jpg")
                cv2.imwrite(filename, face_resized)
                count   += 1
                last_cap = now

            color = (0, 200, 100) if face_found else (0, 0, 200)
            cv2.rectangle(display, (x, y), (x+w, y+h), color, 2)

            preview_size = 100
            preview = cv2.resize(face_resized, (preview_size, preview_size))
            display[10:10+preview_size,
                    display.shape[1]-preview_size-10:display.shape[1]-10] = preview

        progress = int((count / N_SAMPLES) * (CAMERA["width"] - 20))
        cv2.rectangle(display,
                      (10, display.shape[0]-30),
                      (CAMERA["width"]-10, display.shape[0]-10),
                      (50, 50, 50), -1)
        cv2.rectangle(display,
                      (10, display.shape[0]-30),
                      (10+progress, display.shape[0]-10),
                      (0, 200, 100), -1)
        cv2.putText(display,
                    f"{count}/{N_SAMPLES} anh — {name}",
                    (14, display.shape[0]-14),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255,255,255), 1)

        mode_txt = "AUTO" if auto_mode else "THU CONG (SPACE de chup)"
        cv2.putText(display, f"Mode: {mode_txt}  |  A=auto  |  Q=huy",
                    (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200,200,0), 1)

        if not face_found:
            cv2.putText(display, "! Khong thay khuon mat !",
                        (10, 60), cv2.FONT_HERSHEY_SIMPLEX,
                        0.65, (0, 0, 255), 2)

        cv2.imshow(f"Dang ky — {name}", display)
        key = cv2.waitKey(1) & 0xFF

        if key == ord('q'):
            print("\n[Huy] Da huy dang ky.")
            cap.release()
            cv2.destroyAllWindows()
            return
        elif key == ord(' ') and face_found:
            idx      = existing + count
            filename = os.path.join(save_dir, f"{name}_{idx:04d}.jpg")
            face_crop_r = cv2.resize(
                enhancer.enhance(
                    frame[max(0,y-pad):min(frame.shape[0],y+h+pad),
                          max(0,x-pad):min(frame.shape[1],x+w+pad)],
                    "auto"
                ), OUTPUT_SIZE
            )
            cv2.imwrite(filename, face_crop_r)
            count += 1
            print(f"  [{count}/{N_SAMPLES}] Da chup!")
        elif key == ord('a'):
            auto_mode = not auto_mode
            print(f"  [Mode] {'Tu dong' if auto_mode else 'Thu cong'}")

    cap.release()
    cv2.destroyAllWindows()

    total = existing + count
    print(f"\n[Hoan thanh] Da luu {count} anh moi (tong: {total}) cho '{name}'")
    print(f"  → Thu muc: {save_dir}")
    print(f"\n  Chay tiep: python modules/03b_face_recognition.py --train")

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Dang ky khuon mat moi")
    parser.add_argument("--name", default=None, help="Ten nhan vien")
    args = parser.parse_args()
    register(name=args.name)