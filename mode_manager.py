# mode_manager.py - 遊戲模式管理 & 使用者指令
import threading
from typing import Optional
from logger_setup import setup_logger
from config import GAME_MODES, DEFAULT_MODE

logger = setup_logger()


class ModeManager:
    """
    管理遊戲模式與使用者即時指令。
    所有欄位都是 thread-safe 的，可以被主迴圈和控制台 thread 同時存取。
    """

    def __init__(self):
        self._lock = threading.Lock()
        self._current_mode: str = DEFAULT_MODE
        self._user_instruction: str = ""
        self._pending_instruction: Optional[str] = None  # 一次性指令
        self._paused: bool = False
        self._game_phase: str = "navigating"  # "navigating" | "auto_playing"

    # ── 模式 ──────────────────────────────────────────────

    @property
    def current_mode(self) -> str:
        with self._lock:
            return self._current_mode

    @property
    def mode_config(self) -> dict:
        with self._lock:
            return GAME_MODES.get(self._current_mode, GAME_MODES[DEFAULT_MODE])

    def switch_mode(self, mode_name: str) -> bool:
        """切換遊戲模式。回傳是否成功。"""
        mode_name = mode_name.strip().lower()
        if mode_name not in GAME_MODES:
            logger.warning(
                f"未知模式: {mode_name}，可用: {', '.join(GAME_MODES.keys())}"
            )
            return False
        with self._lock:
            old = self._current_mode
            self._current_mode = mode_name
        desc = GAME_MODES[mode_name]["description"]
        logger.info(f"🔄 模式切換: {old} → {mode_name} ({desc})")
        return True

    # ── 遊戲階段 ──────────────────────────────────────────

    @property
    def game_phase(self) -> str:
        with self._lock:
            return self._game_phase

    def set_game_phase(self, phase: str):
        """設定遊戲階段：navigating（導航/選單）或 auto_playing（Auto掛機中）"""
        if phase not in ("navigating", "auto_playing"):
            logger.warning(f"未知 phase: {phase}")
            return
        with self._lock:
            old = self._game_phase
            self._game_phase = phase
        if old != phase:
            label = "🎮 AUTO掛機中（5分鐘後再截圖）" if phase == "auto_playing" else "🗺️ 導航模式（快速輪詢）"
            logger.info(f"遊戲階段: {old} → {phase}  {label}")

    # ── 使用者指令 ────────────────────────────────────────

    @property
    def user_instruction(self) -> str:
        """取得當前生效的使用者指令（含一次性指令）"""
        with self._lock:
            parts = []
            if self._user_instruction:
                parts.append(f"[常駐指令] {self._user_instruction}")
            if self._pending_instruction:
                parts.append(f"[即時指令 — 本次執行後清除] {self._pending_instruction}")
            return "\n".join(parts) if parts else "（無額外指令）"

    def set_instruction(self, instruction: str):
        """設定常駐指令（持續生效直到清除）"""
        with self._lock:
            self._user_instruction = instruction.strip()
        if instruction.strip():
            logger.info(f"📌 常駐指令已設定: {instruction.strip()}")
        else:
            logger.info("📌 常駐指令已清除")

    def send_once(self, instruction: str):
        """發送一次性指令（執行一次後自動清除）"""
        with self._lock:
            self._pending_instruction = instruction.strip()
        logger.info(f"⚡ 一次性指令: {instruction.strip()}")

    def consume_pending(self):
        """由主迴圈呼叫：取出並清除一次性指令"""
        with self._lock:
            self._pending_instruction = None

    # ── 暫停 ──────────────────────────────────────────────

    @property
    def paused(self) -> bool:
        with self._lock:
            return self._paused

    def toggle_pause(self) -> bool:
        with self._lock:
            self._paused = not self._paused
            state = self._paused
        logger.info(f"{'⏸️ 已暫停' if state else '▶️ 已繼續'}")
        return state

    # ── 狀態摘要 ──────────────────────────────────────────

    def status_summary(self) -> str:
        with self._lock:
            mode = self._current_mode
            cfg = GAME_MODES.get(mode, {})
            inst = self._user_instruction or "（無）"
            paused = "⏸️ 暫停中" if self._paused else "▶️ 運行中"
            phase = self._game_phase
        if phase == "auto_playing":
            freq = "每 300s（Auto掛機）"
        else:
            freq = f"每 {cfg.get('loop_interval', '?')}s"
        return (
            f"狀態: {paused}\n"
            f"模式: {mode} — {cfg.get('description', '?')}\n"
            f"階段: {phase}\n"
            f"頻率: {freq}\n"
            f"常駐指令: {inst}"
        )
