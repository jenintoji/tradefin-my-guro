"""2일차: 정제 바이어 표 + 연체 지표 + 뉴스 30일 지표 → d2_end_features.csv

기준일 REF = 2026-08-31, 뉴스 창 (2026-08-01, 2026-08-31]  (시작 제외 · 끝 포함)

입력
  workbench/day2/outputs/d2_buyers_clean.csv   실습 A 결과(150행, buyer_id … late_30d)
  workbench/day2/data/d2_start.xlsx
    - buyer_features_raw : ref_date == 2026-08-31 행만 → cum_dpd_days, overdue_amount, overdue_ccy
    - fx_at_ref          : ref_date == 2026-08-31 환율(KRW per 1 단위, JPY는 100엔 단위)
  workbench/day2/outputs/news_scored.jsonl     news_score_v1 채점 결과

계산
  overdue_usd        = overdue_amount × (KRW per 1 ccy) / (KRW per 1 USD)
                       JPY: KRW per 1 JPY = JPY100 환율 / 100
  news_cnt_30d       = 창 안 기사 수
  news_sent_0_10_30d = 창 안 점수 평균 (기사 없으면 5)
  news_sent_min_30d  = 창 안 점수 최솟값 (기사 없으면 5)
  news_risk_30d      = 10 − news_sent_0_10_30d
  no_news_flag       = 기사 없으면 1, 있으면 0

실행: uv run python scripts/d2_end_features.py
"""

import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
WB = ROOT / "workbench/day2"
REF = pd.Timestamp("2026-08-31")
WIN_START = pd.Timestamp("2026-08-01")  # 제외
NO_NEWS_FILL = 5

# 1) 실습 A 정제 결과
clean = pd.read_csv(WB / "outputs/d2_buyers_clean.csv")
base_cols = [c for c in clean.columns if c != "late_30d"]
assert base_cols[0] == "buyer_id" and base_cols[-1] == "fx_chg_30d_lag30"

# 2) 연체 지표 (기준일 08-31 행만)
xlsx = WB / "data/d2_start.xlsx"
raw = pd.read_excel(xlsx, "buyer_features_raw")
raw = raw[raw["ref_date"] == REF][["buyer_id", "cum_dpd_days", "overdue_amount", "overdue_ccy"]]
assert len(raw) == 150 and raw["buyer_id"].is_unique

fx = pd.read_excel(xlsx, "fx_at_ref")
fx = fx[fx["ref_date"] == REF].set_index("ccy")["krw_close"]
krw_per_unit = {
    "USD": fx["USD"],
    "EUR": fx["EUR"],
    "CNY": fx["CNY"],
    "JPY": fx["JPY100"] / 100,  # 100엔 단위 → 1엔
}
unknown = set(raw["overdue_ccy"]) - set(krw_per_unit)
assert not unknown, f"환율 없는 통화: {unknown}"
raw["overdue_usd"] = raw["overdue_amount"] * raw["overdue_ccy"].map(krw_per_unit) / fx["USD"]

# 3) 뉴스 30일 지표
news = pd.DataFrame(
    json.loads(l) for l in (WB / "outputs/news_scored.jsonl").read_text(encoding="utf-8").splitlines()
)
news["date"] = pd.to_datetime(news["date"])
win = news[(news["date"] > WIN_START) & (news["date"] <= REF)]

# 검사: 창 안에 9월(기준일 이후) 기사 0건, 8-01 기사 0건
assert (win["date"] > REF).sum() == 0, "9월 기사가 창에 들어옴"
assert (win["date"].dt.month == 9).sum() == 0, "9월 기사가 창에 들어옴"
assert (win["date"] <= WIN_START).sum() == 0

# 검사: 원본 CSV의 창 안 기사가 모두 채점돼 있는가 (누락 시 건수가 틀어짐)
src = pd.read_csv(ROOT / "data/checkpoints/d2_news.csv", encoding="utf-8-sig", parse_dates=["date"])
src_win = src[(src["date"] > WIN_START) & (src["date"] <= REF)]
assert set(src_win["news_id"]) == set(win["news_id"]), "창 안 기사 중 채점 안 된 건이 있음"

agg = win.groupby("buyer_id")["news_sent_0_10"].agg(
    news_cnt_30d="count", news_sent_0_10_30d="mean", news_sent_min_30d="min"
).reset_index()

# 4) LEFT JOIN (정제 표 150행 기준)
out = clean.merge(raw[["buyer_id", "overdue_usd", "cum_dpd_days"]], on="buyer_id", how="left", validate="1:1")
out = out.merge(agg, on="buyer_id", how="left", validate="1:1")
out["no_news_flag"] = out["news_cnt_30d"].isna().astype(int)
out["news_cnt_30d"] = out["news_cnt_30d"].fillna(0).astype(int)
out["news_sent_0_10_30d"] = out["news_sent_0_10_30d"].fillna(NO_NEWS_FILL)
out["news_sent_min_30d"] = out["news_sent_min_30d"].fillna(NO_NEWS_FILL).astype(int)
out["news_risk_30d"] = 10 - out["news_sent_0_10_30d"]

new_cols = ["overdue_usd", "cum_dpd_days", "news_cnt_30d", "news_sent_0_10_30d",
            "news_sent_min_30d", "news_risk_30d", "no_news_flag"]
out = out[base_cols + new_cols + ["late_30d"]]

# 5) 검사
assert len(out) == 150, f"행 수 {len(out)} ≠ 150"
assert out["buyer_id"].is_unique, "buyer_id 중복"
assert out.shape[1] == 32, f"열 수 {out.shape[1]} ≠ 32"
assert out.columns[0] == "buyer_id" and out.columns[-1] == "late_30d"
assert out[["overdue_usd", "cum_dpd_days"]].notna().all().all(), "연체 지표 결측(조인 실패)"
assert out["news_cnt_30d"].sum() == len(win)

out.to_csv(WB / "outputs/d2_end_features.csv", index=False, encoding="utf-8")

print(f"창 (2026-08-01, 2026-08-31] 기사 {len(win)}건 · 9월 기사 0건 · 뉴스 있는 바이어 {len(agg)}명")
print(f"행 {len(out)} · 열 {out.shape[1]} · buyer_id 중복 없음 · no_news_flag=1: {out['no_news_flag'].sum()}명")
print(f"환율(KRW): USD {fx['USD']} · EUR {fx['EUR']} · CNY {fx['CNY']} · JPY100 {fx['JPY100']}")
print(f"overdue_usd > 0: {(out['overdue_usd'] > 0).sum()}명, 합계 {out['overdue_usd'].sum():,.2f} USD")
