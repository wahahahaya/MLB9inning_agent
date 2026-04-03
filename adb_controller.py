# adb_controller.py - ADB 連線 & 操控 LDPlayer
import subprocess
import time
from typing import Optional
from logger_setup import setup_logger
from config import ADB_PATH, ADB_SERIAL, LDCONSOLE_PATH, EMULATOR_INDEX

logger = setup_logger()


class ADBController:
    """透過 ADB 控制 LDPlayer 模擬器"""

    def __init__(
        self,
        adb_path: str = ADB_PATH,
        serial: str = ADB_SERIAL,
    ):
        self.adb_path = adb_path
        self.serial = serial
        self._connected = False

    # ── ADB 基礎 ──────────────────────────────────────────

    def _run_adb(self, *args: str, timeout: int = 10) -> str:
        """執行 ADB 指令並回傳 stdout"""
        cmd = [self.adb_path, "-s", self.serial, *args]
        logger.debug(f"ADB 指令: {' '.join(cmd)}")
        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=timeout,
                encoding="utf-8",
                errors="replace",
            )
            if result.returncode != 0 and result.stderr.strip():
                logger.warning(f"ADB stderr: {result.stderr.strip()}")
            return result.stdout.strip()
        except subprocess.TimeoutExpired:
            logger.error(f"ADB 指令逾時: {' '.join(cmd)}")
            return ""
        except FileNotFoundError:
            logger.error(f"找不到 ADB: {self.adb_path}")
            return ""

    def _run_ldconsole(self, *args: str) -> str:
        """執行 ldconsole 指令"""
        cmd = [LDCONSOLE_PATH, *args]
        logger.debug(f"ldconsole 指令: {' '.join(cmd)}")
        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=15,
                encoding="utf-8",
                errors="replace",
            )
            return result.stdout.strip()
        except Exception as e:
            logger.error(f"ldconsole 錯誤: {e}")
            return ""

    # ── 連線管理 ──────────────────────────────────────────

    def _adb_connect_raw(self) -> str:
        """執行 adb connect（不帶 -s 旗標）"""
        cmd = [self.adb_path, "connect", self.serial]
        logger.debug(f"ADB 指令: {' '.join(cmd)}")
        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=10,
                encoding="utf-8",
                errors="replace",
            )
            return result.stdout.strip()
        except Exception as e:
            logger.warning(f"adb connect 例外: {e}")
            return ""

    def _adb_devices_raw(self) -> str:
        """執行 adb devices（不帶 -s 旗標）"""
        cmd = [self.adb_path, "devices"]
        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=10,
                encoding="utf-8",
                errors="replace",
            )
            return result.stdout.strip()
        except Exception as e:
            logger.warning(f"adb devices 例外: {e}")
            return ""

    def connect(self) -> bool:
        """連線到 LDPlayer，含啟動與輪詢重試"""
        logger.info(f"正在連線到 LDPlayer ({self.serial})...")

        # 先確認模擬器是否運行中
        running = self._run_ldconsole("isrunning", "--index", str(EMULATOR_INDEX))
        if running.strip().lower() != "running":
            logger.warning("LDPlayer 未運行，嘗試啟動...")
            self._run_ldconsole("launch", "--index", str(EMULATOR_INDEX))
            logger.info("等待 LDPlayer 啟動（初始 30 秒）...")
            time.sleep(30)

        # 輪詢重試，最多等 90 秒
        max_wait = 90
        poll_interval = 5
        elapsed = 0
        while elapsed <= max_wait:
            connect_result = self._adb_connect_raw()
            logger.info(f"ADB connect: {connect_result}")

            devices = self._adb_devices_raw()
            if self.serial in devices and "offline" not in devices and "device" in devices:
                self._connected = True
                logger.info("✅ ADB 連線成功")
                return True

            if elapsed < max_wait:
                logger.info(f"尚未就緒，{poll_interval} 秒後重試（已等 {elapsed}s / {max_wait}s）...")
                time.sleep(poll_interval)
                elapsed += poll_interval
            else:
                break

        logger.error("❌ ADB 連線失敗")
        self._connected = False
        return False

    def is_connected(self) -> bool:
        """檢查 ADB 是否連線中"""
        devices = self._run_adb("devices")
        connected = self.serial in devices and "offline" not in devices
        self._connected = connected
        return connected

    # ── 截圖 ──────────────────────────────────────────────

    def screencap(self) -> Optional[bytes]:
        """截取模擬器螢幕，回傳 PNG bytes"""
        cmd = [self.adb_path, "-s", self.serial, "exec-out", "screencap", "-p"]
        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                timeout=10,
            )
            if result.returncode == 0 and len(result.stdout) > 100:
                return result.stdout
            else:
                logger.error("截圖失敗或圖片過小")
                return None
        except Exception as e:
            logger.error(f"截圖錯誤: {e}")
            return None

    # ── 輸入操作 ──────────────────────────────────────────

    def tap(self, x: int, y: int):
        """點擊螢幕座標"""
        logger.info(f"👆 點擊 ({x}, {y})")
        self._run_adb("shell", "input", "tap", str(x), str(y))

    def swipe(
        self, x1: int, y1: int, x2: int, y2: int, duration_ms: int = 300
    ):
        """滑動螢幕"""
        logger.info(f"👉 滑動 ({x1},{y1}) → ({x2},{y2}) [{duration_ms}ms]")
        self._run_adb(
            "shell", "input", "swipe",
            str(x1), str(y1), str(x2), str(y2), str(duration_ms),
        )

    def long_press(self, x: int, y: int, duration_ms: int = 1000):
        """長按"""
        logger.info(f"👇 長按 ({x}, {y}) [{duration_ms}ms]")
        # 長按 = 原地 swipe
        self._run_adb(
            "shell", "input", "swipe",
            str(x), str(y), str(x), str(y), str(duration_ms),
        )

    def press_back(self):
        """按返回鍵"""
        logger.info("⬅️ 按返回鍵")
        self._run_adb("shell", "input", "keyevent", "4")

    def press_home(self):
        """按 Home 鍵"""
        logger.info("🏠 按 Home 鍵")
        self._run_adb("shell", "input", "keyevent", "3")

    def input_text(self, text: str):
        """輸入文字"""
        logger.info(f"⌨️ 輸入文字: {text}")
        # 使用 ADB 的 input text（不支援中文）
        self._run_adb("shell", "input", "text", text.replace(" ", "%s"))

    # ── App 控制 ──────────────────────────────────────────

    def launch_app(self, package_name: str, activity: str = ""):
        """啟動 App"""
        if activity:
            self._run_adb(
                "shell", "am", "start", "-n", f"{package_name}/{activity}"
            )
        else:
            self._run_adb(
                "shell", "monkey", "-p", package_name,
                "-c", "android.intent.category.LAUNCHER", "1",
            )
        logger.info(f"🚀 啟動 App: {package_name}")

    def get_current_activity(self) -> str:
        """取得當前前景 Activity"""
        result = self._run_adb(
            "shell", "dumpsys", "activity", "activities",
        )
        for line in result.split("\n"):
            if "mResumedActivity" in line or "topResumedActivity" in line:
                return line.strip()
        return ""

    # ── 裝置資訊 ──────────────────────────────────────────

    def get_screen_resolution(self) -> tuple[int, int]:
        """取得螢幕解析度"""
        result = self._run_adb("shell", "wm", "size")
        # 輸出格式: Physical size: 1280x720
        if "x" in result:
            parts = result.split(":")[-1].strip().split("x")
            return int(parts[0]), int(parts[1])
        return 0, 0
