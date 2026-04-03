# config.py - 所有設定集中管理
import os

# ============================================================
# Google Gemini API 設定
# ============================================================
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "輸入你的 API")
GEMINI_MODEL = "gemini-2.5-flash"

# ============================================================
# 本地 VLM Server 設定（填入後會取代 Gemini）
# 留空字串 "" 則繼續使用 Gemini
# ============================================================
LOCAL_VLM_URL   = os.environ.get("LOCAL_VLM_URL",   "http://localhost:8335/v1")
LOCAL_VLM_MODEL = os.environ.get("LOCAL_VLM_MODEL", "ByteDance-Seed/UI-TARS-1.5-7B")

# ============================================================
# LDPlayer 設定
# ============================================================
LDPLAYER_DIR = r"D:\LDPlayer\LDPlayer9"
LDCONSOLE_PATH = os.path.join(LDPLAYER_DIR, "ldconsole.exe")
ADB_PATH = os.path.join(LDPLAYER_DIR, "adb.exe")
EMULATOR_INDEX = 0

ADB_HOST = "127.0.0.1"
ADB_PORT = 5555
ADB_SERIAL = f"{ADB_HOST}:{ADB_PORT}"

# ============================================================
# 截圖設定
# ============================================================
SCREENSHOT_DIR = os.path.join(os.path.dirname(__file__), "screenshots")
SCREENSHOT_WIDTH = 1280
SCREENSHOT_HEIGHT = 720
SCREENSHOT_QUALITY = 85
EMULATOR_WIDTH = 1280
EMULATOR_HEIGHT = 720

# ============================================================
# Agent 設定
# ============================================================
MAX_ACTIONS_PER_LOOP = 5
MAX_HISTORY_LENGTH = 15
DEFAULT_MODE = "league"

# ============================================================
# App 名稱 → Package Name 對照表（供 open_app 動作使用）
# ============================================================
APP_PACKAGE_MAP = {
    "mlb9局職棒26": "com.com2usen.mlb9.ww",
    "mlb9 innings 26": "com.com2usen.mlb9.ww",
    "mlb9": "com.com2usen.mlb9.ww",
    "mlb": "com.com2usen.mlb9.ww",
}

# ============================================================
# 遊戲模式定義 — MLB 9局職棒 (MLB 9 Innings) 專用
# ============================================================
# 遊戲概要：Com2uS 出品的 MLB 官方授權棒球手遊。
# 核心玩法：球員卡收集/養成 + 棒球比賽（可手動打擊/投球或 Auto）
# 卡片階級：一般 → 黃銅 → 炫銀 → 炫金 → 白金 → 黑鑽
# 主要模式：聯賽、大師聯賽、排名賽、俱樂部賽、關卡挑戰、友誼賽
# UI 特徵：主畫面下方有多個 tab（首頁/比賽/球隊/商店/更多）
#          比賽中右上角有 Auto 按鈕，快速比賽按鈕在結果頁

