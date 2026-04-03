# gemini_agent.py - VLM Agent（支援本地 VLM 或 Gemini，自動偵測 UI-TARS）
import json
import re
import base64
import time
from typing import Optional
from logger_setup import setup_logger
from config import (
    GEMINI_API_KEY, GEMINI_MODEL,
    LOCAL_VLM_URL, LOCAL_VLM_MODEL,
    BASE_SYSTEM_PROMPT, MAX_HISTORY_LENGTH,
    UITARS_SYSTEM_PROMPT, UITARS_USER_TEMPLATE,
)

logger = setup_logger("vlm_agent")

# 依設定選擇後端
if LOCAL_VLM_URL:
    from openai import OpenAI as _OpenAI
    logger.info(f"🖥️ 使用本地 VLM: {LOCAL_VLM_URL}  model={LOCAL_VLM_MODEL}")
else:
    from google import genai as _genai
    from google.genai import types as _types
    logger.info(f"☁️ 使用 Gemini: {GEMINI_MODEL}")


class GeminiAgent:
    """分析截圖並決策（Gemini、Qwen 等 JSON 模型，或 UI-TARS 原生格式）"""

    def __init__(self):
        if LOCAL_VLM_URL:
            self.client = _OpenAI(base_url=LOCAL_VLM_URL, api_key="dummy")
            self._backend = "local"
        else:
            self.client = _genai.Client(api_key=GEMINI_API_KEY)
            self._backend = "gemini"

        # 偵測是否為 UI-TARS 模型
        self._is_uitars = "UI-TARS" in LOCAL_VLM_MODEL.upper()
        if self._is_uitars:
            logger.info("🎯 偵測到 UI-TARS 模型，使用原生 Thought+Action 格式")

        self.history: list[dict] = []

    def analyze(
        self,
        image_base64: str,
        mode_prompt: str,
        user_instruction: str,
    ) -> Optional[dict]:
        history_text = self._build_history_summary()

        # ── UI-TARS 路徑 ──────────────────────────────────
        if self._backend == "local" and self._is_uitars:
            instruction = mode_prompt
            if user_instruction:
                instruction += f"\n\n【使用者即時指令（最高優先）】\n{user_instruction}"
            if history_text:
                instruction += f"\n\n【最近操作紀錄】\n{history_text}"
            return self._call_uitars(image_base64, instruction)

        # ── 原始 JSON 路徑（Qwen / Gemini 等）────────────
        system = BASE_SYSTEM_PROMPT.replace(
            "{user_instruction}", user_instruction
        ).replace(
            "{mode_prompt}", mode_prompt
        )
        prompt_text = "這是目前的遊戲畫面截圖。分析並決定操作。\n"
        if history_text:
            prompt_text += f"\n最近操作:\n{history_text}\n"
        prompt_text += "\n回傳 JSON。"

        if self._backend == "local":
            return self._call_local(image_base64, system, prompt_text)
        else:
            return self._call_gemini(image_base64, system, prompt_text)

    # ══════════════════════════════════════════════════════
    # UI-TARS 專用方法
    # ══════════════════════════════════════════════════════

    def _call_uitars(self, image_base64: str, instruction: str) -> Optional[dict]:
        """呼叫 UI-TARS，使用 Thought+Action 原生格式"""
        user_content = UITARS_USER_TEMPLATE.replace("{instruction}", instruction)
        try:
            response = self.client.chat.completions.create(
                model=LOCAL_VLM_MODEL,
                messages=[
                    {"role": "system", "content": UITARS_SYSTEM_PROMPT},
                    {"role": "user", "content": [
                        {"type": "text", "text": user_content},
                        {"type": "image_url",
                         "image_url": {"url": f"data:image/jpeg;base64,{image_base64}"}},
                    ]},
                ],
                temperature=0.0,
                max_tokens=1024,
                frequency_penalty=1.0,
            )
            raw = response.choices[0].message.content
            logger.debug(f"UI-TARS 回應:\n{raw}")
            return self._handle_uitars_result(raw)
        except Exception as e:
            logger.error(f"UI-TARS 錯誤: {e}")
            return None

    def _handle_uitars_result(self, raw: str) -> Optional[dict]:
        """解析 UI-TARS 的 Thought+Action 文字輸出，轉為內部格式"""
        thought_m = re.search(r"Thought:\s*(.+?)(?=\nAction:|\Z)", raw, re.DOTALL)
        action_m  = re.search(r"Action:\s*(.+)",                    raw, re.DOTALL)

        thought    = thought_m.group(1).strip() if thought_m else ""
        action_str = action_m.group(1).strip().split("\n")[0] if action_m else ""

        if not action_str:
            logger.warning(f"UI-TARS 無法解析 Action，原始回應:\n{raw[:300]}")
            return None

        action      = self._uitars_to_internal(action_str)
        observation = thought[:60] if thought else action_str[:60]

        result = {
            "observation": observation,
            "reasoning":   thought,
            "game_state":  "未知",
            "confidence":  0.9,
            "actions":     [action],
        }
        self._add_history(result)
        logger.info(f"🔍 {observation} | 🧠 {thought[:50]} | 📍 未知 | 🎯 0.9")
        return result

    def _uitars_to_internal(self, action_str: str) -> dict:
        """將 UI-TARS action 字串轉為內部 action dict"""
        m = re.match(r"(\w+)\(", action_str)
        if not m:
            return {"type": "noop"}
        name = m.group(1)

        def extract_point(param: str):
            """從 action_str 提取座標，支援兩種格式"""
            # <point>x y</point>
            pm = re.search(rf"{param}='<point>(\d+)\s+(\d+)</point>'", action_str)
            if pm:
                return int(pm.group(1)), int(pm.group(2))
            # (x,y) 含或不含 box tokens
            pm = re.search(rf"{param}='[^']*\((\d+),\s*(\d+)\)[^']*'", action_str)
            if pm:
                return int(pm.group(1)), int(pm.group(2))
            # fallback: 第一個 (x,y)
            pm = re.search(r"\((\d+),\s*(\d+)\)", action_str)
            if pm:
                return int(pm.group(1)), int(pm.group(2))
            return None, None

        if name == "click":
            x, y = extract_point("point")
            if x is not None:
                return {"type": "tap", "x": x, "y": y}

        elif name == "long_press":
            x, y = extract_point("point")
            if x is not None:
                return {"type": "long_press", "x": x, "y": y, "duration_ms": 1000}

        elif name == "scroll":
            x, y = extract_point("point")
            dm = re.search(r"direction='(\w+)'", action_str)
            direction = dm.group(1) if dm else "down"
            delta = 400
            if x is not None:
                # direction='down' → 手指往上滑（顯示更下方的內容）
                if direction == "down":
                    return {"type": "swipe", "x1": x, "y1": y + delta, "x2": x, "y2": y - delta, "duration_ms": 600}
                elif direction == "up":
                    return {"type": "swipe", "x1": x, "y1": y - delta, "x2": x, "y2": y + delta, "duration_ms": 600}
                elif direction == "left":
                    return {"type": "swipe", "x1": x + delta, "y1": y, "x2": x - delta, "y2": y, "duration_ms": 600}
                else:  # right
                    return {"type": "swipe", "x1": x - delta, "y1": y, "x2": x + delta, "y2": y, "duration_ms": 600}

        elif name == "drag":
            x1, y1 = extract_point("start_point")
            x2, y2 = extract_point("end_point")
            if x1 is not None and x2 is not None:
                return {"type": "swipe", "x1": x1, "y1": y1, "x2": x2, "y2": y2, "duration_ms": 600}

        elif name == "press_home":
            return {"type": "home"}

        elif name == "press_back":
            return {"type": "back"}

        elif name == "wait":
            return {"type": "wait", "seconds": 5}

        elif name in ("finished", "call_user"):
            return {"type": "noop"}

        elif name == "type":
            cm = re.search(r"content='((?:[^'\\]|\\.)*)'", action_str)
            text = cm.group(1).replace("\\'", "'").replace('\\"', '"').replace("\\n", "\n") if cm else ""
            return {"type": "type", "text": text}

        elif name == "open_app":
            am = re.search(r"app_name='(.*?)'", action_str)
            app = am.group(1) if am else ""
            return {"type": "open_app", "app_name": app}

        logger.warning(f"UI-TARS 未知 action: {action_str}")
        return {"type": "noop"}

    # ══════════════════════════════════════════════════════
    # 本地 VLM（JSON 格式，Qwen 等）
    # ══════════════════════════════════════════════════════

    def _call_local(self, image_base64: str, system: str, prompt_text: str) -> Optional[dict]:
        try:
            response = self.client.chat.completions.create(
                model=LOCAL_VLM_MODEL,
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": [
                        {"type": "image_url",
                         "image_url": {"url": f"data:image/jpeg;base64,{image_base64}"}},
                        {"type": "text", "text": prompt_text},
                    ]},
                ],
                temperature=0.15,
                max_tokens=1024,
            )
            raw = response.choices[0].message.content
            logger.debug(f"VLM 回應:\n{raw}")
            return self._handle_result(raw)
        except Exception as e:
            logger.error(f"本地 VLM 錯誤: {e}")
            return None

    # ══════════════════════════════════════════════════════
    # Gemini
    # ══════════════════════════════════════════════════════

    def _call_gemini(self, image_base64: str, system: str, prompt_text: str) -> Optional[dict]:
        image_bytes = base64.standard_b64decode(image_base64)
        user_parts = [
            _types.Part.from_bytes(data=image_bytes, mime_type="image/jpeg"),
            _types.Part.from_text(text=prompt_text),
        ]
        try:
            response = self.client.models.generate_content(
                model=GEMINI_MODEL,
                contents=[_types.Content(role="user", parts=user_parts)],
                config=_types.GenerateContentConfig(
                    system_instruction=system,
                    temperature=0.15,
                    max_output_tokens=1024,
                ),
            )
            raw = response.text
            logger.debug(f"Gemini 回應:\n{raw}")
            return self._handle_result(raw)
        except Exception as e:
            err_str = str(e)
            logger.error(f"Gemini API 錯誤: {e}")
            if "429" in err_str or "RESOURCE_EXHAUSTED" in err_str:
                m = re.search(r"retryDelay['\"]:\s*['\"](\d+)s", err_str)
                wait_sec = int(m.group(1)) if m else 60
                logger.warning(f"⏳ 配額限制，等待 {wait_sec}s 後繼續...")
                time.sleep(wait_sec)
            return None

    # ══════════════════════════════════════════════════════
    # JSON 共用（Qwen / Gemini）
    # ══════════════════════════════════════════════════════

    def _handle_result(self, raw: str) -> Optional[dict]:
        result = self._parse_json(raw)
        if result:
            self._add_history(result)
            obs      = result.get("observation", "")
            reasoning = result.get("reasoning", "")
            state    = result.get("game_state", "")
            conf     = result.get("confidence", "?")
            logger.info(f"🔍 {obs} | 🧠 {reasoning} | 📍 {state} | 🎯 {conf}")
        return result

    def _parse_json(self, raw: str) -> Optional[dict]:
        """嘗試多種方式解析 JSON（含修復常見 VLM 輸出錯誤）"""
        candidates = []

        m = re.search(r"```(?:json)?\s*\n?(.*?)\n?```", raw, re.DOTALL)
        if m:
            candidates.append(m.group(1))

        first = raw.find("{")
        last  = raw.rfind("}")
        if first != -1 and last > first:
            candidates.append(raw[first : last + 1])

        candidates.append(raw)

        for candidate in candidates:
            text = candidate.strip()
            text = re.sub(r'"(x|y|x1|y1|x2|y2|duration_ms|seconds)"\s*:\s*"(\d+)"',
                          r'"\1": \2', text)
            text = re.sub(r"\}\s*\}\s*\n(\s*\])", r"}\n\1}", text)
            text = re.sub(r"\}\}(\s*\n\s*[\],])", r"}\1", text)
            stripped = text.rstrip()
            if stripped.endswith("]") and stripped.count("{") > stripped.count("}"):
                text = stripped + "\n}"
            try:
                return json.loads(text)
            except json.JSONDecodeError:
                pass

        logger.error(f"JSON 解析失敗:\n{raw[:300]}")
        return None

    # ══════════════════════════════════════════════════════
    # 歷史管理
    # ══════════════════════════════════════════════════════

    def _build_history_summary(self) -> str:
        if not self.history:
            return ""
        lines = []
        for i, h in enumerate(self.history[-5:], 1):
            acts = ", ".join(self._act_str(a) for a in h.get("actions", []))
            lines.append(f"  {i}. [{h.get('game_state','')}] {h.get('observation','')} → {acts}")
        return "\n".join(lines)

    def _act_str(self, a: dict) -> str:
        t = a.get("type", "?")
        if t == "tap":
            return f"tap({a.get('x')},{a.get('y')})"
        if t == "swipe":
            return f"swipe({a.get('x1')},{a.get('y1')}→{a.get('x2')},{a.get('y2')})"
        if t == "wait":
            return f"wait({a.get('seconds',1)}s)"
        if t == "mode_switch":
            return f"mode_switch→{a.get('mode_name')}"
        if t == "long_press":
            return f"long_press({a.get('x')},{a.get('y')})"
        if t == "type":
            return f"type({repr(a.get('text',''))[:20]})"
        if t == "open_app":
            return f"open_app({a.get('app_name','')})"
        if t == "home":
            return "press_home"
        if t == "back":
            return "press_back"
        return t

    def _add_history(self, result: dict):
        self.history.append({
            "observation": result.get("observation", ""),
            "game_state":  result.get("game_state", ""),
            "actions":     result.get("actions", []),
        })
        if len(self.history) > MAX_HISTORY_LENGTH:
            self.history = self.history[-MAX_HISTORY_LENGTH:]
