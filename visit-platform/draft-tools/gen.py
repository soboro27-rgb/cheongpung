import html
from wf import wf_html
OUT = r"C:\Users\sobor\cheongpung\visit-platform\index.html"

# ---------- 1. swimlane ----------
lanes = ["고객", "플랫폼", "직원"]
steps = [
 (2,"① 입고·촬영","제품 사진","라벨 포함",None),
 (1,"② 스펙 초안","사진 → AI","직원이 확인",None),
 (2,"③ 가격 산정","시세 참고","매입가 비공개",None),
 (1,"④ 게시","KO·EN·中","자동 번역",None),
 (0,"⑤ 상품 열람","자기 언어로","사진·스펙","소통"),
 (0,"⑥ 찜·제안·문의","상품 하단","자기 언어","소통"),
 (1,"⑦ 직원 알림","한국어 번역","원문도 표시","소통"),
 (2,"⑧ 답변·수락","수락·역제안","한국어로 입력",None),
 (1,"⑨ 고객에게 전달","고객 언어로","이메일 알림","소통"),
 (0,"⑩ 거래 합의","방문·택배","입금 후 처리","밖"),
]
tagc = {"소통":"#2563eb","밖":"#6b7280"}
LH, X0, SP, W, BH = 104, 84, 114, 96, 66
s = []
for i,n in enumerate(lanes):
    y = 10 + i*LH
    s.append(f'<rect x="0" y="{y}" width="1220" height="{LH}" fill="currentColor" fill-opacity="{0.05 if i%2==0 else 0.0}" stroke="currentColor" stroke-opacity=".2"/>')
    s.append(f'<text x="42" y="{y+LH/2+4}" text-anchor="middle" font-size="13" font-weight="700">{n}</text>')
cent = []
for i,(l,t,a,b,tag) in enumerate(steps):
    x = X0 + i*SP; y = 10 + l*LH + 26
    cent.append((x, y+BH/2))
    s.append(f'<rect x="{x}" y="{y}" width="{W}" height="{BH}" rx="8" fill="Canvas" stroke="currentColor" stroke-opacity=".6"/>')
    s.append(f'<text x="{x+W/2}" y="{y+21}" text-anchor="middle" font-size="12" font-weight="700">{t}</text>')
    s.append(f'<text x="{x+W/2}" y="{y+39}" text-anchor="middle" font-size="11" opacity=".8">{a}</text>')
    s.append(f'<text x="{x+W/2}" y="{y+54}" text-anchor="middle" font-size="11" opacity=".8">{b}</text>')
    if tag:
        c = tagc[tag]
        s.append(f'<rect x="{x}" y="{y-13}" width="34" height="16" rx="8" fill="{c}"/>')
        s.append(f'<text x="{x+17}" y="{y-1.5}" text-anchor="middle" font-size="11" font-weight="700" fill="#fff">{tag}</text>')
for i in range(len(steps)-1):
    x1 = cent[i][0]+W; y1 = cent[i][1]; x2 = cent[i+1][0]; y2 = cent[i+1][1]
    m = x1 + 9
    pts = f"{x1},{y1} {m},{y1} {m},{y2} {x2},{y2}" if y1!=y2 else f"{x1},{y1} {x2},{y2}"
    s.append(f'<polyline points="{pts}" fill="none" stroke="currentColor" stroke-width="1.4" marker-end="url(#ar)"/>')
ly = 10 + 3*LH + 22
lx = 84
for k,c in tagc.items():
    desc = {"소통":"말이 통해야 하는 지점(자동 번역)","밖":"플랫폼 밖 (기존 방식 그대로)"}[k]
    s.append(f'<rect x="{lx}" y="{ly-12}" width="34" height="16" rx="8" fill="{c}"/><text x="{lx+17}" y="{ly}" text-anchor="middle" font-size="11" font-weight="700" fill="#fff">{k}</text>')
    s.append(f'<text x="{lx+42}" y="{ly}" font-size="12">{desc}</text>')
    lx += 330
svg1 = f'''<svg viewBox="0 0 1220 {10+3*LH+40}" role="img" aria-label="직원이 입고 제품을 촬영해 스펙과 가격을 올리면 고객이 자기 언어로 찜·가격 제안·문의를 남기고 직원이 답하는 10단계 흐름">
<defs><marker id="ar" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="currentColor"/></marker></defs>
{chr(10).join(s)}
</svg>'''