GAME_MODES = {
    # ── 聯賽掛機（最常用）─────────────────────────────────
    "league": {
        "description": "聯賽自動掛機 — Auto 打完整賽季拿獎勵",
        "loop_interval": 4,
        "max_noop": 20,
        "pause_duration": 60,
        "prompt": (
            "你正在操控 LDPlayer 模擬器上的《MLB 9局職棒26》(MLB 9 Innings 26) 遊戲。\n"
            "目標：自動完成聯賽掛機，每場用 Auto 模式跑完，反覆循環。\n\n"
            "【完整流程 — 依序循環執行】\n\n"
            "STEP 1 — 進入遊戲\n"
            "- 若在模擬器桌面：點擊「MLB9局職棒26」圖示\n"
            "  （藍底Com2uS棒球圖，上方一排圖示中從左數第4個）\n"
            "  或執行 open_app(app_name='MLB9局職棒26') 直接開啟\n"
            "- 若在遊戲主畫面：尋找並點擊「聯賽」入口\n\n"
            "STEP 2 — 開始下一場\n"
            "- 找到「NEXT SCHEDULE」/「下一場賽程」按鈕並點擊\n\n"
            "STEP 3 — 選擇比賽模式（三選一）\n"
            "- 出現三個選項時：★永遠點「整場比賽」(Full Game)，在中央★\n"
            "- 絕對不點「進攻」(左) 或「防守」(右)\n\n"
            "STEP 4 — 賽前確認\n"
            "- 若「快速進行」/「Simulate」/「Sim」有勾選 → 點擊取消勾選\n"
            "- 確認取消後，點「PLAY BALL」/「開始比賽」\n\n"
            "STEP 5 — 跳過開場動畫\n"
            "- 比賽開始會有球員介紹動畫\n"
            "- 連點螢幕中央 4 下跳過（約 640,360 附近）\n\n"
            "STEP 6 — 開啟 Auto\n"
            "- 找到右上角「AUTO」按鈕並點擊\n"
            "- 看到「AUTOPLAYING」代表成功，等待比賽進行\n\n"
            "STEP 7 — 等待比賽中\n"
            "- 看到「AUTOPLAYING」：執行 wait()，不需操作\n"
            "- 「AUTOPLAYING」消失且仍在球場並顯示「AUTO」→ 重新點擊 AUTO\n\n"
            "STEP 8 — 比賽結算\n"
            "- 出現勝負結算、獎勵列表、經驗值條 → 點「確認」/「OK」/「NEXT」/「繼續」\n"
            "- 所有獎勵領完後回 STEP 2\n\n"
            "其他情況處理：\n"
            "- 廣告/公告彈窗 → 點右上角 X 或「關閉」\n"
            "- 省電/黑屏提示 → 向右拖動解鎖\n"
            "- 載入中畫面 → wait()\n"
            "- 賽季結束三選一彈出 → wait()，回報此狀況\n"
            "- 卡包/獎勵箱 → 點「全部領取」或逐一點開\n"
        ),
    },

    # ── 大師聯賽 ──────────────────────────────────────────
    "master": {
        "description": "大師聯賽掛機 — 高難度聯賽，必出白金",
        "loop_interval": 6,
        "max_noop": 20,
        "pause_duration": 60,
        "prompt": (
            "你正在操控 LDPlayer 模擬器上的《MLB 9局職棒26》遊戲。\n"
            "目標：在大師聯賽中 Auto 掛機，三選一必出白金卡。\n\n"
            "【流程】\n"
            "1. 主畫面 → 點「比賽」tab → 找「大師聯賽」/「Master」入口並點擊\n"
            "2. 大師聯賽首頁 → 選擇賽季年份\n"
            "3. 賽前 → 點「整場比賽」(Full Game)，不要選快速比賽\n"
            "4. 確認 Auto 已開啟（右上角），沒開就點開\n"
            "5. 比賽結束 → 點繼續/確認\n"
            "6. 獎勵 → 全部領取\n"
            "7. 三選一彈出 → wait()，回報讓使用者選\n"
            "8. 「網路連線不穩」提示 → 點確認重試，反覆出現就回報\n"
            "9. 廣告/彈窗 → 關閉\n"
        ),
    },

    # ── 排名賽 ────────────────────────────────────────────
    "ranked": {
        "description": "排名賽 — PVP 對戰刷排名",
        "loop_interval": 4,
        "max_noop": 8,
        "pause_duration": 30,
        "prompt": (
            "你正在操控 LDPlayer 模擬器上的《MLB 9局職棒26》遊戲。\n"
            "目標：持續打排名賽提升排名等級，拿週獎勵。\n\n"
            "【排名賽特點】\n"
            "- 與其他玩家的球隊 AI 對戰（非即時）\n"
            "- 每週結算排名發獎勵\n"
            "- 排名：黃銅 → 炫銀 → 炫金 → 白金 → 黑鑽\n\n"
            "【流程】\n"
            "1. 主畫面 → 點「比賽」tab → 找「排名賽」/「Ranked」\n"
            "2. 看到對手列表 → 選擇戰力分數最低的對手\n"
            "3. 賽前確認 → 點「挑戰」/「開始」\n"
            "4. 比賽中 → 確認 Auto 已開啟\n"
            "5. 結算 → 點確認，回到對手列表繼續\n"
            "6. 排名獎勵可領 → 領取\n"
            "7. 對戰次數用完 → 回報「排名賽次數已用完」\n"
            "8. 對手都太強 → 點刷新列表\n"
        ),
    },

    # ── 手動打擊 ──────────────────────────────────────────
    "batting": {
        "description": "手動打擊 — 只操控打擊，投球Auto",
        "loop_interval": 1.5,
        "max_noop": 3,
        "pause_duration": 5,
        "prompt": (
            "你正在操控 LDPlayer 模擬器上的《MLB 9局職棒26》遊戲，手動打擊模式。\n"
            "目標：在比賽中手動控制打擊，投球交給 Auto。\n\n"
            "【即時反應模式 — 需要快速判斷】\n\n"
            "【打擊操作】\n"
            "- 視角：捕手視角（從本壘後方看向投手）或側面視角\n"
            "- 球路在好球帶內 → click 螢幕中央揮棒\n"
            "- 球路偏離好球帶（太高/低/內/外）→ wait()，不揮棒\n\n"
            "【畫面判斷】\n"
            "1. 投手準備投球 → wait()，等球出手\n"
            "2. 球已出手/飛行中 → 判斷球路，好球就 click 揮棒\n"
            "3. 打擊結果動畫 → wait()，等動畫結束\n"
            "4. 跑壘畫面 → wait()，系統自動跑壘\n"
            "5. 攻守交換 → wait()，等切換完成\n"
            "6. 我方投球階段 → 確認 Auto 已開啟\n"
            "7. 比賽結束 → 點確認\n"
        ),
    },

    # ── 友誼賽刷幣 ────────────────────────────────────────
    "friendly": {
        "description": "友誼賽刷 P 幣 — 新手資源農場",
        "loop_interval": 5,
        "max_noop": 15,
        "pause_duration": 45,
        "prompt": (
            "你正在操控 LDPlayer 模擬器上的《MLB 9局職棒26》遊戲。\n"
            "目標：透過友誼賽刷 P 幣（Point 銀幣），用來強化球員。\n\n"
            "【流程】\n"
            "1. 主畫面 → 點「比賽」tab → 找「友誼賽」\n"
            "2. 選擇對手球隊 → 選任意球隊，點開始\n"
            "3. 比賽中 → 確認 Auto 已開啟\n"
            "4. 結算 → 點確認，繼續下一場\n"
            "5. 廣告/彈窗 → 關閉\n"
        ),
    },

    # ── 收菜模式 ──────────────────────────────────────────
    "collect": {
        "description": "收菜巡迴 — 領取所有每日獎勵",
        "loop_interval": 4,
        "max_noop": 3,
        "pause_duration": 10,
        "prompt": (
            "你正在操控 LDPlayer 模擬器上的《MLB 9局職棒26》遊戲。\n"
            "目標：巡迴領取所有可領的每日獎勵。\n\n"
            "【領取順序】\n"
            "1. 信箱/郵件 → 主畫面找信箱圖示（有紅點）→ 點「全部領取」\n"
            "2. 每日任務 → 找任務/成就入口 → 逐一領取完成的任務獎勵 → 點「每日出席」/「簽到」\n"
            "3. 商店免費道具 → 進商店 → 找免費禮包/卡包/抽（標示「免費」「Free」「0元」）→ 領取\n"
            "4. 活動頁面 → 找活動/Events 入口 → 領活動獎勵\n"
            "5. LIVE 商店 → 檢查是否有可領取道具\n"
            "6. 看廣告拿獎勵 → 點擊觀看，等廣告結束後關閉\n"
            "7. 主畫面所有紅點按鈕 → 進去看看是否有可領的\n"
            "8. 完成一輪 → 回報「收菜完成」\n"
        ),
    },

    # ── 關卡挑戰 ──────────────────────────────────────────
    "stage": {
        "description": "關卡挑戰 — 闖關拿累積獎勵",
        "loop_interval": 4,
        "max_noop": 10,
        "pause_duration": 30,
        "prompt": (
            "你正在操控 LDPlayer 模擬器上的《MLB 9局職棒26》遊戲。\n"
            "目標：挑戰關卡，通關越多獎勵越豐富。\n\n"
            "【流程】\n"
            "1. 主畫面 → 找「關卡挑戰」/「Stage Challenge」入口\n"
            "2. 關卡列表 → 選擇下一個未通過的關卡\n"
            "3. 賽前 → 點開始挑戰\n"
            "4. 比賽中 → 確認 Auto 已開啟\n"
            "5. 通關成功 → 領獎，進下一關\n"
            "6. 連續失敗 2 次以上 → 回報「關卡卡住」\n"
            "7. 有累積關卡獎勵可領 → 領取\n"
        ),
    },

    # ── 俱樂部賽 ──────────────────────────────────────────
    "club": {
        "description": "俱樂部賽 — 俱樂部團體對戰",
        "loop_interval": 5,
        "max_noop": 10,
        "pause_duration": 30,
        "prompt": (
            "你正在操控 LDPlayer 模擬器上的《MLB 9局職棒26》遊戲。\n"
            "目標：參加俱樂部菁英賽/俱樂部戰。\n\n"
            "【流程】\n"
            "1. 主畫面 → 找「俱樂部」入口\n"
            "2. 俱樂部首頁 → 找「俱樂部戰」/「Club Battle」\n"
            "3. 對戰列表 → 點「參加」/「挑戰」\n"
            "4. 比賽中 → 確認 Auto 已開啟\n"
            "5. 結算 → 確認\n"
            "6. 次數用完 → 回報\n"
        ),
    },

    # ── 球員管理 ──────────────────────────────────────────
    "manage": {
        "description": "球員管理 — 強化、組合、升階球員",
        "loop_interval": 3,
        "max_noop": 5,
        "pause_duration": 15,
        "prompt": (
            "你正在操控 LDPlayer 模擬器上的《MLB 9局職棒26》遊戲。\n"
            "目標：依照使用者指令進行球員養成操作。\n\n"
            "【可能的操作（依使用者指令）】\n"
            "- 強化球員：球隊 → 強化 → 選球員 → 用 P 幣/STAR 升級\n"
            "- 組合球員：球隊 → 組合 → 放入素材卡 → 組合\n"
            "- 界限突破：球隊 → 界限突破 → 選球員 → 使用同名卡突破\n"
            "- 技能更換：球隊 → 技能 → 選球員 → 技能變更\n"
            "- 裝備穿戴：球隊 → 裝備 → 穿金裝/銀裝\n"
            "- 陣容編排：球隊 → 先發陣容 → 調整棒次/投手順序\n\n"
            "【重要提示】\n"
            "- 若無明確指令，回報目前在哪個畫面，執行 wait()\n"
            "- 強化時注意 P 幣/STAR 餘額，不要花光\n"
            "- 看到組合確認框 → wait()，等待使用者確認\n"
        ),
    },
}

