import base64, json, logging, re, time
import httpx
from . import config

log = logging.getLogger("kss.translate")
NAMES = {"ko": "Korean", "en": "English", "zh": "Simplified Chinese"}
URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"


def _call(parts, system=None):
    body = {"contents": [{"role": "user", "parts": parts}], "generationConfig": {"temperature": 0.2}}
    if system:
        body["systemInstruction"] = {"parts": [{"text": system}]}
    # 503(과부하)·429 는 일시적이므로 재시도하고, 계속 실패하면 대체 모델로 한 번 더 시도
    last = None
    for model in (config.GEMINI_MODEL, config.GEMINI_MODEL, "gemini-2.5-flash", "gemini-2.5-flash"):
        try:
            r = httpx.post(URL.format(model=model), headers={"x-goog-api-key": config.GEMINI_API_KEY}, json=body, timeout=40)
            if r.status_code in (429, 500, 502, 503, 504):
                last = r
                time.sleep(2)
                continue
            r.raise_for_status()
            return "".join(p.get("text", "") for p in r.json()["candidates"][0]["content"]["parts"]).strip()
        except httpx.TransportError as e:
            last = e
            time.sleep(2)
    if isinstance(last, httpx.Response):
        last.raise_for_status()
    raise RuntimeError(f"gemini unavailable: {last}")


def translate(text: str, src: str, tgt: str):
    """실패하거나 키가 없으면 None (그 경우 화면은 원문을 보여준다)."""
    text = (text or "").strip()
    if not text:
        return ""
    if src == tgt:
        return text
    if not config.GEMINI_API_KEY:
        return None
    try:
        return _call([{"text": text}], system=(
            "You translate short messages for a B2B server-hardware trading site. "
            f"Translate the user's text into {NAMES[tgt]}. Keep part numbers, model names, numbers, "
            "units and prices exactly as written. Output only the translation."))
    except Exception as e:
        log.warning("translate failed: %s", e)
        return None


def spec_from_photo(data: bytes, media_type: str, category: str, fields: list):
    """사진 속 라벨을 읽어 스펙 초안(JSON dict)을 돌려준다. 실패하면 None."""
    if not config.GEMINI_API_KEY:
        return None
    keys = ", ".join(f"{k} ({en})" for k, _ko, en, _zh in fields)
    try:
        out = _call([
            {"inline_data": {"mime_type": media_type, "data": base64.b64encode(data).decode()}},
            {"text": (f"This is a photo of a used {category} part/server. Read the labels and fill these fields: {keys}. "
                      "Reply with one JSON object only, using exactly those keys. Use an empty string for anything you cannot read. Do not guess.")}])
        m = re.search(r"\{.*\}", out, re.S)
        return json.loads(m.group(0)) if m else None
    except Exception as e:
        log.warning("vision failed: %s", e)
        return None
