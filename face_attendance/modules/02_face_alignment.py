import cv2
import numpy as np
from typing import Tuple, List, Optional
import sys, os, time

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from utils.config import FACE_ALIGNMENT, CAMERA
import importlib, sys as _sys
_mod = importlib.import_module("modules.01_face_detection")
FaceDetector = _mod.FaceDetector
BBox = _mod.BBox

# Kích thước đầu ra chuẩn
OUTPUT_SIZE = FACE_ALIGNMENT["output_size"]   # (112, 112)

LEFT_EYE_TARGET  = (0.35, 0.35)   # (x_ratio, y_ratio)
RIGHT_EYE_TARGET = (0.65, 0.35)


class FaceAligner:
    
    def __init__(self):
        self.output_size    = OUTPUT_SIZE
        self.left_eye_tgt   = LEFT_EYE_TARGET
        self.right_eye_tgt  = RIGHT_EYE_TARGET
        print(f"[FaceAligner] Khởi động OK — output: {self.output_size[0]}x{self.output_size[1]}px")

    # ── Căn chỉnh chính ───────────────────────────────────────────────────────
    def align(
        self,
        frame     : np.ndarray,
        box       : BBox,
        left_eye  : Tuple[int, int],
        right_eye : Tuple[int, int],
    ) -> Optional[np.ndarray]:
        
        if frame is None or frame.size == 0:
            return None

        try:
            # ── Bước 1: Tính góc nghiêng ──────────────────────────────────────
            angle = self._calc_angle(left_eye, right_eye)

            # ── Bước 2: Tính ma trận biến đổi Affine ─────────────────────────
            M = self._get_affine_matrix(left_eye, right_eye)

            # ── Bước 3: Áp dụng biến đổi Affine lên toàn frame ───────────────
            W, H = self.output_size
            aligned = cv2.warpAffine(
                frame, M, (W, H),
                flags       = cv2.INTER_CUBIC,
                borderMode  = cv2.BORDER_REPLICATE
            )

            return aligned

        except Exception as e:
            print(f"[FaceAligner] Lỗi align: {e}")
            return None

    def align_from_box(
        self,
        frame    : np.ndarray,
        box      : BBox,
        detector : FaceDetector
    ) -> Optional[np.ndarray]:
        
        eyes = detector.get_eyes(frame, box)

        if len(eyes) < 2:
            # Không phát hiện đủ 2 mắt → crop thẳng không xoay
            return self._simple_crop(frame, box)

        # Sắp xếp: mắt trái (x nhỏ hơn) và mắt phải (x lớn hơn)
        eyes_sorted = sorted(eyes, key=lambda e: e[0])
        left_eye, right_eye = eyes_sorted[0], eyes_sorted[1]

        return self.align(frame, box, left_eye, right_eye)

    # ── Các hàm tính toán nội bộ ──────────────────────────────────────────────
    def _calc_angle(
        self,
        left_eye  : Tuple[int, int],
        right_eye : Tuple[int, int]
    ) -> float:
        """Tính góc nghiêng (độ) giữa 2 mắt so với đường ngang."""
        dx = right_eye[0] - left_eye[0]
        dy = right_eye[1] - left_eye[1]
        return np.degrees(np.arctan2(dy, dx))

    def _get_affine_matrix(
        self,
        left_eye  : Tuple[int, int],
        right_eye : Tuple[int, int]
    ) -> np.ndarray:
        
        W, H = self.output_size

        # Vị trí mắt mục tiêu trong ảnh đầu ra (pixel)
        lx_t = self.left_eye_tgt[0]  * W
        ly_t = self.left_eye_tgt[1]  * H
        rx_t = self.right_eye_tgt[0] * W
        ry_t = self.right_eye_tgt[1] * H

        # Tọa độ nguồn và đích
        src = np.float32([left_eye, right_eye])
        dst = np.float32([(lx_t, ly_t), (rx_t, ry_t)])

        # Similarity transform (xoay + scale + dịch, không biến dạng)
        M = self._similarity_transform(src, dst)
        return M

    def _similarity_transform(
        self,
        src : np.ndarray,
        dst : np.ndarray
    ) -> np.ndarray:
        
        # Vector từ điểm 1 đến điểm 2 trong ảnh nguồn và ảnh đích
        s_vec = src[1] - src[0]   # vector mắt phải - mắt trái (nguồn)
        d_vec = dst[1] - dst[0]   # vector mắt phải - mắt trái (đích)

        # Tỉ lệ scale
        s_len = np.linalg.norm(s_vec)
        d_len = np.linalg.norm(d_vec)
        scale = d_len / (s_len + 1e-6)

        # Góc xoay
        angle_s = np.arctan2(s_vec[1], s_vec[0])
        angle_d = np.arctan2(d_vec[1], d_vec[0])
        angle   = angle_d - angle_s

        # Ma trận xoay + scale
        cos_a = scale * np.cos(angle)
        sin_a = scale * np.sin(angle)

        # Tính translation sao cho mắt trái nguồn → mắt trái đích
        tx = dst[0][0] - (cos_a * src[0][0] - sin_a * src[0][1])
        ty = dst[0][1] - (sin_a * src[0][0] + cos_a * src[0][1])

        M = np.float32([
            [cos_a, -sin_a, tx],
            [sin_a,  cos_a, ty]
        ])
        return M

    def _simple_crop(
        self,
        frame : np.ndarray,
        box   : BBox
    ) -> Optional[np.ndarray]:
        
        H_img, W_img = frame.shape[:2]
        x, y, w, h   = box

        # Thêm padding 10%
        pad_w = int(w * 0.10)
        pad_h = int(h * 0.10)
        x1 = max(0, x - pad_w);    y1 = max(0, y - pad_h)
        x2 = min(W_img, x+w+pad_w); y2 = min(H_img, y+h+pad_h)

        face = frame[y1:y2, x1:x2]
        if face.size == 0:
            return None

        return cv2.resize(face, self.output_size, interpolation=cv2.INTER_CUBIC)

    # ── Hiển thị so sánh trước/sau ────────────────────────────────────────────
    def draw_alignment_info(
        self,
        frame     : np.ndarray,
        box       : BBox,
        left_eye  : Tuple[int, int],
        right_eye : Tuple[int, int]
    ) -> np.ndarray:
        
        output = frame.copy()
        x, y, w, h = box

        # Vẽ bounding box khuôn mặt
        cv2.rectangle(output, (x, y), (x+w, y+h), (0, 200, 100), 2)

        # Vẽ đường nối 2 mắt
        cv2.line(output, left_eye, right_eye, (0, 255, 255), 2)

        # Vẽ điểm mắt
        for pt, label in [(left_eye, "L"), (right_eye, "R")]:
            cv2.circle(output, pt, 6,  (0, 255, 255), -1)
            cv2.circle(output, pt, 6,  (0,   0,   0),  1)
            cv2.putText(output, label,
                        (pt[0]+8, pt[1]-5),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0,255,255), 1)

        # Tính và hiển thị góc nghiêng
        angle = self._calc_angle(left_eye, right_eye)
        mid_x = (left_eye[0] + right_eye[0]) // 2
        mid_y = (left_eye[1] + right_eye[1]) // 2
        cv2.putText(output,
                    f"Goc: {angle:.1f} deg",
                    (mid_x - 40, mid_y - 15),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 200, 0), 1)

        return output

    def make_comparison(
        self,
        frame   : np.ndarray,
        aligned : np.ndarray
    ) -> np.ndarray:
        
        h_out = self.output_size[1]
        # Thu nhỏ frame gốc về cùng chiều cao
        ratio  = h_out / frame.shape[0]
        w_new  = int(frame.shape[1] * ratio)
        left_  = cv2.resize(frame,   (w_new, h_out))
        right_ = cv2.resize(aligned, self.output_size)

        # Thêm nhãn
        for img, lbl in [(left_, "Truoc"), (right_, "Sau (112x112)")]:
            cv2.putText(img, lbl, (5, 18),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0,230,100), 1)

        # Đường phân cách
        sep = np.full((h_out, 3, 3), 80, dtype=np.uint8)
        return np.hstack([left_, sep, right_])


