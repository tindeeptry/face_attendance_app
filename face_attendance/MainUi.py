import cv2
import numpy as np
import os, sys, time, importlib
from datetime import datetime
from dataclasses import dataclass

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from utils.config import CAMERA, EMBED_DIR, RECOGNITION, FACE_ALIGNMENT, ATTENDANCE
from utils.Database import AttendanceDB
from utils.Location import get_location_async, LocationInfo
try:
    _spoof_mod = importlib.import_module("modules.04b_anti_spoofing")
    AntiSpoofingDetector = _spoof_mod.AntiSpoofingDetector
    SPOOF_AVAILABLE = True
except Exception:
    SPOOF_AVAILABLE = False
from utils.ui_text import put_text_vn, put_text_vn_center

_det = importlib.import_module("modules.01_face_detection")
FaceDetector = _det.FaceDetector
_enh = importlib.import_module("modules.03_enhancement")
ImageEnhancer = _enh.ImageEnhancer

# ── Cấu hình ──────────────────────────────────────────────────────────────────
W, H          = 1060, 500
CAM_SHOW_W    = 620
CAM_SHOW_H    = 430

C_BG          = (22,  24,  28)
C_HEADER      = (12,  80,  45)
C_GREEN       = (0,   210, 110)
C_RED         = (30,  30,  210)
C_YELLOW      = (0,   200, 230)
C_WHITE       = (230, 230, 230)
C_GRAY        = (110, 110, 110)
C_DARK        = (35,  38,  42)
C_PANEL       = (28,  30,  35)
C_DIVIDER     = (50,  55,  60)
C_BTN_GREEN   = (15,  130, 65)
C_BTN_BLUE    = (140, 70,  15)
C_BTN_RED     = (30,  30,  150)

OUTPUT_SIZE   = FACE_ALIGNMENT["output_size"]
MODEL_PATH    = os.path.join(EMBED_DIR, "lbph_model.xml")
LABEL_PATH    = os.path.join(EMBED_DIR, "labels.txt")
THRESHOLD     = RECOGNITION.get("threshold_lbph", 130)

SCREEN_HOME   = "home"
SCREEN_SCAN   = "scan"
SCREEN_REPORT = "report"


# ── Load model ────────────────────────────────────────────────────────────────
def load_recognizer():
    if not os.path.exists(MODEL_PATH) or not os.path.exists(LABEL_PATH):
        return None, []
    rec = cv2.face.LBPHFaceRecognizer_create()
    rec.read(MODEL_PATH)
    with open(LABEL_PATH, "r", encoding="utf-8") as f:
        lbls = [l.strip() for l in f if l.strip()]
    return rec, lbls


def predict_face(rec, lbls, enhancer, face_bgr):
    if rec is None or face_bgr.size == 0:
        return "Unknown", 999
    enhanced = enhancer.enhance(face_bgr, "auto")
    gray     = cv2.cvtColor(enhanced, cv2.COLOR_BGR2GRAY)
    gray     = cv2.resize(gray, OUTPUT_SIZE)
    lid, conf = rec.predict(gray)
    if conf > THRESHOLD:
        return "Unknown", conf
    if 0 <= lid < len(lbls):
        return lbls[lid], conf
    return "Unknown", conf


