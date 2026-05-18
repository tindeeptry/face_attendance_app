import os, sys, time, base64, importlib
import numpy as np
import cv2
from flask import Flask, request, jsonify, render_template, send_file
from datetime import datetime
from dataclasses import dataclass
from typing import Optional
 
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from utils.config import (
    CAMERA, FACE_DIR, EMBED_DIR,
    RECOGNITION, FACE_ALIGNMENT, ATTENDANCE
)
from utils.Database import AttendanceDB
 
_spoof_detector = None
try:
    import importlib as _il
    _sm = _il.import_module("modules.04b_anti_spoofing")
    _spoof_detector = _sm.AntiSpoofingDetector()
    print("[Server] Anti-Spoofing: BAT")
except Exception as _e:
    print(f"[Server] Anti-Spoofing: TAT ({_e})")
 
def imread_unicode(path):
    try:
        buf = np.fromfile(path, dtype=np.uint8)
        return cv2.imdecode(buf, cv2.IMREAD_COLOR)
    except Exception:
        return None
 
def imwrite_unicode(path, img):
    try:
        ext = os.path.splitext(path)[1].lower() or '.jpg'
        ret, buf = cv2.imencode(ext, img)
        if ret: buf.tofile(path)
        return ret
    except Exception:
        return False
 
_det = importlib.import_module("modules.01_face_detection")
FaceDetector = _det.FaceDetector
 
_enh = importlib.import_module("modules.03_enhancement")
ImageEnhancer = _enh.ImageEnhancer
 
app = Flask(__name__)
app.config["JSON_AS_ASCII"] = False   # Hiển thị tiếng Việt đúng
 
@app.route("/")
def index():
    return render_template("index.html")
 
@app.route("/checkin")
def checkin_page():
    return render_template("checkin.html")
 
@app.route("/report")
def report_page():
    return render_template("report.html")
 
@app.route("/register")
def register_page():
    return render_template("register.html")
 
@app.route("/employees")
def employees_page():
    emps = db.get_employees()
    return jsonify({"employees": emps})
 
@app.route("/api/export")
def export_csv():
    import tempfile, os as _os
    path = db.export_csv()
    return send_file(path, as_attachment=True,
                     download_name="chamcong.csv", mimetype="text/csv")
 
 
OUTPUT_SIZE = FACE_ALIGNMENT["output_size"]
MODEL_PATH  = os.path.join(EMBED_DIR, "lbph_model.xml")
LABEL_PATH  = os.path.join(EMBED_DIR, "labels.txt")
THRESHOLD   = RECOGNITION.get("threshold_lbph", 130)
 
print("[Server] Đang khởi động các module...")
detector  = FaceDetector()
enhancer  = ImageEnhancer()
db        = AttendanceDB()
 
recognizer_model = None
labels           = []
 
def load_model():
    global recognizer_model, labels
    if not os.path.exists(MODEL_PATH):
        print("[Server] CẢNH BÁO: Chưa có model! Chạy --train trước.")
        return False
    recognizer_model = cv2.face.LBPHFaceRecognizer_create()
    recognizer_model.read(MODEL_PATH)
    with open(LABEL_PATH, "r", encoding="utf-8") as f:
        labels = [l.strip() for l in f if l.strip()]
    print(f"[Server] Model OK — {len(labels)} người: {labels}")
    return True
 
load_model()
 
try:
    _rec_mod = importlib.import_module("modules.03b_face_recognition")
    FaceTrainer = _rec_mod.FaceTrainer
except Exception as _e:
    print(f"[Server] Không load được FaceTrainer: {_e}")
    class FaceTrainer:
        def train(self): raise Exception("Module nhận diện chưa sẵn sàng")
 
def decode_image(b64_string: str) -> Optional[np.ndarray]:
    try:
        if "," in b64_string:
            b64_string = b64_string.split(",")[1]
        img_bytes = base64.b64decode(b64_string)
        img_array = np.frombuffer(img_bytes, dtype=np.uint8)
        img       = cv2.imdecode(img_array, cv2.IMREAD_COLOR)
        return img
    except Exception as e:
        print(f"[decode_image] Lỗi: {e}")
        return None
 
 
def predict_face(frame: np.ndarray):
    if recognizer_model is None:
        return None, None, None
 
    boxes = detector.detect(frame)
    if not boxes:
        return None, None, None
 
    box       = max(boxes, key=lambda b: b[2] * b[3])
    x, y, w, h = box
    Hi, Wi    = frame.shape[:2]
    face      = frame[max(0,y):min(Hi,y+h), max(0,x):min(Wi,x+w)]
 
    if face.size == 0:
        return None, None, None
 
    enhanced = enhancer.enhance(face, "auto")
    gray     = cv2.cvtColor(enhanced, cv2.COLOR_BGR2GRAY)
    gray     = cv2.resize(gray, OUTPUT_SIZE)
 
    lid, conf = recognizer_model.predict(gray)
 
    if conf > THRESHOLD:
        return "Unknown", conf, box
    if 0 <= lid < len(labels):
        return labels[lid], conf, box
 
    return "Unknown", conf, box
 
 
