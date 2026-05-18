import cv2
import numpy as np
import os, sys, time, argparse, pickle
import importlib
from typing import Tuple, Optional

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from utils.config import CAMERA, DATA_DIR, MODEL_DIR

_det = importlib.import_module("modules.01_face_detection")
FaceDetector = _det.FaceDetector

_enh = importlib.import_module("modules.03_enhancement")
ImageEnhancer = _enh.ImageEnhancer

SPOOF_DIR  = os.path.join(DATA_DIR, "antispoofing")
REAL_DIR   = os.path.join(SPOOF_DIR, "real")
FAKE_DIR   = os.path.join(SPOOF_DIR, "fake")
MODEL_PATH = os.path.join(MODEL_DIR, "antispoofing_svm.pkl")

FACE_SIZE  = (64, 64)
THRESHOLD  = 0.75 

def extract_lbp_features(image: np.ndarray) -> np.ndarray:
    face = cv2.resize(image, FACE_SIZE)

    gray = cv2.cvtColor(face, cv2.COLOR_BGR2GRAY)
    gray = cv2.equalizeHist(gray)

    lbp = _compute_lbp(gray)

    features = []
    h, w = lbp.shape
    cell_h, cell_w = h // 4, w // 4

    for i in range(4):
        for j in range(4):
            cell = lbp[i*cell_h:(i+1)*cell_h, j*cell_w:(j+1)*cell_w]
            hist, _ = np.histogram(cell.ravel(), bins=256, range=(0, 256))
            hist    = hist.astype(float)
            if hist.sum() > 0:
                hist /= hist.sum()
            features.extend(hist)

    sobelx = cv2.Sobel(gray, cv2.CV_64F, 1, 0, ksize=3)
    sobely = cv2.Sobel(gray, cv2.CV_64F, 0, 1, ksize=3)
    grad   = np.sqrt(sobelx**2 + sobely**2)
    grad_hist, _ = np.histogram(grad.ravel(), bins=64, range=(0, 300))
    grad_hist = grad_hist.astype(float)
    if grad_hist.sum() > 0:
        grad_hist /= grad_hist.sum()
    features.extend(grad_hist)

    return np.array(features, dtype=np.float32)


def _compute_lbp(gray: np.ndarray) -> np.ndarray:
    h, w   = gray.shape
    lbp    = np.zeros((h-2, w-2), dtype=np.uint8)
    gray_f = gray.astype(np.int32)

    offsets = [(-1,-1),(-1,0),(-1,1),(0,1),(1,1),(1,0),(1,-1),(0,-1)]

    for bit, (dy, dx) in enumerate(offsets):
        neighbor = gray_f[1+dy:h-1+dy, 1+dx:w-1+dx] if (dy != 0 or dx != 0) else gray_f[1:h-1, 1:w-1]
        center   = gray_f[1:h-1, 1:w-1]
        lbp     += ((neighbor >= center).astype(np.uint8) << bit)

    return lbp

class AntiSpoofingTrainer:
    def train(self):
        from sklearn.svm import SVC
        from sklearn.preprocessing import StandardScaler
        from sklearn.model_selection import train_test_split
        from sklearn.metrics import accuracy_score, classification_report

        print("\n[AntiSpoof Train] Đọc dữ liệu...")

        if not os.path.exists(REAL_DIR) or not os.path.exists(FAKE_DIR):
            raise FileNotFoundError(
                "Chưa có dữ liệu! Chạy thu thập trước:\n"
                "  python modules/04a_collect_spoof_data.py --type real\n"
                "  python modules/04a_collect_spoof_data.py --type fake"
            )

        def load_images(folder, label):
            X, y = [], []
            files = [f for f in os.listdir(folder)
                     if f.lower().endswith((".jpg",".jpeg",".png"))]
            print(f"  {'REAL' if label==1 else 'FAKE'}: {len(files)} ảnh")
            for fn in files:
                path = os.path.join(folder, fn)
                try:
                    buf = np.fromfile(path, dtype=np.uint8)
                    img = cv2.imdecode(buf, cv2.IMREAD_COLOR)
                    if img is None: continue
                    feat = extract_lbp_features(img)
                    X.append(feat); y.append(label)
                except Exception as e:
                    print(f"  ⚠ Lỗi {fn}: {e}")
            return X, y

        X_real, y_real = load_images(REAL_DIR, 1)
        X_fake, y_fake = load_images(FAKE_DIR, 0)

        if len(X_real) < 10 or len(X_fake) < 10:
            raise ValueError(
                f"Dữ liệu quá ít!\n"
                f"  REAL: {len(X_real)} ảnh (cần tối thiểu 50)\n"
                f"  FAKE: {len(X_fake)} ảnh (cần tối thiểu 50)"
            )

        X = np.array(X_real + X_fake)
        y = np.array(y_real + y_fake)

        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42, stratify=y
        )

        print(f"\n[AntiSpoof Train] {len(X_train)} ảnh train, {len(X_test)} ảnh test")
        print("  Đang chuẩn hóa và train SVM...")

        t0 = time.time()

        scaler  = StandardScaler()
        X_train = scaler.fit_transform(X_train)
        X_test  = scaler.transform(X_test)

        svm = SVC(
            kernel      = 'rbf',
            C           = 10,
            gamma       = 'scale',
            probability = True,
            random_state= 42
        )
        svm.fit(X_train, y_train)

        y_pred   = svm.predict(X_test)
        accuracy = accuracy_score(y_test, y_pred)

        print(f"\n[AntiSpoof Train] Kết quả:")
        print(f"  Độ chính xác: {accuracy*100:.1f}%")
        print(classification_report(y_test, y_pred,
                                    target_names=["FAKE","REAL"]))

        os.makedirs(MODEL_DIR, exist_ok=True)
        with open(MODEL_PATH, "wb") as f:
            pickle.dump({"svm": svm, "scaler": scaler}, f)

        print(f"[AntiSpoof Train] Xong trong {time.time()-t0:.1f}s!")
        print(f"  Model: {MODEL_PATH}")
        print(f"  Độ chính xác test: {accuracy*100:.1f}%")

        return accuracy

