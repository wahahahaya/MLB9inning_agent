# MLB 9 Innings 26 Game Automation Agent

A vision-language model (VLM) powered automation tool for *MLB 9 Innings 26* on Android. It controls an LDPlayer emulator via ADB, using a local or cloud-based VLM to analyze screenshots and execute in-game actions.

---

## Project Structure

```
files/
├── agent_loop.py       # Main loop: screenshot → analyze → execute
├── gemini_agent.py     # VLM analysis module (UI-TARS / Qwen / Gemini)
├── action_executor.py  # Translates AI actions into ADB commands
├── adb_controller.py   # ADB connection and control
├── screen_capture.py   # Screenshot capture and image processing
├── mode_manager.py     # Game mode and phase management
├── console.py          # Real-time command console
├── config.py           # Centralized configuration
└── logger_setup.py     # Logging setup
```

---

## Supported Models

| Model | Notes |
|-------|-------|
| **UI-TARS-1.5-7B** (recommended) | ByteDance GUI agent model; outputs Thought + Action format |
| **Qwen2.5-VL** | Strong GUI coordinate localization; JSON output format |
| **Gemini 2.5 Flash** | Cloud API; no local GPU required |

---

## Requirements

- Python 3.10+
- LDPlayer 9 (emulator)
- ADB (bundled with LDPlayer installation)
- NVIDIA GPU (for local inference) **or** a Gemini API key (for cloud)

### Install Dependencies

```bash
pip install openai pillow google-genai
```

---

## Quick Start

### 1. Configure `config.py`

```python
# Local VLM (UI-TARS, recommended)
LOCAL_VLM_URL   = "http://localhost:8335/v1"
LOCAL_VLM_MODEL = "ByteDance-Seed/UI-TARS-1.5-7B"

# Or use Gemini cloud API (leave LOCAL_VLM_URL empty)
LOCAL_VLM_URL  = ""
GEMINI_API_KEY = "your-api-key"
```

### 2. Start LDPlayer and Install the Game

Verify ADB connectivity:

```bash
adb connect 127.0.0.1:5555
adb devices
```

### 3. Run the Agent

```bash
cd files
python agent_loop.py
```

### 4. Real-Time Commands

Once the agent is running, type commands in the terminal:

| Command | Description |
|---------|-------------|
| `help` | Show all available commands |
| `mode league` | Switch to League farming mode |
| `mode collect` | Switch to daily reward collection mode |
| `do <instruction>` | Send an ad-hoc instruction to the AI |
| `pause` / `resume` | Pause / resume the agent |
| `quit` | Stop the agent |

---

## Running the LLM on a Supercomputer (vLLM + Docker)

### Server Side: Start the vLLM API Server

Run the following script on the supercomputer to launch an OpenAI-compatible inference service via Docker:

```bash
#!/bin/bash
export HF_TOKEN="your-huggingface-api-token"
export DOCKER_IMAGE="vllm/vllm-openai:latest"
export HOST_PORT=8335
export MEM_FRACTION=0.5
export MODEL_HANDLE="nvidia/Gemma-4-31B-IT-NVFP4"
# To use UI-TARS instead:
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

### Client Side: Forward the Port via SSH Tunnel

Once the server is running, open an SSH tunnel on your local machine to forward the remote port:

```bash
ssh -L 8335:localhost:8335 USERNAME@IP_ADDRESS
```

> Replace `USERNAME` and `IP_ADDRESS` with your supercomputer credentials.
> After the tunnel is established, `http://localhost:8335/v1` on your local machine will route to the vLLM service on the supercomputer.

### Verify the Service

```bash
curl http://localhost:8335/v1/models
```

---

## Supported Game Modes

| Mode | Command | Description |
|------|---------|-------------|
| `league` | `mode league` | League auto-farming (**tested**) |
| `master` | `mode master` | Master League farming |
| `ranked` | `mode ranked` | Ranked match grinding |
| `batting` | `mode batting` | Manual batting mode |
| `friendly` | `mode friendly` | Friendly match coin farming |
| `collect` | `mode collect` | Daily reward collection sweep |
| `stage` | `mode stage` | Stage Challenge |
| `club` | `mode club` | Club Battle |
| `manage` | `mode manage` | Player management |

---

## Known Limitations

- **Unreliable click accuracy**: Even with GUI-specialized models like UI-TARS, the agent frequently taps the wrong UI element. VLM-based spatial coordinate localization is not yet accurate enough for fully reliable automation.
- **High API request rate**: Each loop captures a screenshot and sends it to the VLM for analysis, which adds up quickly and may put pressure on the inference server or cloud API quota.

---

## TODO

- [ ] **Test remaining modes**: Only the `league` mode has been verified in practice. All other modes (Master League, Ranked, Collect, etc.) are untested and may have unknown issues.
- [ ] **Reduce API request frequency**: The current polling rate is too high, especially during the `auto_playing` phase. Unnecessary VLM calls should be minimized to conserve resources.
- [ ] **Improve click accuracy**: Explore more reliable UI element localization methods (e.g., template matching with OpenCV, `uiautomator dump`) to compensate for VLM spatial uncertainty.
- [ ] **Multi-turn conversation history**: Implement the native UI-TARS multi-turn screenshot dialogue format to improve decision coherence across steps.

---

## Disclaimer

> **This tool is intended for personal learning and technical research only.**
>
> Using this agent to automate gameplay may violate the Terms of Service of *MLB 9 Innings 26*. The author takes **no responsibility** for any in-game losses, account bans, data loss, or any other consequences arising from the use of this tool. Users assume all risks and are solely responsible for any outcomes.