@dataclass
class LocationInfo:
    latitude  : float
    longitude : float
    address   : str
    city      : str
    accuracy  : str = "gps"
    timestamp : str = ""
 
@app.route("/api/status", methods=["GET"])
def status():
    return jsonify({
        "status"      : "running",
        "model_loaded": recognizer_model is not None,
        "employees"   : labels,
        "server_time" : datetime.now().strftime("%H:%M:%S %d/%m/%Y"),
        "version"     : "1.0.0"
    })
 
@app.route("/api/checkin", methods=["POST"])
def checkin():
    if recognizer_model is None:
        return jsonify({
            "success": False,
            "error"  : "model_not_loaded",
            "message": "Model chưa được train. Liên hệ admin."
        }), 503
 
    data = request.get_json(silent=True)
    if not data or "image" not in data:
        return jsonify({
            "success": False,
            "error"  : "missing_image",
            "message": "Thiếu trường 'image' (base64)."
        }), 400
 
    frame = decode_image(data["image"])
    if frame is None:
        return jsonify({
            "success": False,
            "error"  : "invalid_image",
            "message": "Không đọc được ảnh. Kiểm tra định dạng base64."
        }), 400
 
    name, conf, box = predict_face(frame)
 
    if name is None:
        return jsonify({
            "success": False,
            "error"  : "no_face",
            "message": "Không phát hiện khuôn mặt trong ảnh."
        }), 404
 
    if name == "Unknown":
        return jsonify({
            "success"   : False,
            "error"     : "unknown_face",
            "confidence": round(float(conf), 2),
            "message"   : "Khuôn mặt không có trong hệ thống."
        }), 401
 
    from utils.Location import get_location
    location = None
    lat = data.get("latitude")
    lng = data.get("longitude")
    if lat is not None and lng is not None:
        location = get_location(
            mode="gps",
            gps_data={
                "latitude" : float(lat),
                "longitude": float(lng),
                "address"  : data.get("address", ""),
                "city"     : data.get("city", ""),
            }
        )
    else:
        location = get_location(mode="ip")
 
    if _spoof_detector is not None:
        is_real, spoof_prob = _spoof_detector.is_real(frame)
        if not is_real:
            return jsonify({
                "success"   : False,
                "error"     : "spoof_detected",
                "confidence": round(spoof_prob * 100, 1),
                "message"   : f"Phát hiện ảnh giả mạo! Xác suất người thật: {spoof_prob*100:.0f}%"
            }), 403
 
    result = db.log(
        name       = name,
        confidence = float(conf),
        method     = "face_mobile",
        location   = location
    )
 
    if not result["success"]:
        return jsonify({
            "success"      : False,
            "error"        : "cooldown",
            "name"         : name,
            "cooldown_left": result.get("cooldown_left", 0),
            "message"      : result["message"]
        }), 429
 
    return jsonify({
        "success"   : True,
        "name"      : name,
        "date"      : result["date"],
        "time_in"   : result["time_in"],
        "confidence": round(float(conf), 2),
        "address"   : result.get("address", ""),
        "latitude"  : float(lat) if lat else None,
        "longitude" : float(lng) if lng else None,
        "message"   : f"Chấm công thành công lúc {result['time_in']}"
    })
 
@app.route("/api/attendance/today", methods=["GET"])
def attendance_today():
    rows  = db.get_today()
    today = datetime.now().strftime("%d/%m/%Y")
 
    records = []
    for r in rows:
        records.append({
            "id"           : r["id"],
            "name"         : r["name"],
            "time_in"      : r["time_in"],
            "confidence"   : round(float(r.get("confidence") or 0), 2),
            "address"      : r.get("address") or "",
            "city"         : r.get("city") or "",
            "latitude"     : r.get("latitude"),
            "longitude"    : r.get("longitude"),
            "location_type": r.get("location_type") or "",
        })
 
    return jsonify({
        "date"   : today,
        "total"  : len(records),
        "records": records
    })
 
