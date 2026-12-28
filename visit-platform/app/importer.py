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
        body = body.split("서버본체 판매 리스트")[0]
        cat = "memory" if "메모리" in head else "cpu" if "CPU" in head else "gpu" if "그래픽" in head else None
        if not cat:
            continue
        group = ""
        for tds in _rows(body):
            if len(tds) == 1:
                group = _txt(tds[0])
                continue
            if len(tds) != 3 or "규격" in _txt(tds[0]):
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
    if sm:
        return _txt(re.sub(r"<small>.*?</small>", "", td, flags=re.S)), _txt(sm.group(1))
    parts = re.split(r"<br\s*/?>", td, maxsplit=1)
    a, b = (parts + [""])[:2]
    return _txt(a), _txt(b)


def parse_servers(src: str):
    out = []
    secs = []
    if "<section" in src:
        for sec in re.split(r"<section", src)[1:]:
            hm = re.search(r"<h2>(.*?)<span", sec, re.S)
            if hm:
                secs.append(((_txt(hm.group(1)).split("·")[0].split() or [""])[0], sec))
    if "서버본체 판매 리스트" in src and "■" in src:
        tail = src.split("서버본체 판매 리스트", 1)[1]
        for sec in tail.split("■")[1:]:
            secs.append(((_txt(sec.split("</strong>")[0]).split("·")[0].split() or [""])[0], sec))
    for brand, sec in secs:
        for tds in _rows(sec):
            if len(tds) != 5 or "모델" in _txt(tds[0]):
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
    items, labels = [], []
    if "<h2>[" in src:
        items += parse_list(src); labels.append("메모리·CPU·그래픽카드")
    if "대당가" in src:
        sv = parse_servers(src)
        if sv:
            items += sv; labels.append("서버 본체")
    return (" + ".join(labels) or None), items


# ---------- 엑셀 (서버 통합 재고) ----------
UNKNOWN = ("모델 미표기", "모델 미상", "확인 필요", "확인필요", "라벨 없음")


def parse_xlsx(raw: bytes):
    """'통합재고' 시트(서버·워크스테이션 + CPU 낱개)를 읽는다. 출처·묶음·비고·가격근거는 직원용 메모로만 저장."""
    import io, openpyxl
    wb = openpyxl.load_workbook(io.BytesIO(raw), data_only=True)
    ws = wb["통합재고"] if "통합재고" in wb.sheetnames else wb.worksheets[0]
    out, seen, cat = [], {}, "server"
    cols = None
    for r in ws.iter_rows(values_only=True):
        if r and r[0] == "No":
            cols = {str(h): i for i, h in enumerate(r) if h}
            continue
        if r and isinstance(r[0], str) and r[0].strip() == "CPU 낱개":
            cat = "cpu"
            continue
        if not cols or not r or not isinstance(r[0], int):
            continue
        g = lambda k: (r[cols[k]] if k in cols and cols[k] < len(r) else None)
        brand, model, cpu = (str(g("제조사") or "").strip(), str(g("모델") or "").strip(), str(g("CPU") or "").strip())
        n = g("CPU 수")
        price = g("판매가(원/대)")
        price = int(price) if isinstance(price, (int, float)) else None   # '문의' 등은 가격 없음
        qty = int(g("수량")) if isinstance(g("수량"), (int, float)) else 0
        memo = " | ".join(x for x in [f"출처 {g('출처')}" if g("출처") else "", f"묶음 {g('묶음')}" if g("묶음") else "",
                                      str(g("비고") or ""), f"가격근거 {g('가격근거')}" if g("가격근거") else ""] if x)
        if cat == "cpu":
            it = dict(category="cpu", title_ko=model, title_en=model, title_zh=model, specs={"series": "Xeon", "model": model},
                      qty=qty, price=price, note="", status="published" if price else "draft", internal=memo)
        else:
            cpu_disp = "" if cpu in ("", "라벨 없음", "None") else cpu
            if cpu_disp and isinstance(n, int):
                cpu_disp = f"{cpu_disp} * {n}cpu"
            title = f"{brand} {model}" + (f" ({cpu_disp})" if cpu_disp else "")
            vague = re.search(r"미표기|가림|확인 ?필요|미상|라벨 없음", model + cpu)
            defect = re.search(r"부팅|하자|소음|옆판|고장", str(g("비고") or ""))
            unknown = bool(vague or defect) or brand == "확인필요"
            specs = {"brand": brand if brand != "확인필요" else "", "model": model, "form": str(g("구분") or ""), "cpu": cpu_disp}
            it = dict(category="server", title_ko=title, title_en=title, title_zh=title,
                      specs={k: v for k, v in specs.items() if v}, qty=qty, price=price, note="",
                      status="draft" if (unknown or (price is None and "문의" not in str(g("판매가(원/대)") or ""))) else "published",
                      internal=memo)
        k = (it["category"], it["title_ko"])
        if k in seen:                       # 같은 이름이 두 번 나오면 수량 합산(가격이 다르면 이름 구분)
            prev = seen[k]
            if prev["price"] == it["price"]:
                prev["qty"] += it["qty"]
                prev["internal"] += " + " + it["internal"]
                continue
            it["title_ko"] = it["title_en"] = it["title_zh"] = it["title_ko"] + " (2)"
        seen[k] = it
        out.append(it)
    return out


def parse_file(name: str, raw: bytes):
    if raw[:2] == b"PK" or name.lower().endswith((".xlsx", ".xlsm")):
        items = parse_xlsx(raw)
        return ("엑셀 서버 통합 재고" if items else None), items
    try:
        src = raw.decode("utf-8")
    except UnicodeDecodeError:
        src = raw.decode("cp949", errors="replace")
    return parse(src)
