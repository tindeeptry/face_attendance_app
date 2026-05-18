import sqlite3, csv, os, sys, time
from datetime import datetime
from typing import List, Optional
from contextlib import contextmanager

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from utils.config import ATTENDANCE, LOG_DIR

DB_PATH = ATTENDANCE["db_path"]


@contextmanager
def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db():
    os.makedirs(LOG_DIR, exist_ok=True)
    with get_conn() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS employees (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                name        TEXT    NOT NULL UNIQUE,
                department  TEXT    DEFAULT 'Chung',
                created_at  TEXT    NOT NULL
            );

            CREATE TABLE IF NOT EXISTS attendance (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                name        TEXT    NOT NULL,
                date        TEXT    NOT NULL,
                time_in     TEXT    NOT NULL,
                confidence  REAL    DEFAULT 0.0,
                method      TEXT    DEFAULT 'face',
                latitude    REAL    DEFAULT NULL,
                longitude   REAL    DEFAULT NULL,
                address     TEXT    DEFAULT '',
                city        TEXT    DEFAULT '',
                location_type TEXT  DEFAULT '',
                created_at  TEXT    NOT NULL
            );

            CREATE INDEX IF NOT EXISTS idx_name ON attendance(name);
            CREATE INDEX IF NOT EXISTS idx_date ON attendance(date);
        """)

        cols = [r[1] for r in conn.execute("PRAGMA table_info(attendance)")]
        for col, typ in [
            ("latitude",      "REAL"),
            ("longitude",     "REAL"),
            ("address",       "TEXT DEFAULT ''"),
            ("city",          "TEXT DEFAULT ''"),
            ("location_type", "TEXT DEFAULT ''"),
        ]:
            if col not in cols:
                conn.execute(f"ALTER TABLE attendance ADD COLUMN {col} {typ}")

    print(f"[DB] OK → {DB_PATH}")


class AttendanceDB:
    def __init__(self):
        init_db()
        self._cooldowns = {}
        self._cooldown  = ATTENDANCE["cooldown_seconds"]

    def log(
        self,
        name        : str,
        confidence  : float = 0.0,
        method      : str   = "face",
        location    = None 
    ) -> dict:
        if not name or name.strip() == "" or name == "Unknown":
            return {"success": False, "message": "Tên không hợp lệ"}

        name = name.strip()
        now  = time.time()

        if name in self._cooldowns:
            remaining = self._cooldown - (now - self._cooldowns[name])
            if remaining > 0:
                return {
                    "success"       : False,
                    "message"       : f"Đã chấm, còn {int(remaining)}s",
                    "already_logged": True,
                    "cooldown_left" : int(remaining)
                }

        dt       = datetime.now()
        date_str = dt.strftime("%d/%m/%Y")
        time_str = dt.strftime("%H:%M:%S")
        now_str  = dt.strftime("%Y-%m-%d %H:%M:%S")

        lat, lng, addr, city, loc_type = None, None, "", "", ""
        if location:
            lat      = location.latitude
            lng      = location.longitude
            addr     = location.address
            city     = location.city
            loc_type = location.accuracy 

        self._ensure_employee(name)

        with get_conn() as conn:
            conn.execute(
                """INSERT INTO attendance
                   (name, date, time_in, confidence, method,
                    latitude, longitude, address, city, location_type, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (name, date_str, time_str, confidence, method,
                 lat, lng, addr, city, loc_type, now_str)
            )

        self._cooldowns[name] = now

        loc_info = f" | {addr or city}" if (addr or city) else ""
        print(f"[✓ Chấm công] {name}  {time_str}  conf={confidence:.1f}{loc_info}")

        return {
            "success"   : True,
            "message"   : f"Chấm công thành công lúc {time_str}",
            "name"      : name,
            "date"      : date_str,
            "time_in"   : time_str,
            "confidence": confidence,
            "address"   : addr,
        }

    def _ensure_employee(self, name: str):
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with get_conn() as conn:
            conn.execute(
                "INSERT OR IGNORE INTO employees (name, created_at) VALUES (?, ?)",
                (name, now_str)
            )

    def get_today(self) -> List[dict]:
        today = datetime.now().strftime("%d/%m/%Y")
        with get_conn() as conn:
            rows = conn.execute(
                """SELECT id, name, date, time_in, confidence,
                          latitude, longitude, address, city, location_type
                   FROM attendance WHERE date = ?
                   ORDER BY time_in""", (today,)
            ).fetchall()
        return [dict(r) for r in rows]

    def get_month(self, month: int = None, year: int = None) -> List[dict]:
        now   = datetime.now()
        month = month or now.month
        year  = year  or now.year
        with get_conn() as conn:
            rows = conn.execute(
                """SELECT id, name, date, time_in, confidence,
                          latitude, longitude, address, city, location_type
                   FROM attendance WHERE date LIKE ?
                   ORDER BY date, time_in""",
                (f"%/{month:02d}/{year}",)
            ).fetchall()
        return [dict(r) for r in rows]

    def get_by_name(self, name: str, limit: int = 30) -> List[dict]:
        with get_conn() as conn:
            rows = conn.execute(
                """SELECT name, date, time_in, confidence,
                          latitude, longitude, address, city, location_type
                   FROM attendance WHERE name = ?
                   ORDER BY created_at DESC LIMIT ?""",
                (name, limit)
            ).fetchall()
        return [dict(r) for r in rows]

    def get_employees(self) -> List[str]:
        with get_conn() as conn:
            rows = conn.execute(
                "SELECT name FROM employees ORDER BY name"
            ).fetchall()
        return [r["name"] for r in rows]

    def get_cooldown_left(self, name: str) -> int:
        if name not in self._cooldowns:
            return 0
        return max(0, int(self._cooldown - (time.time() - self._cooldowns[name])))

    def report_today(self):
        rows  = self.get_today()
        today = datetime.now().strftime("%d/%m/%Y")
        print(f"\n{'═'*70}")
        print(f"  BÁO CÁO CHẤM CÔNG — {today}")
        print(f"{'═'*70}")
        print(f"  {'HỌ TÊN':<20} {'GIỜ VÀO':<10} {'VỊ TRÍ':<30} CONF")
        print(f"{'─'*70}")
        if not rows:
            print("  Chưa có ai chấm công hôm nay.")
        else:
            for r in rows:
                loc = r.get("address") or r.get("city") or "Không có"
                loc = loc[:28]
                print(f"  {r['name']:<20} {r['time_in']:<10} {loc:<30} {r['confidence']:.1f}")
        print(f"{'─'*70}")
        print(f"  Tổng: {len(rows)} lượt\n")

    def report_month(self, month: int = None, year: int = None):
        now   = datetime.now()
        month = month or now.month
        year  = year  or now.year
        rows  = self.get_month(month, year)
        summary = {}
        for r in rows:
            summary.setdefault(r["name"], set()).add(r["date"])
        print(f"\n{'═'*50}")
        print(f"  TỔNG HỢP THÁNG {month:02d}/{year}")
        print(f"{'═'*50}")
        for name, days in sorted(summary.items()):
            print(f"  {name:<25} {len(days)} ngày")
        print(f"{'─'*50}")
        print(f"  Tổng lượt: {len(rows)} | Nhân viên: {len(summary)}\n")

    def export_csv(self, output_path: str = None, month: int = None) -> str:
        rows = self.get_month(month) if month else []
        if not month:
            with get_conn() as conn:
                raw = conn.execute(
                    """SELECT name, date, time_in, confidence,
                              latitude, longitude, address, city, location_type
                       FROM attendance ORDER BY date, time_in"""
                ).fetchall()
            rows = [dict(r) for r in raw]

        if not output_path:
            suffix = f"thang{month:02d}" if month else "tatca"
            output_path = os.path.join(
                LOG_DIR,
                f"chamcong_{suffix}_{datetime.now().strftime('%Y%m%d_%H%M')}.csv"
            )

        with open(output_path, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f)
            writer.writerow([
                "Họ tên", "Ngày", "Giờ vào", "Confidence",
                "Vĩ độ", "Kinh độ", "Địa chỉ", "Thành phố", "Loại vị trí"
            ])
            for r in rows:
                writer.writerow([
                    r["name"], r["date"], r["time_in"],
                    f"{r['confidence']:.1f}",
                    r.get("latitude") or "",
                    r.get("longitude") or "",
                    r.get("address") or "",
                    r.get("city") or "",
                    r.get("location_type") or "",
                ])

        print(f"[Xuất CSV] {len(rows)} dòng → {output_path}")
        return output_path

    def delete_employee(self, name: str) -> bool:
        with get_conn() as conn:
            conn.execute("DELETE FROM attendance WHERE name = ?", (name,))
            cur = conn.execute("DELETE FROM employees WHERE name = ?", (name,))
        if cur.rowcount > 0:
            print(f"[Xóa] Đã xóa '{name}'")
            return True
        print(f"[Xóa] Không tìm thấy '{name}'")
        return False
    
    def delete_attendance(self, record_id: int) -> bool:
        with get_conn() as conn:
            cur = conn.execute(
                "DELETE FROM attendance WHERE id = ?",
                (record_id,)
            )
        return cur.rowcount > 0

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--report", choices=["today", "month"], default="today")
    parser.add_argument("--list",   action="store_true")
    parser.add_argument("--export", action="store_true")
    parser.add_argument("--name",   default=None)
    parser.add_argument("--delete", default=None)
    parser.add_argument("--month",  type=int, default=None)
    args = parser.parse_args()

    db = AttendanceDB()

    if args.list:
        emps = db.get_employees()
        print(f"\nDanh sách nhân viên ({len(emps)} người):")
        for e in emps:
            print(f"  - {e}")
    elif args.name:
        rows = db.get_by_name(args.name)
        print(f"\nLịch sử chấm công: {args.name}")
        print(f"  {'NGÀY':<14} {'GIỜ VÀO':<10} {'ĐỊA CHỈ':<35} CONF")
        print("─" * 65)
        for r in rows:
            loc = r.get("address") or r.get("city") or "Không có"
            print(f"  {r['date']:<12} {r['time_in']:<10} {loc[:33]:<35} {r['confidence']:.1f}")
    elif args.delete:
        if input(f"Xác nhận xóa '{args.delete}'? (y/N): ").lower() == 'y':
            db.delete_employee(args.delete)
    elif args.export:
        db.export_csv(month=args.month)
    elif args.report == "month":
        db.report_month(month=args.month)
    else:
        db.report_today()