import base64, json, logging, re
from . import config

log = logging.getLogger("kss.translate")
_client = None
NAMES = {"ko": "Korean", "en": "English", "zh": "Simplified Chinese"}


def _get():
    global _client
    if _client is None and config.ANTHROPIC_API_KEY:
        import anthropic
        _client = anthropic.Anthropic(api_key=config.ANTHROPIC_API_KEY)
    return _client


def translate(text: str, src: str, tgt: str):
    """실패하거나 키가 없으면 None (그 경우 화면은 원문을 보여준다)."""
    text = (text or "").strip()
    if not text:
        return ""
    if src == tgt:
        return text
    c = _get()
    if not c:
        return None
    try:
        r = c.messages.create(
            model=config.TRANSLATE_MODEL, max_tokens=1500,
            system=("You translate short messages for a B2B server-hardware trading site. "
                    f"Translate the user's text into {NAMES[tgt]}. Keep part numbers, model names, numbers, "
                    "units and prices exactly as written. Output only the translation."),
            messages=[{"role": "user", "content": text}])
        return r.content[0].text.strip()
    except Exception as e:  # 네트워크·키 오류 등
        log.warning("translate failed: %s", e)
        return None


def spec_from_photo(data: bytes, media_type: str, category: str, fields: list):
    """사진 속 라벨을 읽어 스펙 초안(JSON dict)을 돌려준다. 실패하면 None."""
    c = _get()
    if not c:
        return None
    keys = ", ".join(f"{k} ({en})" for k, _ko, en, _zh in fields)
    try:
        r = c.messages.create(
            model=config.VISION_MODEL, max_tokens=600,
            messages=[{"role": "user", "content": [
                {"type": "image", "source": {"type": "base64", "media_type": media_type, "data": base64.b64encode(data).decode()}},
                {"type": "text", "text": (f"This is a photo of a used {category} part/server. Read the labels and fill these fields: {keys}. "
                                          "Reply with one JSON object only, using exactly those keys. Use an empty string for anything you cannot read. Do not guess.")}]}])
        m = re.search(r"\{.*\}", r.content[0].text, re.S)
        return json.loads(m.group(0)) if m else None
    except Exception as e:
        log.warning("vision failed: %s", e)
        return None
