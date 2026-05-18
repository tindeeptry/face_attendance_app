import cv2
import numpy as np
from typing import List, Tuple
import sys, os, time

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from utils.config import FACE_DETECTION, CAMERA

BBox = Tuple[int, int, int, int]  # (x, y, width, height)

class FaceDetector:
    def __init__(self):
        self.min_face = FACE_DETECTION["min_face_size"]

        cascade_path = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
        self._face_cascade = cv2.CascadeClassifier(cascade_path)

        cascade_path2 = cv2.data.haarcascades + "haarcascade_frontalface_alt2.xml"
        self._face_cascade2 = cv2.CascadeClassifier(cascade_path2)

        eye_path = cv2.data.haarcascades + "haarcascade_eye.xml"
        self._eye_cascade = cv2.CascadeClassifier(eye_path)

        if self._face_cascade.empty():
            raise RuntimeError(
                "[Lỗi] Không tải được Haar Cascade. "
                "Thử cài lại: pip install opencv-python"
            )

        print("[FaceDetector] OpenCV Haar Cascade sẵn sàng!")

    def detect(self, frame: np.ndarray) -> List[BBox]:
        if frame is None or frame.size == 0:
            return []

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        gray = cv2.equalizeHist(gray)

        faces1 = self._face_cascade.detectMultiScale(
            gray,
            scaleFactor  = 1.1,
            minNeighbors = 5,
            minSize      = (self.min_face, self.min_face),
            flags        = cv2.CASCADE_SCALE_IMAGE
        )

        faces2 = self._face_cascade2.detectMultiScale(
            gray,
            scaleFactor  = 1.1,
            minNeighbors = 5,
            minSize      = (self.min_face, self.min_face),
            flags        = cv2.CASCADE_SCALE_IMAGE
        )

        boxes = self._merge_detections(faces1, faces2)
        return boxes

    def _merge_detections(self, faces1, faces2) -> List[BBox]:
        all_boxes = []

        for arr in [faces1, faces2]:
            if len(arr) > 0:
                for (x, y, w, h) in arr:
                    all_boxes.append((int(x), int(y), int(w), int(h)))

        if len(all_boxes) <= 1:
            return all_boxes

        final = []
        used  = [False] * len(all_boxes)

        for i in range(len(all_boxes)):
            if used[i]:
                continue
            keep = True
            for j in range(len(final)):
                if self._iou(all_boxes[i], final[j]) > 0.4:
                    keep = False
                    break
            if keep:
                final.append(all_boxes[i])
            used[i] = True

        return final

    def _iou(self, boxA: BBox, boxB: BBox) -> float:
        ax, ay, aw, ah = boxA
        bx, by, bw, bh = boxB

        ix1 = max(ax, bx);          iy1 = max(ay, by)
        ix2 = min(ax+aw, bx+bw);    iy2 = min(ay+ah, by+bh)
        inter = max(0, ix2-ix1) * max(0, iy2-iy1)

        if inter == 0:
            return 0.0

        union = aw*ah + bw*bh - inter
        return inter / union

    def get_eyes(self, frame: np.ndarray, box: BBox) -> List[Tuple[int, int]]:
        x, y, w, h = box
        # Chỉ tìm mắt ở nửa trên khuôn mặt
        face_roi  = frame[y:y+h//2, x:x+w]
        gray_roi  = cv2.cvtColor(face_roi, cv2.COLOR_BGR2GRAY)
        gray_roi  = cv2.equalizeHist(gray_roi)

        eyes = self._eye_cascade.detectMultiScale(
            gray_roi,
            scaleFactor  = 1.1,
            minNeighbors = 5,
            minSize      = (20, 20)
        )

        eye_centers = []
        for (ex, ey, ew, eh) in eyes:
            cx = x + ex + ew // 2
            cy = y + ey + eh // 2
            eye_centers.append((cx, cy))

        return eye_centers[:2]

    def draw(
        self,
        frame     : np.ndarray,
        boxes     : List[BBox],
        color     : Tuple[int, int, int] = (0, 200, 100),
        show_eyes : bool = True
    ) -> np.ndarray:
        output = frame.copy()

        for (x, y, w, h) in boxes:
            cv2.rectangle(output, (x, y), (x+w, y+h), color, 2)

            L, T = 18, 3
            for px, py, dx, dy in [
                (x,   y,    1,  1), (x+w, y,   -1,  1),
                (x,   y+h,  1, -1), (x+w, y+h, -1, -1)
            ]:
                cv2.line(output, (px, py), (px+dx*L, py),  color, T)
                cv2.line(output, (px, py), (px, py+dy*L),  color, T)

            lbl = f"Face {w}x{h}"
            (tw, th), _ = cv2.getTextSize(lbl, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)
            cv2.rectangle(output, (x, y-th-10), (x+tw+6, y), color, -1)
            cv2.putText(output, lbl, (x+3, y-4),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0,0,0), 1, cv2.LINE_AA)

            if show_eyes:
                eyes = self.get_eyes(frame, (x, y, w, h))
                for (cx, cy) in eyes:
                    cv2.circle(output, (cx, cy), 5, (0, 255, 255), -1)
                    cv2.circle(output, (cx, cy), 5, (0,   0,   0),  1)

        cv2.putText(output, f"Khuon mat: {len(boxes)}",
                    (10, 30), cv2.FONT_HERSHEY_SIMPLEX,
                    0.7, color, 2, cv2.LINE_AA)
        return output

    def crop_faces(
        self,
        frame   : np.ndarray,
        boxes   : List[BBox],
        padding : float = 0.20
    ) -> List[np.ndarray]:
        H, W = frame.shape[:2]
        faces = []
        for (x, y, w, h) in boxes:
            pw = int(w * padding)
            ph = int(h * padding)
            x1 = max(0, x-pw);   y1 = max(0, y-ph)
            x2 = min(W, x+w+pw); y2 = min(H, y+h+ph)
            faces.append(frame[y1:y2, x1:x2].copy())
        return faces