# ---------- 2. architecture ----------
a = []
def box(x,y,w,h,t,sub=None,strong=False):
    a.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="Canvas" stroke="currentColor" stroke-opacity="{0.9 if strong else 0.6}" stroke-width="{1.6 if strong else 1}"/>')
    if sub:
        a.append(f'<text x="{x+w/2}" y="{y+h/2-3}" text-anchor="middle" font-size="13" font-weight="700">{t}</text>')
        a.append(f'<text x="{x+w/2}" y="{y+h/2+14}" text-anchor="middle" font-size="11" opacity=".8">{sub}</text>')
    else:
        a.append(f'<text x="{x+w/2}" y="{y+h/2+5}" text-anchor="middle" font-size="13" font-weight="700">{t}</text>')
def arrow(x1,y1,x2,y2,label=None,both=False):
    ms = ' marker-start="url(#ar2s)"' if both else ''
    a.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="currentColor" stroke-width="1.4" marker-end="url(#ar2)"{ms}/>')
    if label:
        a.append(f'<text x="{(x1+x2)/2}" y="{y1-7}" text-anchor="middle" font-size="11">{label}</text>')
rows = [76,146,216]
# left
a.append('<text x="95" y="30" text-anchor="middle" font-size="12" font-weight="700" opacity=".7">사용자</text>')
box(20,rows[0]-8,150,66,"고객 웹","KO · EN · 中")
box(20,rows[1]-8,150,66,"직원 입고 화면","모바일 촬영·스펙·가격")
box(20,rows[2]-8,150,66,"직원 관리","제안·문의 답변")
arrow(170,rows[0]+25,300,rows[0]+25,"열람·찜·제안",True)
arrow(170,rows[1]+25,300,rows[1]+25,"사진 업로드",True)
arrow(170,rows[2]+25,300,rows[2]+25,"답변·가격",True)
a.append('<rect x="300" y="40" width="440" height="316" rx="12" fill="currentColor" fill-opacity=".05" stroke="currentColor" stroke-width="1.6"/>')
a.append('<text x="520" y="30" text-anchor="middle" font-size="12" font-weight="700" opacity=".7">플랫폼 서버 (한 덩어리로 시작)</text>')
box(318,rows[0]-8,190,66,"상품 카탈로그","3개 언어 게시·검색",True)
box(318,rows[1]-8,190,66,"상품 등록","사진·스펙·판매가",True)
box(318,rows[2]-8,190,66,"찜·제안·문의","상품별 대화 스레드",True)
box(532,rows[0]-8,190,66,"다국어·번역","양방향 자동 번역",True)
box(532,rows[1]-8,190,66,"알림","새 문의·답변",True)
box(532,rows[2]-8,190,66,"사진 처리","리사이즈·저장",True)
a.append('<rect x="318" y="296" width="404" height="46" rx="8" fill="Canvas" stroke="currentColor" stroke-dasharray="5 3"/>')
a.append('<text x="520" y="314" text-anchor="middle" font-size="13" font-weight="700">DB</text>')
a.append('<text x="520" y="331" text-anchor="middle" font-size="11" opacity=".8">상품 · 사진 · 제안 · 문의 · 고객(회사·언어·승인)</text>')
a.append('<text x="985" y="30" text-anchor="middle" font-size="12" font-weight="700" opacity=".7">외부 서비스</text>')
box(870,rows[0]-8,230,66,"번역 · AI API","번역 + 사진 → 스펙 초안")
box(870,rows[1]-8,230,66,"이메일 (+WhatsApp 등)","고객이 쓰는 채널로")
box(870,rows[2]-8,230,66,"사진 저장소","클라우드 저장")
arrow(722,rows[0]+25,870,rows[0]+25,"번역·스펙 요청",True)
arrow(722,rows[1]+25,870,rows[1]+25,"알림 발송")
arrow(722,rows[2]+25,870,rows[2]+25,"저장",True)
svg2 = f'''<svg viewBox="0 0 1120 380" role="img" aria-label="고객 웹, 직원 입고 화면, 직원 관리가 하나의 플랫폼 서버를 쓰고, 서버는 번역·AI, 이메일, 사진 저장소와 연결되는 구조">
<defs>
<marker id="ar2" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="currentColor"/></marker>
<marker id="ar2s" viewBox="0 0 10 10" refX="1" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="currentColor"/></marker>
</defs>
{chr(10).join(a)}
</svg>'''

