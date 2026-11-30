"""1일차: 바이어 데이터 사전(d1_data_dictionary.md)용 열별 통계 — 읽기 전용.

실행: uv run python scripts/d1_dictionary_stats.py
결측 수·고유값 수·숫자 범위(숫자로 읽히는 값만)를 출력한다. 153행(중복 포함) 기준.
"""
import sys

import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")
pd.set_option("display.width", 300)

df = pd.read_excel("data/day1/d1_buyers_raw.xlsx", sheet_name="buyers", dtype=object)

rows = []
for c in df.columns:
    s = df[c]
    num = s[s.map(lambda v: isinstance(v, (int, float)))].astype(float).dropna()
    rows.append({
        "column": c,
        "na": int(s.isna().sum()),
        "nunique": s.nunique(),
        "n_text": int(s.map(lambda v: isinstance(v, str)).sum()),
        "min": num.min() if len(num) else None,
        "median": num.median() if len(num) else None,
        "max": num.max() if len(num) else None,
    })
print(pd.DataFrame(rows).to_string(index=False))

# 재무 지표: 위험 쪽 꼬리 건수
fin = df[["current_ratio_fy2025", "debt_to_equity_fy2025", "dso_fy2025", "op_margin_fy2025"]].astype(float)
print("\n유동비율 < 1.0:", int((fin.current_ratio_fy2025 < 1).sum()))
print("부채비율 < 0(자본잠식):", int((fin.debt_to_equity_fy2025 < 0).sum()),
      "/ > 2.0:", int((fin.debt_to_equity_fy2025 > 2).sum()))
print("DSO > 90일:", int((fin.dso_fy2025 > 90).sum()))
print("영업이익률 < 0:", int((fin.op_margin_fy2025 < 0).sum()))
print("\nsince_date 길이 범위는 d1_quality_check.py 참고(텍스트)")