@app.route("/api/attendance/month", methods=["GET"])
def attendance_month():
    now   = datetime.now()
    month = int(request.args.get("month", now.month))
    year  = int(request.args.get("year",  now.year))
 
    rows    = db.get_month(month, year)
    summary = {}
 
    for r in rows:
        n = r["name"]
        if n not in summary:
            summary[n] = {"name": n, "days": set(), "records": []}
        summary[n]["days"].add(r["date"])
        summary[n]["records"].append({
            "date"   : r["date"],
            "time_in": r["time_in"],
            "address": r.get("address") or "",
            "city"   : r.get("city") or "",
        })
 
    result = []
    for name, val in sorted(summary.items()):
        result.append({
            "name"        : name,
            "total_days"  : len(val["days"]),
            "total_checkin": len(val["records"]),
            "records"     : val["records"]
        })
 
    return jsonify({
        "month"        : month,
        "year"         : year,
        "total_records": len(rows),
        "summary"      : result
    })
 
@app.route("/api/employees")
def employees():
    return jsonify({
        "total"    : len(labels),
        "employees": labels
    })
 
@app.route("/api/attendance/<name>", methods=["GET"])
def attendance_by_name(name: str):
    limit = int(request.args.get("limit", 30))
    rows  = db.get_by_name(name, limit)
 
    records = [{
        "date"     : r["date"],
        "time_in"  : r["time_in"],
        "address"  : r.get("address") or "",
        "city"     : r.get("city") or "",
        "latitude" : r.get("latitude"),
        "longitude": r.get("longitude"),
        "confidence": round(float(r.get("confidence") or 0), 2),
    } for r in rows]
 
    return jsonify({
        "name"   : name,
        "total"  : len(records),
        "records": records
    })

@app.route("/api/attendance/<int:record_id>", methods=["DELETE"])
def delete_attendance(record_id):
    ok = db.delete_attendance(record_id)

    if ok:
        return jsonify({
            "success": True,
            "message": "Đã xóa bản ghi chấm công"
        })

    return jsonify({
        "success": False,
        "message": "Không tìm thấy bản ghi"
    }), 404

@app.route("/api/register", methods=["POST"])
def register_face():
    data = request.get_json(silent=True)
    if not data or "name" not in data or "images" not in data:
        return jsonify({"success":False, "message":"Thiếu name hoặc images"}), 400
 
    name   = data["name"].strip()
    images = data["images"]
 
    if not name:
        return jsonify({"success":False, "message":"Tên không được để trống"}), 400
    if not images:
        return jsonify({"success":False, "message":"Không có ảnh nào"}), 400
 
    save_dir = os.path.join(FACE_DIR, name)
    os.makedirs(save_dir, exist_ok=True)
 
    existing = len([f for f in os.listdir(save_dir)
                    if f.lower().endswith(('.jpg','.jpeg','.png'))])
 
    saved = 0
    for i, img_b64 in enumerate(images):
        try:
            frame = decode_image(img_b64)
            if frame is None:
                continue
 
            enhanced = enhancer.enhance(frame, "auto")
            resized  = cv2.resize(enhanced, (112, 112))
 
            fname = os.path.join(save_dir, f"{name}_{existing+i:04d}.jpg")
            imwrite_unicode(fname, resized)
            saved += 1
        except Exception as e:
            print(f"[Register] Lỗi ảnh {i}: {e}")
 
    if saved == 0:
        return jsonify({"success":False, "message":"Không lưu được ảnh nào"}), 500
 
    print(f"[Register] {name}: đã lưu {saved} ảnh → bắt đầu train...")
 
    try:
        ok, persons = FaceTrainer().train()
        load_model() 
        return jsonify({
            "success" : True,
            "saved"   : saved,
            "persons" : persons,
            "message" : f"Đã lưu {saved} ảnh và train lại với {len(persons)} người"
        })
    except Exception as e:
        return jsonify({
            "success" : True,
            "saved"   : saved,
            "message" : f"Đã lưu {saved} ảnh nhưng train thất bại: {str(e)}"
        })
 
@app.route("/api/reload", methods=["POST"])
def reload_model():
    ok = load_model()
    if ok:
        return jsonify({
            "success"  : True,
            "employees": labels,
            "message"  : f"Đã reload model — {len(labels)} người"
        })
    return jsonify({
        "success": False,
        "message": "Không tìm thấy model. Hãy train trước."
    }), 404
 
if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Face Attendance API Server")
    parser.add_argument("--host", default="0.0.0.0",
                        help="Host (0.0.0.0 = cho phép mọi thiết bị kết nối)")
    parser.add_argument("--port", type=int, default=5000)
    parser.add_argument("--debug", action="store_true")
    args = parser.parse_args()
 
    print(f"""
FACE ATTENDANCE API SERVER
URL Local  : http://localhost:{args.port}
URL Mạng   : http://<IP_máy_bạn>:{args.port}

Endpoints:
GET  /api/status
POST /api/checkin
GET  /api/attendance/today
GET  /api/attendance/month
GET  /api/employees
GET  /api/attendance/<name>
POST /api/reload
    """)
 
    app.run(host=args.host, port=args.port, debug=args.debug)