# ---------- 3. status ----------
st = [("입고","직원"),("스펙 작성","직원"),("가격 확정","직원"),("게시 중","직원"),("협의 중","시스템"),("거래 합의","직원"),("판매 완료","직원")]
b = []
SW, SG, SX = 128, 22, 20
for i,(n,who) in enumerate(st):
    x = SX + i*(SW+SG)
    hl = n in ("게시 중","협의 중")
    b.append(f'<rect x="{x}" y="30" width="{SW}" height="62" rx="8" fill="Canvas" stroke="{"#dc2626" if hl else "currentColor"}" stroke-width="{2 if hl else 1}" stroke-opacity="{1 if hl else .6}"/>')
    b.append(f'<text x="{x+SW/2}" y="58" text-anchor="middle" font-size="13" font-weight="700">{n}</text>')
    b.append(f'<text x="{x+SW/2}" y="78" text-anchor="middle" font-size="11" opacity=".8">변경: {who}</text>')
    if i < len(st)-1:
        b.append(f'<line x1="{x+SW}" y1="61" x2="{x+SW+SG}" y2="61" stroke="currentColor" stroke-width="1.4" marker-end="url(#ar3)"/>')
# side branches
def branch(idx,label):
    x = SX + idx*(SW+SG)
    b.append(f'<line x1="{x+SW/2}" y1="92" x2="{x+SW/2}" y2="124" stroke="currentColor" stroke-dasharray="4 3" marker-end="url(#ar3)"/>')
    b.append(f'<rect x="{x}" y="124" width="{SW}" height="36" rx="8" fill="none" stroke="currentColor" stroke-dasharray="4 3" stroke-opacity=".7"/>')
    b.append(f'<text x="{x+SW/2}" y="146" text-anchor="middle" font-size="11">{label}</text>')
branch(3,"가격 수정")
branch(4,"무응답 → 재게시")
branch(5,"취소 → 재게시")
b.append('<text x="20" y="192" font-size="11" opacity=".8">빨간 테두리 = 고객이 보는 구간. 찜·제안·문의가 들어오면 자동으로 「협의 중」이 되고, 한 상품에 제안이 여러 개 쌓여도 직원이 하나를 골라 「거래 합의」로 넘김.</text>')
svg3 = f'''<svg viewBox="0 0 1220 205" role="img" aria-label="상품 상태가 입고에서 판매 완료까지 7단계로 이어지고, 게시 중과 협의 중이 고객에게 보이는 구간임을 표시한 흐름">
<defs><marker id="ar3" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="currentColor"/></marker></defs>
{chr(10).join(b)}
</svg>'''

