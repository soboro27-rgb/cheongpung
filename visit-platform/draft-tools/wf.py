BLUE = "#0F2A4A"
class S:
    def __init__(self, w, h, label):
        self.w, self.h, self.label, self.p = w, h, label, []
        self.R(0, 0, w, h, rx=14, op=.5)
    def R(self, x, y, w, h, rx=6, fill="none", dash=False, op=.55, stroke="currentColor", sw=1):
        d = ' stroke-dasharray="4 3"' if dash else ''
        self.p.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-opacity="{op}" stroke-width="{sw}"{d}/>')
    def T(self, x, y, t, size=12, bold=False, anchor="start", op=1, fill="currentColor"):
        b = ' font-weight="700"' if bold else ''
        self.p.append(f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" opacity="{op}" fill="{fill}"{b}>{t}</text>')
    def L(self, x1, y1, x2, y2, op=.25):
        self.p.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="currentColor" stroke-opacity="{op}"/>')
    def btn(self, x, y, w, h, t, primary=False):
        if primary:
            self.R(x, y, w, h, fill=BLUE, stroke=BLUE, op=1)
            self.T(x + w/2, y + h/2 + 4, t, 12, True, "middle", fill="#fff")
        else:
            self.R(x, y, w, h)
            self.T(x + w/2, y + h/2 + 4, t, 12, False, "middle")
    def field(self, x, y, w, t, h=28, ph=True):
        self.R(x, y, w, h)
        self.T(x + 10, y + h/2 + 4, t, 11.5, op=.6 if ph else 1)
    def svg(self):
        return f'<svg viewBox="0 0 {self.w} {self.h}" role="img" aria-label="{self.label}">' + "".join(self.p) + '</svg>'

def a_detail():
    s = S(320, 470, "고객 상품 상세 화면: 사진, 스펙, 가격 아래에 찜, 가격 제안, 문의 버튼")
    s.R(0, 0, 320, 36, rx=14, fill="currentColor", op=0); s.T(14, 23, "Korea Server Stock", 12, True)
    s.T(306, 23, "KO · EN · 中 &#9776;", 11, anchor="end")
    s.R(16, 48, 288, 126, op=.4); s.L(16, 48, 304, 174); s.L(304, 48, 16, 174)
    s.T(160, 116, "제품 사진", 12, anchor="middle", op=.7)
    s.T(16, 198, "Dell PowerEdge R340 (1U)", 14, True)
    s.T(16, 216, "Xeon E-2246G · DDR4 UDIMM 4슬롯", 11, op=.8)
    for i, (k, v) in enumerate([("CPU", "Xeon E-2246G · 1소켓"), ("메모리", "4슬롯 · 최대 64GB"), ("구성", "RAM·HDD 없음 (본체)")]):
        y = 242 + i*20
        s.T(16, y, k, 11, op=.7); s.T(80, y, v, 11.5); s.L(16, y + 6, 304, y + 6, .15)
    s.T(16, 312, "000,000원", 18, True); s.T(130, 312, "VAT 별도 · 재고 1대", 11, op=.8)
    s.btn(16, 330, 88, 40, "&#9825; 찜"); s.btn(116, 330, 88, 40, "가격 제안", True); s.btn(216, 330, 88, 40, "문의")
    s.T(16, 396, "내가 남긴 제안·문의", 12, True)
    s.R(16, 406, 288, 34, dash=True); s.T(26, 427, "제안 000원 · 답변 대기 중", 11.5, op=.8)
    return s.svg()

def b_signup():
    s = S(320, 470, "회원가입 화면: 이메일, 비밀번호, 회사명, 국가, 언어 입력 후 가입 신청")
    s.T(160, 30, "회원가입", 15, True, "middle")
    rows = ["이메일", "비밀번호", "회사명", "국가", "사용 언어 (KO · EN · 中)"]
    for i, r in enumerate(rows):
        y = 52 + i*58
        s.T(16, y + 10, r, 11.5, op=.8); s.field(16, y + 16, 288, "", 30)
    s.btn(16, 350, 288, 42, "가입 신청", True)
    s.R(16, 408, 288, 48, dash=True)
    s.T(26, 427, "신청 후 직원이 승인하면 이메일로 알려드려요", 11)
    s.T(26, 445, "승인 전: 열람·찜 가능 / 제안·문의는 승인 후", 11, op=.8)
    return s.svg()

def c_intake():
    s = S(320, 470, "직원 입고 등록 화면: 사진, 제품군, AI 스펙 초안, 수량, 판매가, 내부 시세 참고, 게시")
    s.T(16, 28, "입고 등록 (직원)", 14, True)
    for i in range(3):
        s.R(16 + i*68, 42, 60, 60, op=.4); s.L(16 + i*68, 42, 76 + i*68, 102, .15)
    s.R(220, 42, 84, 60, dash=True); s.T(262, 76, "+ 촬영", 12, anchor="middle")
    for i, c in enumerate(["본체", "메모리", "CPU", "GPU"]):
        x = 16 + i*74
        if c == "메모리": s.R(x, 114, 66, 26, rx=13, fill=BLUE, stroke=BLUE, op=1); s.T(x + 33, 131, c, 12, True, "middle", fill="#fff")
        else: s.R(x, 114, 66, 26, rx=13); s.T(x + 33, 131, c, 12, anchor="middle")
    s.R(16, 150, 288, 24, dash=True); s.T(26, 166, "AI 스펙 초안 — 틀린 곳만 고치세요", 11)
    for i, (k, v) in enumerate([("제조사", "삼성"), ("규격", "D4 32G 3200 2Rx4"), ("형태", "RDIMM"), ("수량", "000"), ("판매가", "000,000 원 (VAT 별도)")]):
        y = 184 + i*34
        s.T(16, y + 18, k, 11.5, op=.8); s.field(80, y, 224, v, 26, ph=False)
    s.R(16, 358, 288, 48, dash=True, stroke="#dc2626", op=.9)
    s.T(26, 376, "[내부 전용] 고객에게 안 보임", 11, True, fill="#dc2626")
    s.T(26, 396, "시세 최저 000 · 매입 평균 000", 11, op=.85)
    s.btn(16, 418, 288, 40, "게시하기 (KO · EN · 中 자동 번역)", True)
    return s.svg()

def d_inbox():
    s = S(460, 470, "직원 받은 제안·문의함: 목록과 원문·한국어 번역, 수락·역제안·거절")
    s.T(16, 28, "받은 제안·문의 (직원)", 14, True)
    for i, (t, sel) in enumerate([("전체", 1), ("제안", 0), ("문의", 0), ("승인 대기 2", 0)]):
        x = 16 + i*84
        s.R(x, 40, 78, 24, rx=12, fill=BLUE if sel else "none", stroke=BLUE if sel else "currentColor", op=1 if sel else .55)
        s.T(x + 39, 56, t, 11.5, bool(sel), "middle", fill="#fff" if sel else "currentColor")
    rows = [("제안", "ABC Trading · 메모리 32G D4 · 000원 × 00개", "2시간 전 · 미답변", 1),
            ("문의", "XYZ Co. · Dell R340 · 납기·택배 문의", "어제 · 미답변", 0),
            ("제안", "ABC Trading · Xeon E5-2650 v3 · 000원 × 0개", "어제 · 역제안함", 0)]
    for i, (k, t, sub, sel) in enumerate(rows):
        y = 76 + i*50
        s.R(16, y, 428, 44, fill="currentColor" if sel else "none", op=.6)
        if sel: s.p[-1] = s.p[-1].replace('fill="currentColor"', 'fill="currentColor" fill-opacity=".07"')
        s.R(26, y + 10, 34, 18, rx=9, fill=BLUE if k == "제안" else "#6b7280", stroke="none", op=1)
        s.T(43, y + 23, k, 11, True, "middle", fill="#fff")
        s.T(70, y + 22, t, 11.5, bool(sel)); s.T(70, y + 37, sub, 10.5, op=.65)
    s.T(16, 244, "ABC Trading · 메모리 32G D4 3200 · 제안", 12.5, True)
    s.T(16, 266, "원문 (EN)", 11, op=.7); s.R(16, 272, 428, 34, op=.4)
    s.T(26, 293, "Can you do 000 KRW each for 00 pcs?", 11.5)
    s.T(16, 328, "한국어 번역", 11, op=.7); s.R(16, 334, 428, 34, op=.4)
    s.T(26, 355, "00개에 개당 000원 가능한가요?", 11.5)
    s.btn(16, 384, 90, 36, "수락", True); s.btn(116, 384, 150, 36, "역제안 ___원"); s.btn(276, 384, 90, 36, "거절")
    s.T(16, 446, "답변은 한국어로 쓰면 고객 언어로 자동 번역해 이메일로 전달", 11, op=.75)
    return s.svg()

def e_list():
    s = S(460, 470, "상품 목록: 파트넘버 검색, 필터 칩, 규격·재고·단가가 한 줄인 촘촘한 표")
    s.R(16, 14, 330, 28); s.T(26, 32, "파트넘버 붙여넣기 · 검색", 11.5, op=.6)
    s.R(356, 14, 88, 28, rx=14); s.T(372, 32, "표", 11.5, True); s.T(400, 32, "카드", 11.5, op=.6)
    for i, c in enumerate(["DDR4 &#9662;", "32G &#9662;", "삼성 &#9662;", "RDIMM &#9662;"]):
        x = 16 + i*82
        s.R(x, 54, 76, 24, rx=12, fill="#0D9488", stroke="#0D9488", op=1) if i == 0 else s.R(x, 54, 76, 24, rx=12)
        s.T(x + 38, 70, c, 11, i == 0, "middle", fill="#fff" if i == 0 else "currentColor")
    s.R(16, 90, 428, 26, rx=4, fill="currentColor", op=0)
    s.p.append('<rect x="16" y="90" width="428" height="26" rx="4" fill="currentColor" fill-opacity=".08"/>')
    for x, t, a in [(24, "규격", "start"), (270, "재고", "end"), (340, "단가(원)", "end"), (436, "", "end")]:
        s.T(x, 107, t, 11, True, a)
    rows = [("삼성 D4 32G 3200 2Rx4", "406", "000,000", ""), ("삼성 D4 32G 2933 2Rx4", "67", "000,000", "제안중"),
            ("삼성 D4 32G 3200 2Rx8", "8", "000,000", ""), ("하이닉스 D4 32G 2666 2Rx4", "119", "000,000", ""),
            ("하이닉스 D4 32G 3200 2Rx4", "8", "가격문의", ""), ("마이크론 D4 32G 2666 2Rx4", "20", "000,000", ""),
            ("마이크론 D4 32G 2400 2Rx4", "5", "000,000", "")]
    for i, (n, st, pr, tag) in enumerate(rows):
        y = 126 + i*40
        s.R(24, y + 4, 28, 28, rx=4, op=.35)
        s.T(60, y + 23, n, 11.5)
        s.T(270, y + 23, st, 11.5, anchor="end"); s.T(340, y + 23, pr, 11.5, anchor="end", op=.9)
        if tag:
            s.R(352, y + 8, 48, 20, rx=10, fill="#FEF3C7", stroke="#B45309", op=1)
            s.T(376, y + 22, tag, 10.5, True, "middle", fill="#B45309")
        else:
            s.T(376, y + 23, "&#9825; 제안", 11, anchor="middle", op=.8)
        s.L(16, y + 38, 444, y + 38, .15)
    s.T(16, 428, "1 · 2 · 3 … 페이지   (전체 88규격)", 11, op=.7)
    s.T(16, 452, "수백 개 같은 모양의 메모리는 사진 카드보다 표가 비교하기 쉬움", 11, op=.8)
    return s.svg()

def wf_html():
    items = [
        (e_list(), "고객 · 상품 목록", "메모리·CPU처럼 규격이 많은 품목은 표가 기본(본체·GPU는 카드 토글). 필터로 세대·용량·제조사를 좁히고, 이미 제안한 품목은 노란 「제안중」 배지로 표시."),
        (a_detail(), "고객 · 상품 상세", "가격 바로 아래 세 버튼이 이 서비스의 핵심. 가격이 비어 있는 품목은 「가격문의」로 표시되고 제안 버튼이 문의로 바뀜. 가격 제안을 누르면 단가 + 수량 입력창."),
        (b_signup(), "고객 · 가입", "이메일 + 회사명으로 신청, 직원이 승인. 승인 전에도 둘러보고 찜은 가능, 제안·문의는 승인 후(제 추천, 바꿀 수 있음)."),
        (c_intake(), "직원 · 입고 등록 (모바일)", "촬영 → 제품군 선택 → AI가 채운 스펙 확인 → 판매가. 붉은 칸은 직원 전용 시세 참고, 고객에게는 어떤 경로로도 안 나감."),
        (d_inbox(), "직원 · 받은 제안·문의함", "고객 원문과 한국어 번역을 나란히 보고 수락 / 역제안 / 거절. 가입 승인 대기도 같은 탭에서 처리."),
    ]
    out = ['<div class="grid wf">']
    for svg, title, cap in items:
        out.append(f'<figure><div style="font-weight:700;margin-bottom:6px">{title}</div>{svg}<figcaption>{cap}</figcaption></figure>')
    out.append('</div>')
    return "\n".join(out)