# ─── Demo webcam ──────────────────────────────────────────────────────────────
def demo_webcam():
    detector = FaceDetector()
    aligner  = FaceAligner()
    cap      = cv2.VideoCapture(CAMERA["source"])
    cap.set(cv2.CAP_PROP_FRAME_WIDTH,  CAMERA["width"])
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, CAMERA["height"])

    if not cap.isOpened():
        print("[Loi] Khong mo duoc camera!")
        return

    print("\n[Demo] Module 2 — Face Alignment")
    print("Nhan Q de thoat  |  S de luu anh")
    print("─" * 50)

    fc, t0, snap = 0, time.time(), 0

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        if CAMERA.get("flip", True):
            frame = cv2.flip(frame, 1)

        boxes = detector.detect(frame)
        display = frame.copy()

        aligned_show = None

        for box in boxes[:1]:   # Chỉ xử lý khuôn mặt đầu tiên
            eyes = detector.get_eyes(frame, box)

            if len(eyes) >= 2:
                eyes_sorted  = sorted(eyes, key=lambda e: e[0])
                left_eye     = eyes_sorted[0]
                right_eye    = eyes_sorted[1]

                # Vẽ thông tin căn chỉnh lên frame chính
                display = aligner.draw_alignment_info(
                    display, box, left_eye, right_eye
                )

                # Thực hiện căn chỉnh
                aligned = aligner.align(frame, box, left_eye, right_eye)
                if aligned is not None:
                    aligned_show = aligned
            else:
                # Không đủ mắt → crop đơn giản
                x, y, w, h = box
                cv2.rectangle(display, (x,y),(x+w,y+h),(0,200,100),2)
                cv2.putText(display, "Khong du mat",
                            (x, y-8), cv2.FONT_HERSHEY_SIMPLEX,
                            0.5, (0,100,255), 1)
                aligned_show = aligner._simple_crop(frame, box)

        # Hiển thị ảnh đã căn chỉnh ở góc trên phải
        if aligned_show is not None:
            ah, aw = aligned_show.shape[:2]
            scale  = 1.5
            aw2    = int(aw * scale)
            ah2    = int(ah * scale)
            preview = cv2.resize(aligned_show, (aw2, ah2))

            # Viền trắng xung quanh preview
            cv2.rectangle(display,
                          (display.shape[1]-aw2-12, 8),
                          (display.shape[1]-8, ah2+12),
                          (200,200,200), 2)
            display[10:10+ah2, display.shape[1]-aw2-10:display.shape[1]-10] = preview
            cv2.putText(display, "Aligned 112x112",
                        (display.shape[1]-aw2-10, ah2+26),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.45, (200,200,200), 1)

        # FPS
        fc += 1
        fps = fc / (time.time() - t0)
        cv2.putText(display, f"FPS: {fps:.1f}",
                    (10, display.shape[0]-10),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (180,180,180), 1)

        cv2.imshow("Module 2 - Face Alignment", display)
        key = cv2.waitKey(1) & 0xFF

        if key == ord('q'):
            break
        elif key == ord('s') and aligned_show is not None:
            fname = f"aligned_{snap:03d}.jpg"
            cv2.imwrite(fname, aligned_show)
            print(f"[Luu] {fname} — kich thuoc: {aligned_show.shape[1]}x{aligned_show.shape[0]}")
            snap += 1

    cap.release()
    cv2.destroyAllWindows()


def demo_image(image_path: str):
    frame    = cv2.imread(image_path)
    if frame is None:
        print(f"[Loi] Khong doc duoc: {image_path}")
        return

    detector = FaceDetector()
    aligner  = FaceAligner()
    boxes    = detector.detect(frame)

    if not boxes:
        print("[Ket qua] Khong phat hien khuon mat nao.")
        return

    print(f"[Ket qua] Phat hien {len(boxes)} khuon mat, dang can chinh...")
    results = []

    for i, box in enumerate(boxes):
        aligned = aligner.align_from_box(frame, box, detector)
        if aligned is not None:
            comparison = aligner.make_comparison(frame, aligned)
            results.append(comparison)
            cv2.imshow(f"Khuon mat {i+1} — Truoc va Sau", comparison)
            print(f"  [{i+1}] Can chinh thanh cong: {aligned.shape[1]}x{aligned.shape[0]}px")

    cv2.waitKey(0)
    cv2.destroyAllWindows()


# ─── Entry point ──────────────────────────────────────────────────────────────
if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Module 2: Face Alignment")
    parser.add_argument("--image", default=None, help="Duong dan anh tinh")
    args = parser.parse_args()

    if args.image:
        demo_image(args.image)
    else:
        demo_webcam()