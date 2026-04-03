# action_executor.py - 將 AI 決策轉為實際 ADB 操作
import time
from typing import Optional
from adb_controller import ADBController
from mode_manager import ModeManager
from logger_setup import setup_logger
from config import EMULATOR_WIDTH, EMULATOR_HEIGHT, APP_PACKAGE_MAP

logger = setup_logger()


class ActionExecutor:
    """解析 AI 回傳的 actions，透過 ADB 執行"""

    def __init__(self, controller: ADBController, mode_manager: ModeManager):
        self.adb = controller
        self.mm  = mode_manager

    def execute(self, actions: list[dict]) -> int:
        """執行一組動作，回傳實際操作數（noop 不計）"""
        executed = 0

        for i, action in enumerate(actions):
            atype = action.get("type", "").lower()

            if atype == "noop":
                logger.info("💤 noop")

            elif atype in ("tap", "click"):
                x, y = self._clamp(action.get("x"), action.get("y"))
                if x is not None:
                    self.adb.tap(x, y)
                    executed += 1

            elif atype == "swipe":
                x1, y1 = self._clamp(action.get("x1"), action.get("y1"))
                x2, y2 = self._clamp(action.get("x2"), action.get("y2"))
                if x1 is not None and x2 is not None:
                    dur = int(action.get("duration_ms", 300))
                    self.adb.swipe(x1, y1, x2, y2, dur)
                    executed += 1

            elif atype == "long_press":
                x, y = self._clamp(action.get("x"), action.get("y"))
                if x is not None:
                    dur = int(action.get("duration_ms", 1000))
                    self.adb.long_press(x, y, dur)
                    executed += 1

            elif atype == "wait":
                secs = min(float(action.get("seconds", 1)), 30)
                logger.info(f"⏳ 等待 {secs}s")
                time.sleep(secs)

            elif atype == "back":
                self.adb.press_back()
                executed += 1

            elif atype == "home":
                self.adb.press_home()
                executed += 1

            elif atype == "type":
                text = action.get("text", "")
                if text:
                    logger.info(f"⌨️ 輸入文字: {repr(text[:30])}")
                    self.adb.input_text(text)
                    executed += 1

            elif atype == "open_app":
                app_name = action.get("app_name", "")
                if self._open_app_by_name(app_name):
                    executed += 1

            elif atype == "set_phase":
                phase = action.get("phase", "navigating")
                self.mm.set_game_phase(phase)

            elif atype == "mode_switch":
                target = action.get("mode_name", "")
                reason = action.get("reason", "")
                logger.info(f"🤖 AI 建議切換模式 → {target} ({reason})")
                self.mm.switch_mode(target)

            else:
                logger.warning(f"未知動作: {atype}")

            # 動作間短暫停頓
            if i < len(actions) - 1 and atype not in ("wait", "noop"):
                time.sleep(0.3)

        return executed

    def _open_app_by_name(self, app_name: str) -> bool:
        """依 app 名稱開啟對應 App（查 APP_PACKAGE_MAP）"""
        key = app_name.lower().strip()
        package = APP_PACKAGE_MAP.get(key)
        if package:
            logger.info(f"🚀 open_app: {app_name} → {package}")
            self.adb.launch_app(package)
            return True
        # 模糊比對：名稱包含 key
        for k, pkg in APP_PACKAGE_MAP.items():
            if k in key or key in k:
                logger.info(f"🚀 open_app (模糊): {app_name} → {pkg}")
                self.adb.launch_app(pkg)
                return True
        logger.warning(f"open_app: 找不到 '{app_name}' 的 package name，請在 config.py APP_PACKAGE_MAP 中新增")
        return False

    def _clamp(
        self, x: Optional[int], y: Optional[int]
    ) -> tuple[Optional[int], Optional[int]]:
        if x is None or y is None:
            logger.warning(f"座標缺失: x={x}, y={y}")
            return None, None
        x = max(0, min(int(x), EMULATOR_WIDTH))
        y = max(0, min(int(y), EMULATOR_HEIGHT))
        return x, y
