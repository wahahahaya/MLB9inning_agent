# console.py - 互動式控制台（獨立 thread 運行）
import threading
import shlex
from mode_manager import ModeManager
from logger_setup import setup_logger
from config import GAME_MODES

logger = setup_logger()

HELP_TEXT = """
╔══════════════════════════════════════════════════════════╗
║                  🎮 Game Agent 控制台                    ║
╠══════════════════════════════════════════════════════════╣
║                                                          ║
║  模式切換:                                                ║
║    mode <名稱>        切換模式                            ║
║    modes              列出所有可用模式                     ║
║                                                          ║
║  指令系統:                                                ║
║    do <指令>          一次性指令（執行後自動清除）          ║
║    set <指令>         常駐指令（持續生效）                  ║
║    clear              清除常駐指令                         ║
║                                                          ║
║  控制:                                                    ║
║    pause / resume     暫停 / 繼續                         ║
║    status             查看當前狀態                         ║
║    help               顯示本說明                          ║
║    quit               結束 Agent                          ║
║                                                          ║
║  範例:                                                    ║
║    > mode league          聯賽自動掛機                     ║
║    > mode batting         切到手動打擊                     ║
║    > do 幫我穿上金裝備       一次性指令                    ║
║    > set 看到能量飲料就使用   常駐指令                     ║
║    > do 去商店領免費卡包      一次性指令                   ║
║                                                          ║
╚══════════════════════════════════════════════════════════╝
""".strip()


class Console:
    """
    互動式控制台，在獨立 thread 中運行。
    使用者可以在 Agent 運行的同時輸入指令。
    """

    def __init__(self, mode_manager: ModeManager, shutdown_event: threading.Event):
        self.mm = mode_manager
        self.shutdown = shutdown_event
        self._thread: threading.Thread | None = None

    def start(self):
        """啟動控制台 thread"""
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def _loop(self):
        print(f"\n  ▶️  league 模式已啟動，輸入 help 查看指令\n")
        while not self.shutdown.is_set():
            try:
                raw = input("\033[96m❯\033[0m ").strip()
            except (EOFError, KeyboardInterrupt):
                self.shutdown.set()
                break

            if not raw:
                continue

            self._handle(raw)

    def _handle(self, raw: str):
        # 解析指令（第一個 token 是命令，其餘是參數）
        parts = raw.split(maxsplit=1)
        cmd = parts[0].lower()
        arg = parts[1] if len(parts) > 1 else ""

        # ── 模式 ──
        if cmd == "mode":
            if not arg:
                print("  用法: mode <名稱>，輸入 modes 查看列表")
                return
            if not self.mm.switch_mode(arg):
                print(f"  ❌ 未知模式: {arg}")
                self._print_modes()

        elif cmd == "modes":
            self._print_modes()

        # ── 指令 ──
        elif cmd == "do":
            if not arg:
                print("  用法: do <你想讓 AI 做的事>")
                return
            self.mm.send_once(arg)
            print(f"  ⚡ 一次性指令已發送: {arg}")

        elif cmd == "set":
            if not arg:
                print("  用法: set <常駐指令>")
                return
            self.mm.set_instruction(arg)
            print(f"  📌 常駐指令: {arg}")

        elif cmd == "clear":
            self.mm.set_instruction("")
            print("  📌 常駐指令已清除")

        # ── 控制 ──
        elif cmd in ("pause", "resume", "p"):
            self.mm.toggle_pause()

        elif cmd in ("status", "s"):
            print("  " + self.mm.status_summary().replace("\n", "\n  "))

        elif cmd in ("help", "h", "?"):
            print(HELP_TEXT)

        elif cmd in ("quit", "exit", "q"):
            print("  正在結束...")
            self.shutdown.set()

        else:
            # 如果不是已知指令，當作一次性指令處理
            self.mm.send_once(raw)
            print(f"  ⚡ 當作一次性指令: {raw}")

    def _print_modes(self):
        current = self.mm.current_mode
        print("  可用模式:")
        for name, cfg in GAME_MODES.items():
            marker = " 👈" if name == current else ""
            interval = cfg["loop_interval"]
            print(f"    {name:10s} — {cfg['description']} [{interval}s/loop]{marker}")