def draw_btn(c, x, y, w, h, text, col, r=8):
    cv2.rectangle(c, (x+r,y),   (x+w-r,y+h), col, -1)
    cv2.rectangle(c, (x,y+r),   (x+w,y+h-r), col, -1)
    for cx,cy in [(x+r,y+r),(x+w-r,y+r),(x+r,y+h-r),(x+w-r,y+h-r)]:
        cv2.circle(c, (cx,cy), r, col, -1)
    (tw,th),_ = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, 0.58, 2)
    cv2.putText(c, text, (x+(w-tw)//2, y+(h+th)//2),
                cv2.FONT_HERSHEY_SIMPLEX, 0.58, (255,255,255), 2, cv2.LINE_AA)


def draw_header(c, subtitle):
    cv2.rectangle(c, (0,0), (W,52), C_HEADER, -1)
    now = datetime.now().strftime("%H:%M:%S   %d/%m/%Y")
    c = put_text_vn(c, "HỆ THỐNG CHẤM CÔNG NHẬN DIỆN KHUÔN MẶT",
                    (14, 8), 18, (255,255,255), bold=True)
    cv2.putText(c, now, (W-230,20),
                cv2.FONT_HERSHEY_SIMPLEX, 0.48, (180,230,180), 1)
    cv2.putText(c, subtitle, (14,44),
                cv2.FONT_HERSHEY_SIMPLEX, 0.4, (160,220,160), 1)
    return c


# ══════════════════════════════════════════════════════════════════════════════
# TRANG CHỦ
# ══════════════════════════════════════════════════════════════════════════════
def draw_home(c, db, lbls):
    c[:] = C_BG
    c = draw_header(c, "[S] Cham cong    [R] Bao cao    [Q] Thoat")

    c = put_text_vn_center(c, "CHẤM CÔNG NHẬN DIỆN KHUÔN MẶT",
                           72, 28, C_GREEN, bold=True)
    c = put_text_vn_center(c, "Hệ thống chấm công thông minh",
                           106, 16, C_GRAY)

    cv2.line(c, (W//2-220, 128), (W//2+220, 128), C_DIVIDER, 1)

    draw_btn(c, 100,  148, 250, 68, "[S]  CHAM CONG", C_BTN_GREEN)
    draw_btn(c, 405,  148, 250, 68, "[R]  BAO CAO",   C_BTN_BLUE)
    draw_btn(c, 710,  148, 250, 68, "[Q]  THOAT",     C_BTN_RED)

    # Thống kê
    rows_today = db.get_today()
    emps       = db.get_employees()
    sy         = 252

    cv2.line(c, (60, sy-8), (W-60, sy-8), C_DIVIDER, 1)

    stats = [
        ("Nhân viên đăng ký", str(len(emps)),       C_WHITE),
        ("Chấm công hôm nay",  str(len(rows_today)), C_GREEN),
        ("Giờ hiện tại",       datetime.now().strftime("%H:%M"), C_YELLOW),
    ]
    for i, (label, value, color) in enumerate(stats):
        bx = 110 + i * 290
        cv2.putText(c, value, (bx, sy+55),
                    cv2.FONT_HERSHEY_SIMPLEX, 2.0, color, 3, cv2.LINE_AA)
        c = put_text_vn(c, label, (bx, sy+75), 14, C_GRAY)

    # Trạng thái model
    if lbls:
        model_txt = f"Model: {len(lbls)} người đã đăng ký — {', '.join(lbls)}"
        model_col = C_GREEN
    else:
        model_txt = "⚠ Chưa có model — chạy: python 03b_face_recognition.py --train"
        model_col = C_YELLOW
    c = put_text_vn_center(c, model_txt, H-22, 13, model_col)
    return c


# ══════════════════════════════════════════════════════════════════════════════
# MÀN HÌNH QUÉT
# ══════════════════════════════════════════════════════════════════════════════
def draw_scan(c, frame, boxes, cached, fps, toast_name, toast_count, location):
    c[:] = C_BG
    c = draw_header(c, "[H] Ve trang chu    [Q] Thoat")

    # Camera
    cam_x, cam_y = 18, 58
    fshow = cv2.resize(frame, (CAM_SHOW_W, CAM_SHOW_H))
    sx = CAM_SHOW_W / frame.shape[1]
    sy_ = CAM_SHOW_H / frame.shape[0]

    for (name, conf, box) in cached:
        x,y,w,h   = box
        x2,y2     = int(x*sx), int(y*sy_)
        w2,h2     = int(w*sx), int(h*sy_)
        is_known  = name != "Unknown"
        color     = C_GREEN if is_known else C_RED
        cv2.rectangle(fshow,(x2,y2),(x2+w2,y2+h2),color,2)
        L,T=18,3
        for px,py,dx,dy in [(x2,y2,1,1),(x2+w2,y2,-1,1),
                             (x2,y2+h2,1,-1),(x2+w2,y2+h2,-1,-1)]:
            cv2.line(fshow,(px,py),(px+dx*L,py),color,T)
            cv2.line(fshow,(px,py),(px,py+dy*L),color,T)
        lbl = f"{name}  ({conf:.0f})" if is_known else "UNKNOWN"
        (tw,th),_=cv2.getTextSize(lbl,cv2.FONT_HERSHEY_SIMPLEX,0.55,1)
        cv2.rectangle(fshow,(x2,y2-th-12),(x2+tw+10,y2),color,-1)
        cv2.putText(fshow,lbl,(x2+5,y2-4),
                    cv2.FONT_HERSHEY_SIMPLEX,0.55,
                    (0,0,0) if is_known else (255,255,255),1,cv2.LINE_AA)

    # Toast chấm công
    if toast_count > 0 and toast_name:
        alpha = min(1.0, toast_count/80)
        ov    = fshow.copy()
        tw2,th2 = 460,62
        tx2 = (CAM_SHOW_W-tw2)//2
        ty2 = CAM_SHOW_H//2 - 50
        cv2.rectangle(ov,(tx2,ty2),(tx2+tw2,ty2+th2),(10,60,30),-1)
        cv2.rectangle(ov,(tx2,ty2),(tx2+tw2,ty2+th2),C_GREEN,2)
        ov = put_text_vn(ov, "CHẤM CÔNG THÀNH CÔNG!", (tx2+18,ty2+6),
                         20, C_GREEN, bold=True)
        ov = put_text_vn(ov, f"{toast_name}   {datetime.now().strftime('%H:%M:%S')}",
                         (tx2+18, ty2+36), 15, (180,230,180))
        cv2.addWeighted(ov, alpha, fshow, 1-alpha*0.4, 0, fshow)

    c[cam_y:cam_y+CAM_SHOW_H, cam_x:cam_x+CAM_SHOW_W] = fshow
    cv2.rectangle(c,(cam_x-2,cam_y-2),(cam_x+CAM_SHOW_W+2,cam_y+CAM_SHOW_H+2),
                  C_DIVIDER,1)
    cv2.putText(c, f"FPS: {fps:.1f}", (cam_x+6, cam_y+22),
                cv2.FONT_HERSHEY_SIMPLEX, 0.55, C_GRAY, 1)

    # Panel bên phải
    px = cam_x + CAM_SHOW_W + 20
    pw = W - px - 10

    c = put_text_vn(c, "KẾT QUẢ NHẬN DIỆN", (px, 62), 16, C_WHITE, bold=True)
    cv2.line(c,(px,84),(px+pw,84),C_DIVIDER,1)

    if not cached:
        c = put_text_vn(c, "Đang tìm khuôn mặt...", (px, 110), 15, C_GRAY)
    else:
        for i,(name,conf,_) in enumerate(cached[:4]):
            ry       = 92 + i*88
            is_known = name not in ("Unknown", "FAKE")
            is_fake  = name == "FAKE"
            color    = C_GREEN if is_known else (C_YELLOW if is_fake else C_RED)
            cv2.rectangle(c,(px,ry),(px+pw,ry+74),C_DARK,-1)
            cv2.rectangle(c,(px,ry),(px+pw,ry+74),color,1)
            c = put_text_vn(c, name, (px+10, ry+8), 22, color, bold=True)
            status = f"Độ chính xác: {max(0,100-int(conf))}%" \
                     if is_known else "Không nhận ra"
            c = put_text_vn(c, status, (px+10, ry+44), 14, C_GRAY)

    # Vị trí GPS
    cv2.line(c,(px,H-90),(px+pw,H-90),C_DIVIDER,1)
    c = put_text_vn(c, "📍 Vị trí:", (px, H-82), 13, C_GRAY)
    if location:
        icon = "GPS" if location.accuracy == "gps" else "IP"
        addr = location.address or location.city or "Không xác định"
        c = put_text_vn(c, f"[{icon}] {addr[:38]}", (px, H-60), 14, C_GREEN)
        c = put_text_vn(c,
                        f"Lat: {location.latitude:.5f}  Lng: {location.longitude:.5f}",
                        (px, H-36), 13, C_GRAY)
    else:
        c = put_text_vn(c, "Đang lấy vị trí...", (px, H-60), 14, C_YELLOW)

    c = put_text_vn(c, "[H] Về trang chủ", (px, H-12), 13, C_GRAY)
    return c


# ══════════════════════════════════════════════════════════════════════════════
# BÁO CÁO
# ══════════════════════════════════════════════════════════════════════════════
def draw_report(c, db, report_mode):
    c[:] = C_BG
    c = draw_header(c,
        "[1] Hom nay   [2] Thang nay   [E] Xuat CSV   [H] Ve trang chu")

    rows = db.get_today() if report_mode == "today" else db.get_month()
    now  = datetime.now()
    title = f"Hôm nay: {now.strftime('%d/%m/%Y')}" if report_mode=="today" \
            else f"Tháng {now.month:02d}/{now.year}"

    c = put_text_vn(c, title, (20, 60), 17, C_WHITE, bold=True)

    # Header cột
    hy = 82
    cv2.rectangle(c,(10,hy),(W-10,hy+26),C_DARK,-1)
    for txt,x in [("STT",18),("HỌ TÊN",62),("NGÀY",280),
                  ("GIỜ VÀO",400),("VỊ TRÍ",510),("CONF",870)]:
        c = put_text_vn(c, txt, (x, hy+5), 14, (160,210,160), bold=True)

    if not rows:
        c = put_text_vn(c, "Chưa có dữ liệu chấm công.", (30, hy+55), 16, C_GRAY)
    else:
        for i, r in enumerate(list(reversed(rows))[:13]):
            ry  = hy+30 + i*26
            bg  = (40,43,47) if i%2==0 else (33,36,40)
            cv2.rectangle(c,(10,ry-2),(W-10,ry+20),bg,-1)

            conf_val = float(r.get("confidence",0))
            c_conf   = (80,220,100) if conf_val<80 else (200,200,80)
            addr     = (r.get("address") or r.get("city") or "Không có")[:40]

            cv2.putText(c, str(i+1), (18,ry+14),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.42, C_GRAY, 1)
            c = put_text_vn(c, str(r["name"])[:20], (62, ry+2),  14, C_WHITE)
            c = put_text_vn(c, str(r["date"]),       (280,ry+2),  14, C_GRAY)
            c = put_text_vn(c, str(r["time_in"]),    (400,ry+2),  14, (180,200,255))
            c = put_text_vn(c, addr,                 (510,ry+2),  13, C_GRAY)
            cv2.putText(c, f"{conf_val:.0f}", (870,ry+14),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.44, c_conf, 1)

    cv2.rectangle(c,(0,H-28),(W,H),(18,20,22),-1)
    c = put_text_vn(c, f"Tổng: {len(rows)} lượt chấm công", (20,H-10), 13, C_GRAY)
    return c


# ══════════════════════════════════════════════════════════════════════════════
# MAIN
# ══════════════════════════════════════════════════════════════════════════════
def main():
    print("\n[UI] Khởi động hệ thống...")
    detector  = FaceDetector()
    enhancer  = ImageEnhancer()

    spoof_detector = None
    if SPOOF_AVAILABLE:
        try:
            spoof_detector = AntiSpoofingDetector()
            print("[UI] Anti-Spoofing: BAT")
        except Exception:
            print("[UI] Anti-Spoofing: Chua co model — chay 04b --train de kich hoat")
    db        = AttendanceDB()
    rec, lbls = load_recognizer()

    if rec:
        print(f"[UI] Model OK — {len(lbls)} người: {lbls}")
    else:
        print("[UI] CẢNH BÁO: Chưa có model!")

    cap = cv2.VideoCapture(CAMERA["source"])
    cap.set(cv2.CAP_PROP_FRAME_WIDTH,  640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

    screen       = SCREEN_HOME
    report_mode  = "today"
    canvas       = np.zeros((H, W, 3), dtype=np.uint8)

    fc, t0        = 0, time.time()
    predict_every = 6
    cached        = []
    toast_name    = None
    toast_count   = 0

    # Lấy vị trí GPS ngay khi khởi động
    current_location = [None]
    def on_location(loc):
        current_location[0] = loc
        if loc:
            print(f"[Vị trí] {loc.address or loc.city} "
                  f"({loc.latitude:.5f}, {loc.longitude:.5f})")
        else:
            print("[Vị trí] Không lấy được vị trí.")
    get_location_async(on_location)

    print("[UI] Sẵn sàng! Nhấn Q để thoát.\n")

    while True:
        ret, frame = cap.read()
        if not ret:
            frame = np.zeros((480,640,3), dtype=np.uint8)
        elif CAMERA.get("flip", True):
            frame = cv2.flip(frame, 1)

        fc  += 1
        fps  = fc / (time.time() - t0)

        # Nhận diện (chỉ khi đang ở màn hình SCAN)
        if screen == SCREEN_SCAN:
            boxes = detector.detect(frame)
            if fc % predict_every == 0 and rec:
                cached = []
                for box in boxes:
                    x,y,w,h = box
                    Hi,Wi   = frame.shape[:2]
                    face = frame[max(0,y):min(Hi,y+h), max(0,x):min(Wi,x+w)]
                    if face.size == 0: continue
                    name, conf = predict_face(rec, lbls, enhancer, face)
                    cached.append((name, conf, box))
                    if name != "Unknown":
                        # Kiem tra Anti-Spoofing
                        if spoof_detector is not None:
                            is_real, spoof_prob = spoof_detector.is_real(face)
                            if not is_real:
                                print(f"[AntiSpoof] CHAN: {name} — anh gia (prob={spoof_prob:.2f})")
                                cached.append(("FAKE", conf, box))
                                continue

                        result = db.log(
                            name       = name,
                            confidence = float(conf),
                            location   = current_location[0]
                        )
                        if result.get("success"):
                            toast_name  = name
                            toast_count = 150
                            print(f"[OK] {name} — {result['time_in']}")
        else:
            boxes = []

        # Vẽ màn hình
        if screen == SCREEN_HOME:
            canvas = draw_home(canvas, db, lbls)
        elif screen == SCREEN_SCAN:
            canvas = draw_scan(canvas, frame, boxes, cached, fps,
                               toast_name, toast_count, current_location[0])
            if toast_count > 0:
                toast_count -= 1
        elif screen == SCREEN_REPORT:
            canvas = draw_report(canvas, db, report_mode)

        cv2.imshow("He Thong Cham Cong", canvas)
        key = cv2.waitKey(1) & 0xFF

        if   key == ord('q'): break
        elif key in (ord('s'), ord('S')):
            screen = SCREEN_SCAN; cached = []
        elif key in (ord('r'), ord('R')):
            if screen == SCREEN_HOME:
                screen = SCREEN_REPORT
            else:
                rec, lbls = load_recognizer()
                print(f"[Reload] {len(lbls)} người: {lbls}")
        elif key in (ord('h'), ord('H')):
            screen = SCREEN_HOME; cached = []
        elif key == ord('1'): report_mode = "today"
        elif key == ord('2'): report_mode = "month"
        elif key in (ord('e'), ord('E')):
            path = db.export_csv()
            print(f"[Xuất CSV] {path}")

    cap.release()
    cv2.destroyAllWindows()
    print("[UI] Đã thoát.")


if __name__ == "__main__":
    main()