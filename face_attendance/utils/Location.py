import requests
import time
import threading
import sys, os
from typing import Optional
from dataclasses import dataclass

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from utils.config import LOCATION

@dataclass
class LocationInfo:
    latitude  : float
    longitude : float
    address   : str
    city      : str
    accuracy  : str
    timestamp : str

_cache      : Optional[LocationInfo] = None
_cache_time : float = 0
_CACHE_TTL  = 300 


def get_location(
    force_refresh : bool = False,
    mode          : str  = "auto", 
    gps_data      : dict = None  
) -> Optional[LocationInfo]:
    if mode == "gps" and gps_data:
        return _from_gps_data(gps_data)

    if mode == "auto":
        if LOCATION.get("use_fixed", False):
            mode = "fixed"
        else:
            mode = "ip"

    if mode == "fixed":
        return _get_fixed_location()

    if mode == "ip":
        return _get_ip_location(force_refresh)

    return None

def _get_fixed_location() -> Optional[LocationInfo]:
    try:
        return LocationInfo(
            latitude  = LOCATION["latitude"],
            longitude = LOCATION["longitude"],
            address   = LOCATION["address"],
            city      = LOCATION["city"],
            accuracy  = "fixed",
            timestamp = time.strftime("%H:%M:%S %d/%m/%Y")
        )
    except KeyError as e:
        print(f"[Location] Thiếu config: {e}. Kiểm tra LOCATION trong config.py")
        return None

def _from_gps_data(data: dict) -> Optional[LocationInfo]:
    try:
        lat  = float(data["latitude"])
        lng  = float(data["longitude"])
        addr = data.get("address", "")
        city = data.get("city", "")

        if not addr:
            addr = _reverse_geocode(lat, lng)
        if not city:
            city = _get_city_from_coords(lat, lng)

        return LocationInfo(
            latitude  = lat,
            longitude = lng,
            address   = addr,
            city      = city,
            accuracy  = "gps",
            timestamp = time.strftime("%H:%M:%S %d/%m/%Y")
        )
    except (KeyError, ValueError) as e:
        print(f"[Location] GPS data không hợp lệ: {e}")
        return None

def _get_ip_location(force_refresh: bool = False) -> Optional[LocationInfo]:
    global _cache, _cache_time

    if not force_refresh and _cache and (time.time()-_cache_time) < _CACHE_TTL:
        return _cache

    try:
        resp = requests.get(
            "http://ip-api.com/json/?fields=status,lat,lon,city,regionName",
            timeout=6
        )
        data = resp.json()
        if data.get("status") != "success":
            return None

        lat  = float(data["lat"])
        lng  = float(data["lon"])
        city = data.get("city", "")
        addr = _reverse_geocode(lat, lng) or f"{city}, {data.get('regionName','')}"

        loc = LocationInfo(
            latitude  = lat,
            longitude = lng,
            address   = addr,
            city      = city,
            accuracy  = "ip",
            timestamp = time.strftime("%H:%M:%S %d/%m/%Y")
        )
        _cache      = loc
        _cache_time = time.time()
        return loc

    except requests.exceptions.ConnectionError:
        print("[Location] Không có mạng internet.")
        return None
    except Exception as e:
        print(f"[Location] Lỗi IP: {e}")
        return None

def _reverse_geocode(lat: float, lng: float) -> str:
    try:
        resp = requests.get(
            "https://nominatim.openstreetmap.org/reverse",
            params={"lat": lat, "lon": lng, "format": "json",
                    "accept-language": "vi"},
            headers={"User-Agent": "FaceAttendanceSystem/1.0"},
            timeout=5
        )
        parts = resp.json().get("address", {})
        for key in ["road", "suburb", "city_district", "city"]:
            if parts.get(key):
                city = parts.get("city", parts.get("town", ""))
                name = parts[key]
                return f"{name}, {city}" if city and city != name else name
        return resp.json().get("display_name", "")[:60]
    except Exception:
        return ""


def _get_city_from_coords(lat: float, lng: float) -> str:
    try:
        resp = requests.get(
            "http://ip-api.com/json/",
            params={"lat": lat, "lon": lng, "fields": "city"},
            timeout=5
        )
        return resp.json().get("city", "")
    except Exception:
        return ""


def get_location_async(callback, mode: str = "auto"):
    def _run():
        loc = get_location(mode=mode)
        callback(loc)
    threading.Thread(target=_run, daemon=True).start()


def format_short(loc: Optional[LocationInfo]) -> str:
    if not loc:
        return "Đang lấy vị trí..."
    icons = {"fixed": "📍Fixed", "gps": "📡GPS", "ip": "🌐IP"}
    icon  = icons.get(loc.accuracy, "?")
    return f"[{icon}] {loc.address or loc.city}"


def format_coords(loc: Optional[LocationInfo]) -> str:
    if not loc:
        return "---"
    return f"{loc.latitude:.5f}, {loc.longitude:.5f}"


def get_accuracy_label(loc: Optional[LocationInfo]) -> str:
    if not loc:
        return "Không xác định"
    labels = {
        "fixed": "Vị trí cố định (100% chính xác)",
        "gps"  : "GPS điện thoại (~5-10m)",
        "ip"   : "Ước lượng qua IP (~1-5km)",
    }
    return labels.get(loc.accuracy, "Không rõ")