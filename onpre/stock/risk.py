"""
리스크 규칙 모듈 (순수 함수 — 외부 호출 없음, 테스트 가능)
  평가 결과를 Alert 목록으로 돌려준다. level: INFO < WARN < HALT
  HALT = 신규 매수 중단 + 점검 필요
"""

from dataclasses import dataclass

LIMITS = {
    "single_weight_warn": 0.60,   # 한 종목이 총자산의 60% 초과 시 경고
    "drawdown_warn":     -0.10,   # 고점 대비 -10% 경고
    "drawdown_halt":     -0.20,   # 고점 대비 -20% 매수 중단
    "total_loss_warn":   -0.10,   # 원금 대비 -10% 경고
    "satellite_halt":    -0.15,   # 실험 자금(satellite) 원금 대비 -15% 중단
    "stale_days_warn":    5,      # 시세 기준일이 이만큼 오래되면 데이터 이상
}


@dataclass
class Alert:
    level: str      # INFO / WARN / HALT
    rule: str
    message: str


def evaluate(total_value, initial, peak, holdings, stale_days=0, limits=None):
    """
    total_value : 현금 포함 총 평가액
    initial     : 최초 투입 원금
    peak        : 지금까지의 총 평가액 최고치(고점)
    holdings    : [{"name", "value", "cost", "bucket"}]  bucket: core/satellite
    """
    L = {**LIMITS, **(limits or {})}
    alerts = []

    if total_value <= 0 or initial <= 0:
        return [Alert("HALT", "invalid", "총 평가액/원금이 올바르지 않음 — 데이터 확인")]

    ret = total_value / initial - 1
    if ret <= L["total_loss_warn"]:
        alerts.append(Alert("WARN", "total_loss", f"원금 대비 {ret*100:.1f}% — 추가 매수 중단하고 점검"))

    dd = total_value / max(peak, total_value) - 1
    if dd <= L["drawdown_halt"]:
        alerts.append(Alert("HALT", "drawdown", f"고점 대비 {dd*100:.1f}% — 신규 매수 중단"))
    elif dd <= L["drawdown_warn"]:
        alerts.append(Alert("WARN", "drawdown", f"고점 대비 {dd*100:.1f}%"))

    for h in holdings:
        w = h["value"] / total_value
        if w > L["single_weight_warn"]:
            alerts.append(Alert("WARN", "concentration", f"{h['name']} 비중 {w*100:.0f}% (한도 {L['single_weight_warn']*100:.0f}%)"))

    sat_cost = sum(h["cost"] for h in holdings if h.get("bucket") == "satellite")
    if sat_cost > 0:
        sat_ret = sum(h["value"] for h in holdings if h.get("bucket") == "satellite") / sat_cost - 1
        if sat_ret <= L["satellite_halt"]:
            alerts.append(Alert("HALT", "satellite", f"실험 자금 {sat_ret*100:.1f}% — 실험 중단"))

    if stale_days >= L["stale_days_warn"]:
        alerts.append(Alert("WARN", "stale_data", f"시세가 {stale_days}일 전 데이터 — 조회 오류 가능"))

    if not alerts:
        alerts.append(Alert("INFO", "ok", "한도 내 정상"))
    return alerts