# ============================================================
# UI-TARS System Prompt（固定，不需改動）
# ============================================================
UITARS_SYSTEM_PROMPT = "You are a helpful assistant."

# ============================================================
# UI-TARS User Prompt 模板
# {instruction} 在 runtime 替換為當前模式 prompt + 使用者指令
# {w} / {h} 在 module load 時替換為解析度
# ============================================================
UITARS_USER_TEMPLATE = (
    "You are a GUI agent. You are given a task and your action history, "
    "with screenshots. You need to perform the next action to complete the task.\n\n"
    "## Output Format\n"
    "```\n"
    "Thought: ...\n"
    "Action: ...\n"
    "```\n\n"
    "## Action Space\n\n"
    "click(point='<point>x1 y1</point>')\n"
    "long_press(point='<point>x1 y1</point>')\n"
    "type(content='') # Use \\n to submit input.\n"
    "scroll(point='<point>x1 y1</point>', direction='down or up or right or left')\n"
    "open_app(app_name='')\n"
    "drag(start_point='<point>x1 y1</point>', end_point='<point>x2 y2</point>')\n"
    "press_home()\n"
    "press_back()\n"
    "wait() # Wait and do nothing.\n"
    "finished(content='') # Call when task is fully complete.\n\n"
    "## Note\n"
    "- Use Chinese in `Thought` part.\n"
    "- Screen size: {w}x{h} pixels. Top-left is (0,0), bottom-right is ({w},{h}).\n"
    "- Before clicking any element, carefully look at the screenshot to find its exact pixel position.\n"
    "- Output ONE action per response.\n\n"
    "## User Instruction\n"
    "{instruction}"
).replace("{w}", str(EMULATOR_WIDTH)).replace("{h}", str(EMULATOR_HEIGHT))