class AntiSpoofingDetector:
    def __init__(self):
        if not os.path.exists(MODEL_PATH):
            raise FileNotFoundError(
                f"Chưa có model anti-spoofing!\n"
                f"Chạy: python modules/04b_anti_spoofing.py --train"
            )

        with open(MODEL_PATH, "rb") as f:
            data = pickle.load(f)

        self._svm     = data["svm"]
        self._scaler  = data["scaler"]
        self._thresh  = THRESHOLD
        print(f"[AntiSpoofing] Model loaded OK (threshold={self._thresh})")

    def predict(self, face_bgr: np.ndarray) -> Tuple[str, float]:
        if face_bgr is None or face_bgr.size == 0:
            return "FAKE", 0.0

        try:
            feat   = extract_lbp_features(face_bgr).reshape(1, -1)
            feat_s = self._scaler.transform(feat)
            proba  = self._svm.predict_proba(feat_s)[0]
            real_prob = float(proba[1])
            label     = "REAL" if real_prob >= self._thresh else "FAKE"
            return label, real_prob
        except Exception as e:
            print(f"[AntiSpoofing] Lỗi predict: {e}")
            return "FAKE", 0.0

    def is_real(self, face_bgr: np.ndarray) -> Tuple[bool, float]:
        label, prob = self.predict(face_bgr)
        return label == "REAL", prob

def test_webcam():
    detector  = FaceDetector()
    enhancer  = ImageEnhancer()
    spoof_det = AntiSpoofingDetector()
    cap       = cv2.VideoCapture(CAMERA["source"])
    cap.set(cv2.CAP_PROP_FRAME_WIDTH,  CAMERA["width"])
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, CAMERA["height"])

    print("\n[Test] Anti-Spoofing realtime")
    print("Giơ ảnh in/điện thoại lên để test | Q = thoát")
    print("─" * 45)

    fc, t0 = 0, time.time()

    while True:
        ret, frame = cap.read()
        if not ret: break
        if CAMERA.get("flip", True):
            frame = cv2.flip(frame, 1)

        fc += 1
        display = frame.copy()
        boxes   = detector.detect(frame)

        for box in boxes:
            x, y, w, h = box
            Hi, Wi = frame.shape[:2]
            face = frame[max(0,y):min(Hi,y+h), max(0,x):min(Wi,x+w)]
            if face.size == 0: continue

            is_real, prob = spoof_det.is_real(face)

            color    = (0, 220, 80) if is_real else (0, 50, 220)
            label    = f"REAL {prob*100:.0f}%" if is_real else f"FAKE {(1-prob)*100:.0f}%"

            cv2.rectangle(display, (x,y), (x+w,y+h), color, 3)

            bar_w = int(w * prob)
            cv2.rectangle(display, (x, y+h+4), (x+w, y+h+16), (50,50,50), -1)
            cv2.rectangle(display, (x, y+h+4), (x+bar_w, y+h+16), color, -1)

            (tw,th),_ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.65, 2)
            cv2.rectangle(display, (x, y-th-14), (x+tw+10, y), color, -1)
            cv2.putText(display, label, (x+5, y-4),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.65, (0,0,0), 2, cv2.LINE_AA)

        fps = fc / (time.time()-t0)
        cv2.putText(display, f"FPS: {fps:.1f}",
                    (10, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (180,180,180), 1)

        cv2.imshow("Anti-Spoofing Test", display)
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Anti-Spoofing")
    parser.add_argument("--train", action="store_true", help="Train model")
    parser.add_argument("--test",  action="store_true", help="Test realtime")
    args = parser.parse_args()

    if args.train:
        AntiSpoofingTrainer().train()
    elif args.test:
        test_webcam()
    else:
        parser.print_help()