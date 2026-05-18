import cv2
import numpy as np
import sys, os
from datetime import datetime

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from utils.Database import AttendanceDB

W, H = 720, 500 


def draw_report_window():
    db   = AttendanceDB()
    mode = "today"

    def render(rows, title, mode):
        canvas = np.zeros((H, W, 3), dtype=np.uint8)
        canvas[:] = (30, 30, 30)

        cv2.rectangle(canvas, (0, 0), (W, 55), (20, 120, 60), -1)
        cv2.putText(canvas, "HE THONG CHAM CONG",
                    (20, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255,255,255), 2)
        cv2.putText(canvas, title,
                    (20, 46), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200,240,200), 1)

        for i, (lbl, m) in enumerate([("Hom nay [1]", "today"),
                                       ("Thang nay [2]", "month"),
                                       ("Xuat CSV  [E]", "export")]):
            bx = 480 + i*0 
            pass

        btn_y = 62
        btns  = [("Hom nay  [1]", "today"),
                 ("Thang nay [2]", "month")]
        for i, (lbl, m) in enumerate(btns):
            bx = 10 + i * 160
            col = (20, 160, 80) if mode == m else (60, 60, 60)
            cv2.rectangle(canvas, (bx, btn_y), (bx+148, btn_y+28), col, -1)
            cv2.putText(canvas, lbl, (bx+8, btn_y+19),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.48, (255,255,255), 1)

        cv2.putText(canvas, "[E] Xuat CSV   [Q] Thoat",
                    (360, btn_y+19), cv2.FONT_HERSHEY_SIMPLEX,
                    0.45, (150,150,150), 1)

        row_y = 108
        cv2.rectangle(canvas, (10, row_y-2), (W-10, row_y+24),
                      (50, 50, 50), -1)
        for txt, x in [("HO TEN", 20), ("NGAY", 250),
                        ("GIO VAO", 360), ("CONF", 480)]:
            cv2.putText(canvas, txt, (x, row_y+16),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.48,
                        (180, 220, 180), 1)

        if not rows:
            cv2.putText(canvas, "Chua co du lieu.",
                        (20, row_y+60),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (120,120,120), 1)
        else:
            for i, r in enumerate(rows[:14]):   # Tối đa 14 dòng
                ry  = row_y + 34 + i * 26
                col = (40, 40, 40) if i % 2 == 0 else (35, 45, 35)
                cv2.rectangle(canvas, (10, ry-2), (W-10, ry+20), col, -1)

                conf_val = float(r.get("confidence", 0))
                conf_col = (80, 220, 80) if conf_val < 60 else (200,200,80)

                cv2.putText(canvas, str(r["name"])[:22],
                            (20, ry+14),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.48, (220,220,220), 1)
                cv2.putText(canvas, str(r["date"]),
                            (250, ry+14),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.48, (180,180,180), 1)
                cv2.putText(canvas, str(r["time_in"]),
                            (360, ry+14),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.48, (180,200,255), 1)
                cv2.putText(canvas, f"{conf_val:.1f}",
                            (480, ry+14),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.48, conf_col, 1)

        cv2.rectangle(canvas, (0, H-36), (W, H), (20,20,20), -1)
        cv2.putText(canvas,
                    f"Tong: {len(rows)} luot  |  "
                    f"{datetime.now().strftime('%H:%M:%S  %d/%m/%Y')}",
                    (12, H-12),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.48, (130,130,130), 1)

        return canvas

    print("[Viewer] Mo cua so bao cao cham cong...")
    print("Phim: 1=Hom nay | 2=Thang nay | E=Xuat CSV | Q=Thoat")

    while True:
        now   = datetime.now()
        if mode == "today":
            rows  = db.get_today()
            title = f"Hom nay: {now.strftime('%d/%m/%Y')}"
        else:
            rows  = db.get_month()
            title = f"Thang {now.month:02d}/{now.year}"

        canvas = render(rows, title, mode)
        cv2.imshow("Bao Cao Cham Cong", canvas)

        key = cv2.waitKey(1000) & 0xFF   # Refresh mỗi 1 giây
        if   key == ord('q'):                break
        elif key == ord('1'):               mode = "today"
        elif key == ord('2'):               mode = "month"
        elif key == ord('e') or key == ord('E'):
            path = db.export_csv()
            print(f"[Xuat] {path}")

    cv2.destroyAllWindows()


if __name__ == "__main__":
    draw_report_window()