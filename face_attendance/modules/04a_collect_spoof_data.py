import cv2
import numpy as np
import os, sys, time, argparse
import importlib

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from utils.config import CAMERA, DATA_DIR

_det = importlib.import_module("modules.01_face_detection")
FaceDetector = _det.FaceDetector

SPOOF_DIR      = os.path.join(DATA_DIR, "antispoofing")
REAL_DIR       = os.path.join(SPOOF_DIR, "real")
FAKE_DIR       = os.path.join(SPOOF_DIR, "fake")
TARGET_SAMPLES = 500 


def collect(label: str):
    save_dir = REAL_DIR if label == "real" else FAKE_DIR
    os.makedirs(save_dir, exist_ok=True)

    existing = len([f for f in os.listdir(save_dir)
                    if f.endswith(".jpg")])

    detector = FaceDetector()
    cap      = cv2.VideoCapture(CAMERA["source"])
    cap.set(cv2.CAP_PROP_FRAME_WIDTH,  CAMERA["width"])
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, CAMERA["height"])

    if not cap.isOpened():
        print("[Lỗi] Không mở được camera!")
        return

    label_vn = "NGƯỜI THẬT" if label == "real" else "ẢNH GIẢ (giơ ảnh in / màn hình)"
    color    = (0, 220, 100) if label == "real" else (0, 80, 220)

    print(f"\n{'='*55}")
    print(f"  Thu thập: {label_vn}")
    print(f"  Đã có  : {existing} ảnh")
    print(f"  Cần thêm: {max(0, TARGET_SAMPLES - existing)} ảnh")
    print(f"{'='*55}")

    if label == "fake":
        print("\n  HƯỚNG DẪN:")
        print("  - In ảnh khuôn mặt ra giấy → giơ trước camera")
        print("  - Hiện ảnh trên điện thoại → giơ trước camera")
        print("  - Thay đổi góc, khoảng cách, ánh sáng")

    print("\n  Nhấn SPACE để bắt đầu tự động chụp | A=auto | Q=thoát")

    count     = 0
    auto_mode = False
    last_cap  = 0

    while count + existing < TARGET_SAMPLES:
        ret, frame = cap.read()
        if not ret: break
        if CAMERA.get("flip", True):
            frame = cv2.flip(frame, 1)

        boxes   = detector.detect(frame)
        display = frame.copy()

        face_crop = None
        for box in boxes[:1]:
            x, y, w, h = box
            pad  = int(max(w, h) * 0.20)
            Hi, Wi = frame.shape[:2]
            x1 = max(0, x-pad); y1 = max(0, y-pad)
            x2 = min(Wi, x+w+pad); y2 = min(Hi, y+h+pad)
            face_crop = frame[y1:y2, x1:x2]

            cv2.rectangle(display, (x,y), (x+w,y+h), color, 2)

        now = time.time()
        if auto_mode and face_crop is not None and (now - last_cap) >= 0.2:
            idx   = existing + count
            fname = os.path.join(save_dir, f"{label}_{idx:05d}.jpg")
            face_resized = cv2.resize(face_crop, (128, 128))
            cv2.imwrite(fname, face_resized)
            count   += 1
            last_cap = now

        if face_crop is not None:
            preview = cv2.resize(face_crop, (96, 96))
            display[10:106, display.shape[1]-106:display.shape[1]-10] = preview
            cv2.rectangle(display,
                          (display.shape[1]-108, 8),
                          (display.shape[1]-8, 108),
                          color, 2)

        total   = existing + count
        prog_w  = int((total / TARGET_SAMPLES) * (CAMERA["width"] - 20))
        cv2.rectangle(display, (10, display.shape[0]-28),
                      (CAMERA["width"]-10, display.shape[0]-8), (50,50,50), -1)
        cv2.rectangle(display, (10, display.shape[0]-28),
                      (10+prog_w, display.shape[0]-8), color, -1)
        cv2.putText(display,
                    f"{total}/{TARGET_SAMPLES}  [{label_vn}]",
                    (14, display.shape[0]-12),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.48, (255,255,255), 1)

        mode_txt = "AUTO" if auto_mode else "THU CONG"
        cv2.putText(display, f"Mode: {mode_txt} | A=auto | SPACE=chup | Q=thoat",
                    (10, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (200,200,0), 1)

        if face_crop is None:
            cv2.putText(display, "! Khong thay khuon mat",
                        (10, 58), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0,80,220), 2)

        cv2.imshow(f"Thu thap du lieu — {label_vn}", display)
        key = cv2.waitKey(1) & 0xFF

        if key == ord('q'): break
        elif key == ord('a'):
            auto_mode = not auto_mode
            print(f"  [Mode] {'Tự động' if auto_mode else 'Thủ công'}")
        elif key == ord(' ') and face_crop is not None:
            idx   = existing + count
            fname = os.path.join(save_dir, f"{label}_{idx:05d}.jpg")
            cv2.imwrite(fname, cv2.resize(face_crop, (128, 128)))
            count += 1
            print(f"  [{existing+count}/{TARGET_SAMPLES}] Đã chụp!")

    cap.release()
    cv2.destroyAllWindows()

    total = existing + count
    print(f"\n[Hoàn thành] Đã lưu {count} ảnh mới (tổng: {total}) — {label_vn}")
    print(f"  Thư mục: {save_dir}")

    if total >= TARGET_SAMPLES:
        print(f"\n  Đủ dữ liệu! Chạy train:")
        print(f"  python modules/04b_anti_spoofing.py --train")
    else:
        print(f"\n  Cần thêm {TARGET_SAMPLES - total} ảnh nữa.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Thu thập dữ liệu Anti-Spoofing")
    parser.add_argument("--type", choices=["real","fake"], required=True,
                        help="real=người thật | fake=ảnh giả")
    args = parser.parse_args()
    collect(args.type)