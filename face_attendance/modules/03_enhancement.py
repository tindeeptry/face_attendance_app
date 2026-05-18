import cv2
import numpy as np
from typing import Tuple
import sys, os, time

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from utils.config import ENHANCEMENT, CAMERA

class ImageEnhancer:   
    def __init__(self):
        cfg = ENHANCEMENT
        self.method      = cfg["method"]
        self.clahe_clip  = cfg["clahe_clip"]
        self.clahe_grid  = cfg["clahe_grid"]
        self.gamma       = cfg["gamma_value"]
        self.dark_thresh = cfg["auto_thresh"]["dark_mean"]
        self.bright_thresh = cfg["auto_thresh"]["bright_mean"]

        self._clahe = cv2.createCLAHE(
            clipLimit    = self.clahe_clip,
            tileGridSize = self.clahe_grid
        )

        self._gamma_table = self._build_gamma_table(self.gamma)

        print(f"[ImageEnhancer] OK — method={self.method}, "
              f"clahe_clip={self.clahe_clip}, gamma={self.gamma}")

    def enhance(self, image: np.ndarray, method: str = None) -> np.ndarray:
        
        if image is None or image.size == 0:
            return image

        m = method or self.method

        if m == "auto":
            return self._auto_enhance(image)
        elif m == "clahe":
            return self._apply_clahe(image)
        elif m == "gamma":
            return self._apply_gamma(image)
        elif m == "retinex":
            return self._apply_retinex(image)
        elif m == "none":
            return image.copy()
        else:
            return self._auto_enhance(image)

    def get_brightness(self, image: np.ndarray) -> float:
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        return float(np.mean(gray))

    def get_condition(self, image: np.ndarray) -> str:
        mean = self.get_brightness(image)
        if mean < self.dark_thresh:
            return "dark"
        elif mean > self.bright_thresh:
            return "bright"
        return "normal"

    def _auto_enhance(self, image: np.ndarray) -> np.ndarray:
        condition = self.get_condition(image)
        if condition == "dark":
            return self._apply_clahe(image)
        elif condition == "bright":
            return self._apply_gamma(image, gamma=0.6) 
        return self._apply_clahe(image, clip=1.0)
    
    def _apply_clahe(
        self,
        image : np.ndarray,
        clip  : float = None
    ) -> np.ndarray:
        
        if clip is not None and clip != self.clahe_clip:
            clahe = cv2.createCLAHE(clipLimit=clip, tileGridSize=self.clahe_grid)
        else:
            clahe = self._clahe

        lab = cv2.cvtColor(image, cv2.COLOR_BGR2LAB)
        l, a, b = cv2.split(lab)
        l_enhanced = clahe.apply(l)
        lab_enhanced = cv2.merge([l_enhanced, a, b])
        return cv2.cvtColor(lab_enhanced, cv2.COLOR_LAB2BGR)

    def _apply_gamma(
        self,
        image : np.ndarray,
        gamma : float = None
    ) -> np.ndarray:
        
        if gamma is not None and gamma != self.gamma:
            table = self._build_gamma_table(gamma)
        else:
            table = self._gamma_table

        return cv2.LUT(image, table)

    def _apply_retinex(self, image: np.ndarray) -> np.ndarray:
        
        img_f = image.astype(np.float32) + 1.0

        result = np.zeros_like(img_f)
        sigma  = 80  

        for i in range(3):  
            blur = cv2.GaussianBlur(img_f[:,:,i], (0,0), sigma)
            result[:,:,i] = np.log(img_f[:,:,i]) - np.log(blur + 1.0)

        result = cv2.normalize(result, None, 0, 255, cv2.NORM_MINMAX)
        return result.astype(np.uint8)

    def _build_gamma_table(self, gamma: float) -> np.ndarray:
        inv_gamma = 1.0 / gamma
        table = np.array([
            ((i / 255.0) ** inv_gamma) * 255
            for i in range(256)
        ], dtype=np.uint8)
        return table

    def draw_info(
        self,
        frame    : np.ndarray,
        enhanced : np.ndarray
    ) -> np.ndarray:
        output = frame.copy()

        brightness  = self.get_brightness(frame)
        condition   = self.get_condition(frame)

        color_map = {
            "dark"  : (0, 100, 255),  
            "bright": (255, 200, 0), 
            "normal": (0, 200, 100),
        }
        color = color_map[condition]

        label_map = {
            "dark"  : "TOI — Dang tang sang (CLAHE)",
            "bright": "CHOI — Dang giam sang (Gamma)",
            "normal": "BINH THUONG",
        }

        cv2.putText(output,
                    f"Do sang: {brightness:.0f}/255",
                    (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.65, color, 2)
        cv2.putText(output,
                    label_map[condition],
                    (10, 58), cv2.FONT_HERSHEY_SIMPLEX, 0.55, color, 1)

        return output

    def make_comparison(
        self,
        original : np.ndarray,
        enhanced : np.ndarray
    ) -> np.ndarray:
        h = min(original.shape[0], enhanced.shape[0])
        left  = cv2.resize(original, (int(original.shape[1]*h/original.shape[0]), h))
        right = cv2.resize(enhanced, (int(enhanced.shape[1]*h/enhanced.shape[0]), h))

        for img, lbl in [(left, "Goc"), (right, "Enhanced")]:
            brightness = self.get_brightness(img)
            cv2.putText(img, f"{lbl} (mean={brightness:.0f})",
                        (5, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0,230,100), 1)

        sep = np.full((h, 3, 3), 60, dtype=np.uint8)
        return np.hstack([left, sep, right])

def demo_webcam():
    enhancer = ImageEnhancer()
    cap = cv2.VideoCapture(CAMERA["source"])
    cap.set(cv2.CAP_PROP_FRAME_WIDTH,  CAMERA["width"])
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, CAMERA["height"])

    print("\n[Demo] Module 5 — Image Enhancement")
    print("Phim: Q=thoat | 1=auto | 2=clahe | 3=gamma | 4=retinex | 5=none")
    print("─" * 55)

    method = "auto"
    fc, t0 = 0, time.time()

    while True:
        ret, frame = cap.read()
        if not ret:
            break
        if CAMERA.get("flip", True):
            frame = cv2.flip(frame, 1)

        enhanced = enhancer.enhance(frame, method)
        info     = enhancer.draw_info(frame, enhanced)

        comparison = enhancer.make_comparison(info, enhanced)

        fc  += 1
        fps  = fc / (time.time() - t0)
        cv2.putText(comparison,
                    f"FPS: {fps:.1f} | Method: {method}",
                    (10, comparison.shape[0]-10),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (180,180,180), 1)

        cv2.imshow("Module 5 - Image Enhancement", comparison)
        key = cv2.waitKey(1) & 0xFF

        if   key == ord('q'): break
        elif key == ord('1'): method = "auto";    print("[Method] Auto")
        elif key == ord('2'): method = "clahe";   print("[Method] CLAHE")
        elif key == ord('3'): method = "gamma";   print("[Method] Gamma")
        elif key == ord('4'): method = "retinex"; print("[Method] Retinex")
        elif key == ord('5'): method = "none";    print("[Method] None")

    cap.release()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    demo_webcam()