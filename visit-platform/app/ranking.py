"""서버 본체 목록 정렬: 브랜드별로 묶고, 브랜드 안에서는 최신 세대 먼저."""
import re

BRAND_ALIAS = {"hp": "HPE", "hpe": "HPE", "hp enterprise": "HPE", "dell": "Dell", "lenovo": "Lenovo", "ibm": "Lenovo",
               "supermicro": "Supermicro"}


def brand_of(p) -> str:
    b = (p.specs or {}).get("brand") or (p.title_ko.split() or [""])[0]
    return BRAND_ALIAS.get(b.strip().lower(), b.strip() or "기타")


def gen_of(p) -> int:
    """클수록 최신. 모델명으로 세대를 추정하고, 모르면 CPU로 추정한다."""
    s = p.specs or {}
    model = f"{s.get('model', '')} {p.title_ko}"
    cpu = s.get("cpu", "") or p.title_ko
    m = re.search(r"Gen\s?(\d+)", model, re.I)
    if m:
        return 10 + int(m.group(1))                    # HPE Gen9=19, Gen10=20, Gen11=21
    m = re.search(r"PowerEdge\s+[RT](\d)(\d)0", model)
    if m:
        return 16 + int(m.group(2))                    # R740(14G)=20, R730/R630/R430(13G)=19, R720(12G)=18
    if re.search(r"Precision", model):
        return 19
    if re.search(r"ThinkSystem|ThinkAgile", model):
        return 20
    m = re.search(r"x3[0-9]{3}\s*M(\d)", model, re.I)
    if m:
        return 14 + int(m.group(1))                    # x3650 M5 = 19
    m = re.search(r"\bX(\d{2})", model)
    if m:
        return 6 + int(m.group(1))                     # X11=17 ... X10=16 ... 최신 CPU 기준보다 낮게
    if re.search(r"Gold|Silver|Bronze|Platinum", cpu):
        return 20
    if re.search(r"E[357]-\d{4}\s*v4", cpu):
        return 19
    if re.search(r"E[357]-\d{4}\s*v3", cpu):
        return 18
    return 0


def sort_servers(items):
    for p in items:
        p._brand, p._gen = brand_of(p), gen_of(p)
    top = {}
    for p in items:
        top[p._brand] = max(top.get(p._brand, 0), p._gen)
    return sorted(items, key=lambda p: (-top[p._brand], p._brand, -p._gen, -(p.price or 0), p.title_ko))


# ---------- 서버 메모리: 삼성 · 하이닉스 · 마이크론 · 기타 ----------
MEM_BRANDS = ["삼성", "하이닉스", "마이크론", "기타"]
_MEM_ALIAS = {"삼성": "삼성", "samsung": "삼성", "하이닉스": "하이닉스", "sk하이닉스": "하이닉스", "hynix": "하이닉스",
              "sk hynix": "하이닉스", "skhynix": "하이닉스", "마이크론": "마이크론", "micron": "마이크론"}


def mem_brand_of(p) -> str:
    b = ((p.specs or {}).get("brand") or (p.title_ko.split() or [""])[0]).strip().lower()
    return _MEM_ALIAS.get(b, "기타")


def _first_int(s) -> int:
    m = re.search(r"\d+", str(s or ""))
    return int(m.group(0)) if m else 0


def sort_memory(items):
    """브랜드(삼성→하이닉스→마이크론→기타) 안에서 DDR 세대 높은 순 → 용량 큰 순 → 속도 빠른 순."""
    for p in items:
        s = p.specs or {}
        p._brand = mem_brand_of(p)
        p._key = (MEM_BRANDS.index(p._brand), -_first_int(s.get("gen")), -_first_int(s.get("size")),
                  -_first_int(s.get("speed")), p.title_ko)
    return sorted(items, key=lambda p: p._key)
