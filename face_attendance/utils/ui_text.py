import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import os

_FONT_PATHS = [
    "C:/Windows/Fonts/arial.ttf",
    "C:/Windows/Fonts/segoeui.ttf",
    "C:/Windows/Fonts/tahoma.ttf",
    "C:/Windows/Fonts/calibri.ttf",
    "C:/Windows/Fonts/times.ttf",
]

_font_cache = {}


def _get_font(size: int) -> ImageFont.FreeTypeFont:
    if size in _font_cache:
        return _font_cache[size]

    for path in _FONT_PATHS:
        if os.path.exists(path):
            try:
                font = ImageFont.truetype(path, size)
                _font_cache[size] = font
                return font
            except Exception:
                continue

    font = ImageFont.load_default()
    _font_cache[size] = font
    return font


def put_text_vn(
    img        : np.ndarray,
    text       : str,
    pos        : tuple,
    font_size  : int = 16,
    color      : tuple = (230, 230, 230),   # BGR
    bold       : bool = False,
) -> np.ndarray:
    img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    pil_img = Image.fromarray(img_rgb)
    draw    = ImageDraw.Draw(pil_img)
    font    = _get_font(font_size)

    r, g, b = color[2], color[1], color[0]

    x, y = pos
    if bold:
        draw.text((x+1, y), text, font=font, fill=(r, g, b))
    draw.text((x, y), text, font=font, fill=(r, g, b))

    result = cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)
    return result


def put_text_vn_center(
    img      : np.ndarray,
    text     : str,
    y        : int,
    font_size: int = 16,
    color    : tuple = (230, 230, 230),
    bold     : bool = False,
) -> np.ndarray:
    approx_w = int(len(text) * font_size * 0.6)
    x = max(0, (img.shape[1] - approx_w) // 2)
    return put_text_vn(img, text, (x, y), font_size, color, bold)