page = f'''<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<title>Korea Server Stock — 상품 게시·제안 플랫폼 초안 v0.2</title>
<meta name="claude:search" content="한국의 IT 장비 판매자가 입고 제품을 촬영해 스펙과 가격을 올리면, 외국인 바이어가 자기 언어(한국어·영어·중국어)로 찜, 가격 제안, 문의를 남기는 플랫폼의 초안 도식입니다. 업무 흐름, 시스템 구조, 상품 상태, 화면 목록, 열린 질문으로 구성됩니다.">
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
:root{{color-scheme:light dark;--bd:rgba(127,127,127,.35)}}
body{{margin:0;font:15px/1.65 system-ui,"Malgun Gothic",sans-serif;padding:28px 20px 80px}}
main{{max-width:1180px;margin:0 auto}}
h1{{font-size:26px;margin:0 0 4px}}
h2{{font-size:19px;margin:44px 0 6px}}
.sub{{opacity:.7;margin:0 0 18px}}
figure{{margin:12px 0 0;border:1px solid var(--bd);border-radius:12px;padding:14px;overflow-x:auto}}
svg{{display:block;width:100%;min-width:760px;height:auto}}
figcaption{{font-size:13px;opacity:.75;margin-top:8px}}
.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:14px;margin-top:12px}}
.card{{border:1px solid var(--bd);border-radius:12px;padding:12px 16px}}
.card h3{{margin:0 0 6px;font-size:15px}}
.card ul{{margin:0;padding-left:18px}}
.card li{{margin:2px 0}}
.q{{border-left:4px solid #2563eb;padding:6px 14px;margin:10px 0;background:rgba(127,127,127,.07);border-radius:0 8px 8px 0}}
.q b{{display:block}}
.q span{{opacity:.8;font-size:14px}}
.q.ok{{border-left-color:#16a34a}}
.wf figure{{margin:0}}
.wf svg{{min-width:0;max-width:460px;margin:0 auto}}
.pill{{display:inline-block;font-size:12px;padding:0 8px;border-radius:9px;background:#2563eb;color:#fff;margin-left:6px}}
</style>
</head>
<body>
<main>
<h1>Korea Server Stock <span class="pill">초안 v0.2</span></h1>
<p class="sub">입고 제품을 촬영 → 스펙 정리 → 가격 산정해 올리면, 바이어가 상품 하단에서 자기 언어로 찜 · 가격 제안 · 문의를 남기고 직원이 답한다. 결제·수출 서류는 범위 밖(회사 간 거래, 입금 후 처리 — 기존 방식 그대로).</p>

<h2>1. 업무 흐름 — 올리는 쪽과 보는 쪽</h2>
<figure>{svg1}
<figcaption>①~④가 직원의 상품 올리기, ⑤~⑨가 바이어 반응과 답변. 말이 오가는 ⑤⑥⑦⑨는 모두 자동 번역(원문도 같이 보관). ⑩은 합의 후 기존처럼 방문/택배 + 입금 후 출고라 플랫폼이 관여하지 않음.</figcaption></figure>

<h2>2. 시스템 구조 — 처음엔 서버 한 덩어리</h2>
<figure>{svg2}
<figcaption>하나의 서버·DB로 시작하고 번역·AI, 이메일, 사진 저장만 외부에 맡김. 고객 언어는 가입 때 정해 화면과 알림에 같이 적용. 사진에서 스펙 초안을 뽑는 건 AI, 최종 확인은 직원.</figcaption></figure>

<h2>3. 상품 상태 — 제안이 들어오면 「협의 중」</h2>
<figure>{svg3}
<figcaption>상태 7개. 변경 주체를 같이 적어 누가 움직여야 다음으로 가는지 보이게 함.</figcaption></figure>

<h2>4. 제품군별 상품 틀 — 지금 파는 4종 기준</h2>
<div class="grid">
<div class="card"><h3>서버 본체</h3><ul><li>브랜드 · 모델 · 폼팩터(1U/2U/타워)</li><li>CPU · 소켓 수</li><li>메모리 슬롯 수·종류·최대 용량</li><li>RAM/HDD 포함 여부</li><li>수량 · 대당가</li><li><b>사진 필수</b> (대수가 적어 한 대씩 촬영)</li></ul></div>
<div class="card"><h3>서버 메모리</h3><ul><li>제조사(삼성·하이닉스·마이크론)</li><li>D3 / D4 / D5 · 용량 · 속도 · Rank</li><li>RDIMM / UDIMM 구분</li><li>수량(수백 개 단위) · 개당가</li><li>사진은 규격별 공용 이미지 1장</li></ul></div>
<div class="card"><h3>서버 CPU</h3><ul><li>시리즈(Xeon, Core X) · 모델</li><li>코어 · 클럭</li><li>수량 · 개당가</li></ul></div>
<div class="card"><h3>그래픽카드</h3><ul><li>시리즈(Quadro, Tesla, RTX) · 모델</li><li>VRAM</li><li>수량 · 개당가 (가격문의 허용)</li></ul></div>
</div>
<figure style="margin-top:14px"><figcaption style="margin:0;opacity:.9">공통: 가격은 VAT 별도, 가격 칸이 비면 「가격문의」로 표시되어 제안·문의만 가능. 바탕화면의 재고 판매 리스트 3개(서버메모리·CPU·그래픽카드 통합, 서버본체 브랜드별)는 이 틀에 그대로 맞아서 <b>처음 한 번에 불러오기</b> 가능. 「서버메모리_시세비교」는 매입가가 들어 있어 <b>직원 가격 산정 화면에서만</b> 참고하고 고객에게는 절대 노출되지 않게 분리.</figcaption></figure>

<h2>5. 화면 목록 (1차 범위)</h2>
<div class="grid">
<div class="card"><h3>고객 (KO / EN / 中)</h3><ul>
<li>가입(회사명·국가·언어) + 로그인</li>
<li>상품 목록: 종류·상태·가격 필터</li>
<li>상품 상세: 사진, 스펙, 가격, 재고 수량</li>
<li>상세 하단: ♡ 찜 · 가격 제안(희망 수량 포함) · 문의 남기기</li>
<li>내 찜 / 내 제안 / 내 문의 + 답변</li></ul></div>
<div class="card"><h3>직원 (한국어)</h3><ul>
<li>입고 등록: 촬영 → 스펙 초안 확인 → 판매가 (옆에 내부 시세 참고)</li><li>기존 재고 리스트 일괄 불러오기 · 수량 갱신</li>
<li>상품 관리: 게시·수정·숨김·판매 완료</li>
<li>받은 제안·문의: 원문 + 한국어, 바로 답변·수락·역제안</li>
<li>가입 승인, 고객 메모</li></ul></div>
<div class="card"><h3>자동 메시지</h3><ul>
<li>새 제안·문의 → 직원</li>
<li>답변·역제안 → 고객 (고객 언어)</li>
<li>찜한 상품 가격 인하·판매 완료 → 고객</li></ul></div>
</div>

<h2>6. 화면 와이어프레임 (1차)</h2>
{wf_html()}

<h2>7. 디자인 방향 (제미나이 제안 반영)</h2>
<div class="grid">
<div class="card"><h3>분위기</h3><p style="margin:0">화려한 마케팅이 아니라 <b>「정밀 데이터시트 + 재고 대시보드」</b>. 규격·재고·등급을 맨 앞에 두고, 얇은 테두리와 작은 둥근 모서리로 투명한 실재고 도매상 느낌.</p></div>
<div class="card"><h3>색</h3><div style="display:flex;flex-wrap:wrap;gap:6px">
<span style="background:#0F2A4A;color:#fff;padding:3px 10px;border-radius:6px">#0F2A4A 메인(네이비)</span>
<span style="background:#0D9488;color:#fff;padding:3px 10px;border-radius:6px">#0D9488 강조(틸)</span>
<span style="background:#DCFCE7;color:#15803D;padding:3px 10px;border-radius:6px">수락 #15803D</span>
<span style="background:#FEF3C7;color:#B45309;padding:3px 10px;border-radius:6px">대기·역제안 #B45309</span>
<span style="background:#FEE2E2;color:#B91C1C;padding:3px 10px;border-radius:6px">거절·품절 #B91C1C</span>
<span style="background:#DBEAFE;color:#1D4ED8;padding:3px 10px;border-radius:6px">AI 확인필요 #1D4ED8</span></div></div>
<div class="card"><h3>글꼴</h3><p style="margin:0">영문·숫자 Inter, 한글 Pretendard, 중국어 간체 Noto Sans SC. 규격·가격·수량은 자리폭이 같은 숫자로 맞춰 세로 정렬.</p></div>
</div>
<div class="grid" style="margin-top:14px">
<div class="card"><h3>제안 상태 배지 (모든 화면 공통)</h3><p style="margin:0">제안 대기(황) → 역제안 받음(황+버튼) → 수락(녹) / 거절(적). 목록·상세·내 제안에서 같은 모양.</p></div>
<div class="card"><h3>피할 것 (제미나이 지적)</h3><ul style="margin:0;padding-left:18px"><li>메모리 수백 개를 사진 카드로 나열</li><li>번역 글자 길이를 무시한 고정폭 버튼 (영·한·중 폭 2배 차이)</li><li>AI가 채운 값을 확인 없이 등록 → 불확실 칸은 파란 테두리로 강제 확인</li><li>승인 전 고객을 빈 화면으로 방치 → 「승인 대기 중」 배너</li><li>단가·총액, 원문·번역 구분이 흐림</li></ul></div>
</div>

<h2>8. 결정 현황 · 남은 질문</h2>
<div class="q ok"><b>확정 · 가입 방식</b><span>이메일 가입 + 회사명 입력, 직원 승인. (2026-12-22 데이브형 결정)</span></div>
<div class="q ok"><b>확정 · 재고 갱신</b><span>1차 범위에서 제외, 차후에 붙일 수 있게 구조만 열어둠. 처음 상품은 현재 리스트 일괄 불러오기 또는 입고 등록으로 올림.</span></div>
<div class="q ok"><b>확정 · 가격 표시</b><span>판매가 공개 + 「제안하기」 허용. 매입가는 어디에도 노출 안 됨.</span></div>
<div class="q ok"><b>확정 · 제안 처리</b><span>자동 수락 없이 전부 직원이 수동 판단. 한 상품에 제안이 여러 개면 목록에서 비교 후 하나 선택.</span></div>
<div class="q ok"><b>확정 · 대량 품목</b><span>제안 = 단가 + 희망 수량. 수락해도 재고 자동 차감은 하지 않고 직원이 수동 반영(1차).</span></div>
<div class="q ok"><b>확정 · 언어</b><span>기본은 한국어, 고객이 화면에서 언어를 직접 고를 수 있음(영어·중국어 간체). 아랍어는 2차.</span></div>
<div class="q ok"><b>확정 · 거래 통화</b><span>원화로만 거래. 환산 표시도 1차에서는 하지 않음.</span></div>
<div class="q ok"><b>확정 · 서비스 이름</b><span><b>Korea Server Stock</b> (koreaserverstock.com 사용 예정). 도메인은 조회상 등록 흔적이 없었으나 실제 구입 가능 여부는 도메인 업체에서 확인 필요.</span></div>

<p class="sub" style="margin-top:36px">다음 단계 제안: 와이어프레임 피드백 → 1차 MVP(상품 등록 + 3개 언어 게시 + 찜·제안·문의 + 알림).</p>
</main>
</body>
</html>'''
open(OUT,"w",encoding="utf-8").write(page)
print("written", len(page))
