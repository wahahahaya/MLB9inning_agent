# MLB 9局職棒26 遊戲自動化 Agent

基於視覺語言模型（VLM）的《MLB 9局職棒26》Android 遊戲自動操控工具。透過 ADB 控制 LDPlayer 模擬器，搭配本地或雲端 VLM 分析截圖並執行遊戲操作。

---

## 專案架構

```
files/
├── agent_loop.py       # 主控迴圈，處理截圖→分析→執行的循環
├── gemini_agent.py     # VLM 分析模組（支援 UI-TARS / Qwen / Gemini）
├── action_executor.py  # 將 AI 動作轉為 ADB 指令
├── adb_controller.py   # ADB 連線與操控
├── screen_capture.py   # 截圖與圖片處理
├── mode_manager.py     # 遊戲模式與階段管理
├── console.py          # 即時指令控制台
├── config.py           # 所有設定集中管理
└── logger_setup.py     # 日誌設定
```

---

## 支援模型

| 模型類型 | 說明 |
|----------|------|
| **UI-TARS-1.5-7B**（推薦） | ByteDance 專為 GUI Agent 設計，輸出 Thought+Action 格式 |
| **Qwen2.5-VL** | 阿里巴巴 GUI 座標定位能力強，JSON 格式輸出 |
| **Gemini 2.5 Flash** | 雲端 API，免本地 GPU |

---

## 環境需求

- Python 3.10+
- LDPlayer 9（模擬器）
- ADB（含於 LDPlayer 安裝目錄）
- NVIDIA GPU（本地推理用）或 Gemini API Key（雲端用）

### 安裝依賴

```bash
pip install openai pillow google-genai
```

---

## 快速開始

### 1. 設定 `config.py`

```python
# 使用本地 VLM（UI-TARS，推薦）
LOCAL_VLM_URL   = "http://localhost:8335/v1"
LOCAL_VLM_MODEL = "ByteDance-Seed/UI-TARS-1.5-7B"

# 或使用 Gemini 雲端 API（留空 LOCAL_VLM_URL）
LOCAL_VLM_URL   = ""
GEMINI_API_KEY  = "你的 API Key"
```

### 2. 啟動 LDPlayer 並安裝遊戲

確認 LDPlayer 可透過 ADB 連線：

```bash
adb connect 127.0.0.1:5555
adb devices
```

### 3. 啟動 Agent

```bash
cd files
python agent_loop.py
```

### 4. 即時指令

Agent 啟動後可在終端機輸入指令：

| 指令 | 說明 |
|------|------|
| `help` | 顯示所有指令 |
| `mode league` | 切換至聯賽掛機模式 |
| `mode collect` | 切換至收菜模式 |
| `do <指令>` | 發送即時操作指令給 AI |
| `pause` / `resume` | 暫停 / 繼續 |
| `quit` | 結束 Agent |

---

## 在超級電腦執行 LLM（vLLM + Docker）

### 伺服器端：啟動 vLLM API Server

在超級電腦上執行以下指令，以 Docker 啟動 OpenAI-compatible 的推理服務：

```bash
#!/bin/bash
export HF_TOKEN="你的 HuggingFace API Token"
export DOCKER_IMAGE="vllm/vllm-openai:latest"
export HOST_PORT=8335
export MEM_FRACTION=0.5
export MODEL_HANDLE="nvidia/Gemma-4-31B-IT-NVFP4"
# 或換成 UI-TARS：
# export MODEL_HANDLE="ByteDance-Seed/UI-TARS-1.5-7B"

docker run \
  --rm -it \
  --gpus all \
  --ipc=host \
  --network host \
  --entrypoint /bin/bash \
  -e HF_TOKEN=$HF_TOKEN \
  -e MODEL_HANDLE=$MODEL_HANDLE \
  -v $HOME/.cache/huggingface:/root/.cache/huggingface \
  $DOCKER_IMAGE \
  -c "
apt-get update && apt-get install -y git
pip install --upgrade git+https://github.com/huggingface/transformers.git
echo 'Starting vLLM API server...'
python3 -m vllm.entrypoints.openai.api_server \$MODEL_HANDLE \
  --port $HOST_PORT \
  --trust-remote-code \
  --max-model-len 4096 \
  --max-num-seqs 1 \
  --gpu-memory-utilization $MEM_FRACTION \
  --enforce-eager \
  --quantization modelopt
"
```

### 本地端：透過 SSH Tunnel 連線

伺服器啟動後，在本機開啟 SSH Tunnel 將遠端埠口映射到本地：

```bash
ssh -L 8335:localhost:8335 USERNAME@IP_ADDRESS
```

> 將 `USERNAME` 和 `IP_ADDRESS` 替換為你的超級電腦帳號與 IP。
> Tunnel 建立後，本地的 `http://localhost:8335/v1` 即可連到超級電腦上的 vLLM 服務。

### 確認服務正常

```bash
curl http://localhost:8335/v1/models
```

---

## 支援的遊戲模式

| 模式 | 指令 | 說明 |
|------|------|------|
| `league` | `mode league` | 聯賽自動掛機（**已測試**） |
| `master` | `mode master` | 大師聯賽掛機 |
| `ranked` | `mode ranked` | 排名賽刷排名 |
| `batting` | `mode batting` | 手動打擊模式 |
| `friendly` | `mode friendly` | 友誼賽刷 P 幣 |
| `collect` | `mode collect` | 收菜巡迴（領每日獎勵） |
| `stage` | `mode stage` | 關卡挑戰 |
| `club` | `mode club` | 俱樂部賽 |
| `manage` | `mode manage` | 球員管理 |

---

## 已知限制（Limitations）

- **點擊準確率不穩定**：即使使用 UI-TARS 等 GUI 專用模型，仍會以極高頻率點錯 UI 元素位置，導致操作失敗或誤觸其他按鈕。VLM 的空間座標定位能力尚未達到可靠的自動化水準。
- **模型回應延遲**：每次截圖送至 VLM 分析需數秒，加上輪詢間隔，整體操作頻率較低。

---

## 待辦事項（TODO）

- [ ] **其他模式測試**：目前僅有聯賽模式（`league`）經過實際測試，其餘模式（大師聯賽、排名賽、收菜等）尚未驗證，可能存在未知問題
- [ ] **降低 API 請求頻率**：目前截圖與 VLM 請求頻率偏高，在 `auto_playing` 階段應進一步減少不必要的呼叫以節省資源
- [ ] **改善座標定位準確度**：研究更可靠的 UI 元素定位方式（如模板比對、uiautomator dump）以補足 VLM 定位不穩的問題
- [ ] **多輪對話歷史**：實作 UI-TARS 原生的多輪截圖對話格式，提升決策連貫性

---

## 免責聲明

> **本工具僅供個人學習與技術研究使用。**
>
> 使用本 Agent 自動操控遊戲可能違反《MLB 9局職棒26》的使用者條款（Terms of Service）。因使用本工具所造成的任何遊戲帳號損失、封禁、資料遺失或其他任何遊戲內損失，**與本專案作者無關，作者不承擔任何責任**。使用者應自行評估風險並承擔所有後果。