def demo_webcam():
    detector = FaceDetector()
    cap = cv2.VideoCapture(CAMERA["source"])
    cap.set(cv2.CAP_PROP_FRAME_WIDTH,  CAMERA["width"])
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, CAMERA["height"])

    if not cap.isOpened():
        print("[Loi] Khong mo duoc camera!")
        return

    print("\n[Demo] Module 1 — Face Detection (OpenCV Haar Cascade)")
    print("Nhan Q de thoat  |  S de chup anh")
    print("─" * 50)

    fc, t0, snap = 0, time.time(), 0

    while True:
        ret, frame = cap.read()
        if not ret:
            print("[Loi] Khong doc duoc frame.")
            break

        if CAMERA.get("flip", True):
            frame = cv2.flip(frame, 1)

        t1    = time.perf_counter()
        boxes = detector.detect(frame)
        ms    = (time.perf_counter() - t1) * 1000

        output = detector.draw(frame, boxes, show_eyes=True)

        fc  += 1
        fps  = fc / (time.time() - t0)
        cv2.putText(output,
                    f"FPS: {fps:.1f}  |  Detect: {ms:.1f}ms",
                    (10, output.shape[0]-10),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (180,180,180), 1)

        cv2.imshow("Module 1 - Face Detection", output)
        key = cv2.waitKey(1) & 0xFF

        if key == ord('q'):
            break
        elif key == ord('s'):
            fname = f"snapshot_{snap:03d}.jpg"
            cv2.imwrite(fname, output)
            print(f"[Luu] {fname}")
            snap += 1

    cap.release()
    cv2.destroyAllWindows()
    print(f"\n[Ket qua] FPS trung binh: {fc/(time.time()-t0):.1f}")

def demo_image(image_path: str):
    frame = cv2.imread(image_path)
    if frame is None:
        print(f"[Loi] Khong doc duoc: {image_path}")
        return
    detector = FaceDetector()
    boxes    = detector.detect(frame)
    print(f"[Ket qua] Phat hien {len(boxes)} khuon mat:")
    for i, b in enumerate(boxes):
        print(f"  [{i+1}] x={b[0]}, y={b[1]}, w={b[2]}, h={b[3]}")
    cv2.imshow("Face Detection", detector.draw(frame, boxes))
    cv2.waitKey(0)
    cv2.destroyAllWindows()

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Module 1: Face Detection")
    parser.add_argument("--image", default=None, help="Duong dan anh tinh")
    args = parser.parse_args()

    if args.image:
        demo_image(args.image)
    else:
        demo_webcam()