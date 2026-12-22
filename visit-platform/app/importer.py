"""판매 리스트 HTML(서버메모리·CPU·그래픽카드 통합본 / 서버본체 브랜드별)을 상품 목록으로 바꾼다.
매입가가 들어 있는 시세비교 파일은 형식이 달라 인식되지 않는다."""
import re, html

BRAND_EN = {"삼성": "Samsung", "하이닉스": "SK hynix", "마이크론": "Micron", "외산": "Other brands"}
BRAND_ZH = {"삼성": "三星", "하이닉스": "SK海力士", "마이크론": "美光", "외산": "其他品牌"}
WORDS_EN = {"방열": "heatsink", "킹스톤": "Kingston", "크루셜": "Crucial", "트랜센드": "Transcend"}
WORDS_ZH = {"방열": "散热片", "킹스톤": "Kingston", "크루셜": "Crucial", "트랜센드": "Transcend"}


def _txt(s):
    return html.unescape(re.sub(r"<[^>]+>", "", s)).strip()


def _num(s):
    d = re.sub(r"[^\d]", "", s or "")
    return int(d) if d else None


def _won(s):
    s = (s or "").strip()
    m = re.match(r"^([\d,]+)\s*만원$", s)
    if m:
        return int(m.group(1).replace(",", "")) * 10000
    return _num(s) if re.match(r"^[\d,]+$", s) else None


def _rep(s, table):
    for k, v in table.items():
        s = s.replace(k, v)
    return s


def _rows(block):
    for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", block, re.S):
        yield re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", tr, re.S)


def parse_list(src: str):
    out = []
    parts = re.split(r"<h2>(.*?)</h2>", src)
    for i in range(1, len(parts), 2):
        head, body = _txt(parts[i]), parts[i + 1]
        cat = "memory" if "메모리" in head else "cpu" if "CPU" in head else "gpu" if "그래픽" in head else None
        if not cat:
            continue
        group = ""
        for tds in _rows(body):
            if len(tds) == 1:
                group = _txt(tds[0])
                continue
            if len(tds) < 3 or "규격" in _txt(tds[0]):
                continue
            name, qty_s, price_s = _txt(tds[0]), _txt(tds[1]), _txt(tds[2])
            has_qty = _num(qty_s) is not None
            it = dict(category=cat, qty=_num(qty_s) if has_qty else 0, price=_won(price_s),
                      note="" if has_qty else "수량 문의", status="published")
            if cat == "memory":
                brand, gen = (group.split() + ["", ""])[:2]
                size = (re.match(r"(\d+G)", name) or [None, ""])[1]
                rest = name[len(size):]
                rank = (re.search(r"\b(\d[DQ]?Rx\d)\b", rest) or [None, ""])[1]
                extras = re.findall(r"방열|UDIMM", rest)
                speed = re.sub(r"\b\d[DQ]?Rx\d\b|\(?방열\)?|UDIMM|킹스톤|크루셜|트랜센드", "", rest)
                speed = re.sub(r"\s+", " ", speed).strip()
                it["specs"] = {"brand": brand, "gen": gen, "size": size, "speed": speed, "rank": rank,
                               "dimm": " ".join(extras)}
                it["title_ko"] = f"{group} {name}"
                it["title_en"] = _rep(f"{BRAND_EN.get(brand, brand)} {gen} {name}", WORDS_EN)
                it["title_zh"] = _rep(f"{BRAND_ZH.get(brand, brand)} {gen} {name}", WORDS_ZH)
            elif cat == "cpu":
                m = re.match(r"(.*?)\s*\((\d+)코어,\s*([\d.]+GHz)\)", name)
                it["specs"] = {"series": group, "model": m.group(1) if m else name,
                               "cores": m.group(2) if m else "", "clock": m.group(3) if m else ""}
                it["title_ko"] = name
                it["title_en"] = name.replace("코어", " cores")
                it["title_zh"] = name.replace("코어", "核")
            else:
                vm = re.search(r"/\s*(\d+G)", name)
                it["specs"] = {"series": group, "model": name.split("/")[0].strip(), "vram": vm.group(1) if vm else ""}
                it["title_ko"] = it["title_en"] = it["title_zh"] = name
            it["specs"] = {k: v for k, v in it["specs"].items() if v}
            out.append(it)
    return out


def _split_small(td):
    sm = re.search(r"<small>(.*?)</small>", td, re.S)
    return _txt(re.sub(r"<small>.*?</small>", "", td, flags=re.S)), (_txt(sm.group(1)) if sm else "")


def parse_servers(src: str):
    out = []
    for sec in re.split(r"<section", src)[1:]:
        hm = re.search(r"<h2>(.*?)<span", sec, re.S)
        if not hm:
            continue
        brand = (_txt(hm.group(1)).split("·")[0].split() or [""])[0]
        for tds in _rows(sec):
            if len(tds) < 5 or "모델" in _txt(tds[0]):
                continue
            model, form = _split_small(tds[0])
            cpu, sock = _split_small(tds[1])
            mem = _txt(tds[2])
            qty_s, price_s = _txt(tds[3]), _txt(tds[4])
            sold = "판매완료" in price_s
            cpu_disp = "" if cpu in ("-", "") else cpu
            title = f"{brand} {model}" + (f" ({cpu_disp})" if cpu_disp else "")
            mm = re.search(r"최대\s*([\d.]+\s*[GT]B)", mem)
            specs = {"brand": brand, "model": model, "form": form, "cpu": cpu_disp, "sockets": sock,
                     "mem_slots": mem, "mem_max": mm.group(1) if mm else ""}
            out.append(dict(category="server", title_ko=title, title_en=title, title_zh=title,
                            specs={k: v for k, v in specs.items() if v},
                            qty=0 if sold else (_num(qty_s) or 0),
                            price=None if sold else _won(price_s), note="",
                            status="sold" if sold else "published"))
    return out


def parse(src: str):
    if "<section" in src and "대당가" in src:
        return "서버 본체", parse_servers(src)
    if "<h2>[" in src:
        return "메모리·CPU·그래픽카드", parse_list(src)
    return None, []
