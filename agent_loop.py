# agent_loop.py - 主控迴圈（支援即時指令、模式切換）
import time
import sys
import threading
import shutil
from datetime import datetime
from pathlib import Path

from config import GAME_MODES, SCREENSHOT_DIR
from logger_setup import setup_logger
from adb_controller import ADBController
from screen_capture import ScreenCapture
from gemini_agent import GeminiAgent
from action_executor import ActionExecutor
from mode_manager import ModeManager
from console import Console

logger = setup_logger()


class GameAgent:
    """遊戲自動操控 Agent — 支援模式切換 & 即時指令"""

    def __init__(self):
        # 核心元件
        self.mode_mgr = ModeManager()
        self.adb = ADBController()
        self.screen = ScreenCapture(self.adb)
        self.gemini = GeminiAgent()
        self.executor = ActionExecutor(self.adb, self.mode_mgr)

        # 控制
        self.shutdown = threading.Event()
        self.console = Console(self.mode_mgr, self.shutdown)

        # 統計
        self.loop_count = 0
        self.noop_count = 0
        self.total_actions = 0
        self.start_time: datetime | None = None

    # ── 啟動 ──────────────────────────────────────────────

    @staticmethod
    def _clear_screenshots():
        """清空截圖目錄"""
        p = Path(SCREENSHOT_DIR)
        if p.exists():
            count = len(list(p.glob("*")))
            shutil.rmtree(p)
            logger.info(f"🗑️ 已清空截圖目錄（{count} 個檔案）")
        p.mkdir(parents=True, exist_ok=True)

    def start(self):
        logger.info("=" * 60)
        logger.info("🎮 LDPlayer Game Agent v2 — 即時指令版")
        logger.info("=" * 60)

        # 0. 清空截圖目錄
        self._clear_screenshots()

        # 1. 連線 ADB
        if not self.adb.connect():
            logger.error("無法連線到 LDPlayer，請確認模擬器已啟動")
            logger.error("提示: 執行 adb devices 確認連線")
            sys.exit(1)

        w, h = self.adb.get_screen_resolution()
        logger.info(f"螢幕解析度: {w} × {h}")

        # 2. 啟動控制台 thread
        self.console.start()

        # 3. 進入主迴圈
        self.start_time = datetime.now()
        logger.info(f"啟動時間: {self.start_time:%Y-%m-%d %H:%M:%S}")
        logger.info("輸入 help 查看指令說明\n")

        try:
            self._main_loop()
        except KeyboardInterrupt:
            pass
        finally:
            self.shutdown.set()
            self._summary()

    # ── 主迴圈 ────────────────────────────────────────────

    def _main_loop(self):
        while not self.shutdown.is_set():
            # 暫停檢查
            if self.mode_mgr.paused:
                time.sleep(0.5)
                continue

            self.loop_count += 1
            mode_cfg = self.mode_mgr.mode_config
            mode_name = self.mode_mgr.current_mode
            game_phase = self.mode_mgr.game_phase

            # Auto掛機中降低頻率為5分鐘，避免浪費 Gemini API 配額
            if game_phase == "auto_playing":
                interval = 300
            else:
                interval = mode_cfg["loop_interval"]

            logger.info(
                f"── #{self.loop_count} [{mode_name}|{game_phase}] (每{interval}s) ──"
            )

            # 1. 檢查連線
            if not self.adb.is_connected():
                logger.warning("ADB 斷線，重連中...")
                if not self.adb.connect():
                    logger.error("重連失敗，10 秒後重試")
                    self._wait(10)
                    continue

            # 2. 截圖
            img_b64 = self.screen.capture_as_base64()
            if img_b64 is None:
                logger.warning("截圖失敗")
                self._wait(interval)
                continue

            # 3. 截圖送 VLM 分析
            result = self.gemini.analyze(
                image_base64=img_b64,
                mode_prompt=mode_cfg["prompt"],
                user_instruction=self.mode_mgr.user_instruction,
            )

            # 清除一次性指令（不管成功與否都清）
            self.mode_mgr.consume_pending()

            if result is None:
                logger.warning("VLM 分析失敗")
                self._wait(interval)
                continue

            # 4. 驗證 set_phase(auto_playing)：
            #    game_state 必須含「比賽中」，且 observation 含 AUTOPLAYING 相關字樣
            game_state_str = result.get("game_state", "")
            observation_str = result.get("observation", "").upper()
            auto_confirmed = (
                "比賽中" in game_state_str
                and any(kw in observation_str for kw in ("AUTOPLAYING", "AUTO PLAYING", "自動進行", "AUTO已開啟", "AUTO亮起"))
            )
            for action in result.get("actions", []):
                if action.get("type") == "set_phase" and action.get("phase") == "auto_playing":
                    if not auto_confirmed:
                        logger.warning(
                            f"⚠️ set_phase(auto_playing) 被攔截 — "
                            f"game_state='{game_state_str}' / observation 未確認 AUTOPLAYING"
                        )
                        action["phase"] = "navigating"

            # 5. 執行動作
            actions = result.get("actions", [])
            is_noop = (
                not actions
                or (len(actions) == 1 and actions[0].get("type") == "noop")
            )

            if is_noop:
                self.noop_count += 1
                max_noop = mode_cfg["max_noop"]
                logger.info(f"💤 noop ({self.noop_count}/{max_noop})")

                if self.noop_count >= max_noop:
                    pause_dur = mode_cfg["pause_duration"]
                    logger.info(
                        f"⏸️ 連續 noop 到達上限，暫停 {pause_dur}s"
                    )
                    self._wait(pause_dur)
                    self.noop_count = 0
            else:
                self.noop_count = 0
                executed = self.executor.execute(actions)
                self.total_actions += executed

            # 5. 等待（用 mode 的 interval）
            self._wait(interval)

    # ── 工具 ──────────────────────────────────────────────

    def _wait(self, seconds: float):
        """可中斷的等待"""
        self.shutdown.wait(timeout=seconds)

    def _summary(self):
        elapsed = datetime.now() - self.start_time if self.start_time else None
        logger.info("\n" + "=" * 60)
        logger.info("📊 運行摘要")
        logger.info(f"   循環: {self.loop_count}")
        logger.info(f"   操作: {self.total_actions}")
        if elapsed:
            logger.info(f"   時間: {elapsed}")
        logger.info("=" * 60)
        logger.info("👋 Agent 已結束")


# ── 入口 ──────────────────────────────────────────────────

if __name__ == "__main__":
    agent = GameAgent()
    agent.start()
