# screen_capture.py - 截圖 & 圖片處理
import base64
import io
import os
from datetime import datetime
from typing import Optional
from PIL import Image

from adb_controller import ADBController
from logger_setup import setup_logger
from config import (
    SCREENSHOT_DIR,
    SCREENSHOT_WIDTH,
    SCREENSHOT_HEIGHT,
    SCREENSHOT_QUALITY,
    SAVE_SCREENSHOTS,
)

logger = setup_logger()


class ScreenCapture:
    """負責截圖、縮放、轉 base64"""

    def __init__(self, controller: ADBController):
        self.controller = controller
        os.makedirs(SCREENSHOT_DIR, exist_ok=True)

    def capture(self) -> Optional[Image.Image]:
        """截取螢幕並回傳 PIL Image"""
        raw_png = self.controller.screencap()
        if raw_png is None:
            return None
        try:
            img = Image.open(io.BytesIO(raw_png))
            return img
        except Exception as e:
            logger.error(f"解析截圖失敗: {e}")
            return None

    def capture_and_resize(self) -> Optional[Image.Image]:
        """截圖並縮放到適合 API 的大小"""
        img = self.capture()
        if img is None:
            return None

        # 縮放（保持比例或強制指定大小）
        img_resized = img.resize(
            (SCREENSHOT_WIDTH, SCREENSHOT_HEIGHT),
            Image.Resampling.LANCZOS,
        )
        logger.debug(
            f"截圖縮放: {img.size} → {img_resized.size}"
        )
        return img_resized

    def to_base64(self, img: Image.Image, format: str = "JPEG") -> str:
        """PIL Image → base64 字串"""
        buf = io.BytesIO()
        if format.upper() == "JPEG":
            # JPEG 不支援 RGBA
            if img.mode == "RGBA":
                img = img.convert("RGB")
            img.save(buf, format="JPEG", quality=SCREENSHOT_QUALITY)
        else:
            img.save(buf, format=format)
        return base64.standard_b64encode(buf.getvalue()).decode("utf-8")

    def capture_as_base64(self) -> Optional[str]:
        """一步到位：截圖 → 縮放 → base64"""
        img = self.capture_and_resize()
        if img is None:
            return None
        if SAVE_SCREENSHOTS:
            self._save_screenshot(img)
        return self.to_base64(img)

    def _save_screenshot(self, img: Image.Image):
        """儲存截圖到本地，方便事後檢查"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        path = os.path.join(SCREENSHOT_DIR, f"screen_{timestamp}.jpg")
        try:
            if img.mode == "RGBA":
                img = img.convert("RGB")
            img.save(path, "JPEG", quality=SCREENSHOT_QUALITY)
            logger.debug(f"截圖已儲存: {path}")
        except Exception as e:
            logger.warning(f"儲存截圖失敗: {e}")
