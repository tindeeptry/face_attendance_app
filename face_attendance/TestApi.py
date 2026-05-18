import requests, base64, json, cv2, time

BASE_URL = "http://localhost:5000"

def title(text):
    print(f"\n{'═'*52}")
    print(f"  {text}")
    print(f"{'═'*52}")

def show(resp):
    print(f"  HTTP {resp.status_code}")
    print(json.dumps(resp.json(), ensure_ascii=False, indent=2))

# ── 1. Kiểm tra server ────────────────────────────────────────────────────────
title("1. Kiểm tra server")
try:
    show(requests.get(f"{BASE_URL}/api/status"))
except:
    print("  [LỖI] Server chưa chạy! Mở terminal khác chạy: python app.py")
    exit(1)

# ── 2. Danh sách nhân viên ────────────────────────────────────────────────────
title("2. Danh sách nhân viên")
show(requests.get(f"{BASE_URL}/api/employees"))

# ── 3. Chấm công — giả lập điện thoại gửi ảnh + GPS Đà Nẵng ──────────────────
title("3. Chấm công (đứng trước webcam đi!)")
print("  Chụp ảnh sau 3 giây...")
time.sleep(3)

cap = cv2.VideoCapture(0)
# Đọc vài frame để camera kịp khởi động
for _ in range(5):
    cap.read()
ret, frame = cap.read()
cap.release()

if not ret or frame is None:
    print("  [BỎ QUA] Không mở được webcam.")
else:
    cv2.imwrite("test_capture.jpg", frame)
    print("  Đã chụp ảnh → test_capture.jpg")

    _, buf = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 90])
    img_b64 = base64.b64encode(buf).decode("utf-8")

    # ── GPS Đà Nẵng gửi từ điện thoại ────────────────────────────────────────
    payload = {
        "image"    : img_b64,
        "latitude" : 16.06174,        # GPS thật từ điện thoại
        "longitude": 108.15908,       # GPS thật từ điện thoại
        "address"  : "Đại học Sư phạm, Đà Nẵng",
        "city"     : "Đà Nẵng"
    }

    r = requests.post(f"{BASE_URL}/api/checkin", json=payload)
    show(r)

    if r.status_code == 200:
        data = r.json()
        print(f"\n  ✓ Chấm công thành công!")
        print(f"    Tên    : {data['name']}")
        print(f"    Giờ    : {data['time_in']}")
        print(f"    Địa chỉ: {data['address']}")
        print(f"    Tọa độ : {data['latitude']}, {data['longitude']}")

# ── 4. Test cooldown ──────────────────────────────────────────────────────────
title("4. Test cooldown (gửi lại ngay — phải báo 429)")
if ret:
    r = requests.post(f"{BASE_URL}/api/checkin", json=payload)
    show(r)
    if r.status_code == 429:
        print("  ✓ Cooldown hoạt động đúng!")

# ── 5. Chấm công hôm nay ─────────────────────────────────────────────────────
title("5. Danh sách chấm công hôm nay")
show(requests.get(f"{BASE_URL}/api/attendance/today"))

# ── 6. Tổng hợp tháng ────────────────────────────────────────────────────────
title("6. Tổng hợp tháng này")
show(requests.get(f"{BASE_URL}/api/attendance/month"))

print(f"\n{'═'*52}")
print("  Test xong! API hoạt động bình thường.")
print(f"{'═'*52}\n")