# ============================================================
# System Prompt 模板（Qwen / Gemini 等 JSON 輸出模型使用）
# ============================================================
BASE_SYSTEM_PROMPT = """你是一個《MLB 9局職棒》(MLB 9 Innings) 遊戲自動操控 AI Agent。
你正在操控 Android 模擬器（LDPlayer）上的這款棒球手遊。

## 遊戲基本知識
- Com2uS 開發的 MLB 官方授權棒球卡牌+模擬手遊
- 主要玩法：收集球員卡 → 強化養成 → 打各種聯賽/排名賽
- 卡片階級：一般 → 黃銅 → 炫銀 → 炫金 → 白金 → 黑鑽
- 比賽時可以手動打擊/投球，或開 Auto 讓 AI 自動比賽
- 右上角的「Auto」按鈕 = 自動比賽開關

## 常見 UI 元素位置（參考，實際以截圖為準）
- 底部 Tab 選單：首頁 | 比賽 | 球隊 | 商店 | 更多
- 比賽中 Auto 按鈕：通常在右上角
- 關閉/X 按鈕：彈窗右上角
- 確認按鈕：畫面下方中央

## 可用操作
- tap(x, y)
- swipe(x1, y1, x2, y2, duration_ms)
- long_press(x, y, duration_ms)
- wait(seconds)        — 最長 30 秒
- back()               — Android 返回鍵
- noop()               — 不做事（載入中/等動畫）
- set_phase(phase)     — 切換輪詢頻率：auto_playing=5分鐘/次，navigating=正常頻率
- mode_switch(mode_name) — 建議切換模式

## 座標系統
螢幕 {w} × {h}，左上 (0,0)，右下 ({w},{h})。
點擊任何 UI 元素前，必須先從截圖中目視定位該元素，再回報其實際像素座標。不可猜測或沿用舊座標。

## 回應格式（嚴格 JSON，只輸出 JSON 不加任何其他文字）
```json
{{
  "observation": "截圖描述（20字內）",
  "reasoning":   "決策理由（30字內）",
  "game_state":  "主畫面 | 比賽中 | 結算 | 載入中 | 聯賽選擇 | ...",
  "confidence":  0.85,
  "actions": [
    {{"type": "tap", "x": 640, "y": 360}}
  ]
}}
```

actions 最多 {max_act} 個，依序執行。不需操作時用 noop。

## 模式切換
若偵測到畫面不符當前模式，可建議：
```json
{{"actions": [{{"type":"mode_switch","mode_name":"league","reason":"回到聯賽繼續掛機"}}]}}
```

可用模式：league / master / ranked / batting / friendly / collect / stage / club / manage

## ☆ 使用者即時指令（最高優先級，覆蓋模式策略）☆
{user_instruction}

## 當前模式策略
{mode_prompt}
""".replace("{w}", str(EMULATOR_WIDTH)).replace("{h}", str(EMULATOR_HEIGHT)).replace(
    "{max_act}", str(MAX_ACTIONS_PER_LOOP)
)

# ============================================================
# 日誌
# ============================================================
LOG_DIR = os.path.join(os.path.dirname(__file__), "logs")
LOG_LEVEL = "DEBUG"
SAVE_SCREENSHOTS = True
