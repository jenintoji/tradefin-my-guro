"""1일차: 결제조건 원문 표기(payment_terms_raw) → 표준 코드 7종 매핑표 작성.

실행: uv run python scripts/d1_code_table.py
출력: workbench/day1/outputs/d1_code_table.csv (utf-8-sig)
원본(data/day1/d1_buyers_raw.xlsx)은 읽기만 한다.

판단 방법: 원문을 앞뒤 공백 제거 + 대문자로 바꾼 '정규화 표기'를 키로,
사람이 읽고 정한 규칙(아래 RULES)을 적용한다. 애매한 것은 '검토 필요'로 둔다.
"""
import csv
import sys

import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")

SRC = "data/day1/d1_buyers_raw.xlsx"
OUT = "workbench/day1/outputs/d1_code_table.csv"
REVIEW = "검토 필요"

# 근거 문구(반복 사용)
OA_WORD = "'O/A'·'OA'(Open Account, 사후송금) + 일수"
OA_OPEN = "'OPEN ACCOUNT'·'OPEN ACCT'(사후송금) + 일수"
OA_NET = "'NET'+일수(송장 기준 N일 내 송금, 외상 = 사후송금)"
OA_TT_BL = "'T/T'(전신송금) + 'N DAYS AFTER B/L'(선적 후 N일) → 선적 후 송금 = 사후송금"
OA_TT_DAYS = ("'T/T'+'N DAYS'만 있고 'ADVANCE'·'BEFORE' 없음 → 결제기간이 있는 송금 = 사후송금"
              "(기산점은 표기에 없음)")
DA_WORD = "'D/A'·'DA'(Documents against Acceptance, 인수인도조건) + 일수"
DP_WORD = "'D/P'·'DP'(Documents against Payment, 지급인도조건)"
LCS_WORD = "'L/C'·'LC'(신용장) + 'AT SIGHT'(일람불)"

# 정규화 표기 → (표준 코드, 판단 근거, 확신)
RULES = {
    # 선수금
    "T/T IN ADVANCE": ("TT_ADV", "'T/T' + 'IN ADVANCE'(선적 전 송금)", "높음"),
    "100% T/T BEFORE SHIPMENT": ("TT_ADV", "'100%' + 'T/T' + 'BEFORE SHIPMENT'(선적 전 전액 송금)", "높음"),
    # 선수 + 잔금
    "30% T/T ADVANCE, 70% WITHIN 30 DAYS AFTER B/L": (
        "TT_SPLIT_30_70", "'30% T/T ADVANCE' + '70% WITHIN 30 DAYS AFTER B/L'(선수 30%·선적 후 30일 내 잔금 70%)", "높음"),
    "T/T 30/70": ("TT_SPLIT_30_70",
                  "'T/T' + '30/70' 비율 — 관행상 선수 30%·잔금 70%로 읽히나 잔금 시점·기산점이 표기에 없음", "낮음"),
    "T/T 30:70": ("TT_SPLIT_30_70",
                  "'T/T' + '30:70' 비율 — 관행상 선수 30%·잔금 70%로 읽히나 잔금 시점·기산점이 표기에 없음", "낮음"),
    "10% T/T ADVANCE + 90% O/A 90 DAYS": (
        REVIEW, "'10% T/T ADVANCE' + '90% O/A 90 DAYS' — 선수 비율(10%)·잔금 기간(90일)이 30/70 코드와 다르고 "
                "7종 중 맞는 코드 없음(OA로 볼지, 새 코드가 필요한지 결정 필요)", "낮음"),
    "TT": (REVIEW, "'TT'(전신송금)만 있음 — 송금 시점(선적 전/후)과 기간이 없어 TT_ADV·OA 구분 불가", "낮음"),
    # 사후송금(OA)
    "O/A 30": ("OA", OA_WORD, "높음"),
    "O/A 60": ("OA", OA_WORD, "높음"),
    "O/A 90": ("OA", OA_WORD, "높음"),
    "O/A30": ("OA", OA_WORD, "높음"),
    "O/A60": ("OA", OA_WORD, "높음"),
    "OA 30 DAYS": ("OA", OA_WORD, "높음"),
    "OA 60 DAYS": ("OA", OA_WORD, "높음"),
    "OA 90 DAYS": ("OA", OA_WORD, "높음"),
    "OA90": ("OA", OA_WORD, "높음"),
    "60 DAYS O/A": ("OA", OA_WORD + "(일수가 앞에 옴)", "높음"),
    "OPEN ACCOUNT 60 DAYS": ("OA", OA_OPEN, "높음"),
    "30 DAYS OPEN ACCOUNT": ("OA", OA_OPEN + "(일수가 앞에 옴)", "높음"),
    "OPEN ACCT 90D": ("OA", OA_OPEN + "('90D' = 90일)", "높음"),
    "NET 30 DAYS AFTER RECEIPT OF INVOICE": ("OA", "'NET 30 DAYS AFTER RECEIPT OF INVOICE'(송장 수령 후 30일 내 송금 = 사후송금)", "높음"),
    "NET 60": ("OA", OA_NET, "높음"),
    "NET 90": ("OA", OA_NET, "높음"),
    "T/T 30 DAYS AFTER B/L": ("OA", OA_TT_BL, "높음"),
    "T/T 60 DAYS AFTER B/L": ("OA", OA_TT_BL, "높음"),
    "T/T 90 DAYS AFTER B/L": ("OA", OA_TT_BL, "높음"),
    "T/T 60DAYS": ("OA", OA_TT_DAYS, "높음"),
    # 추심 D/A
    "D/A 60": ("DA", DA_WORD, "높음"),
    "D/A 60 DAYS": ("DA", DA_WORD, "높음"),
    "D/A 60 DAYS AFTER B/L": ("DA", DA_WORD + "('AFTER B/L' = 선적일 기산)", "높음"),
    "D/A 90": ("DA", DA_WORD, "높음"),
    "D/A 90 DAYS": ("DA", DA_WORD, "높음"),
    "DA60": ("DA", DA_WORD, "높음"),
    "DA90": ("DA", DA_WORD, "높음"),
    "DOCUMENTS AGAINST ACCEPTANCE 60 DAYS": ("DA", "'DOCUMENTS AGAINST ACCEPTANCE'(인수인도조건) + 일수", "높음"),
    # 추심 D/P
    "D/P": ("DP", DP_WORD, "높음"),
    "D/P AT SIGHT": ("DP", DP_WORD + " + 'AT SIGHT'", "높음"),
    "DP SIGHT": ("DP", DP_WORD + " + 'SIGHT'", "높음"),
    # 일람불 신용장
    "L/C AT SIGHT": ("LC_SIGHT", LCS_WORD, "높음"),
    "LC AT SIGHT": ("LC_SIGHT", LCS_WORD, "높음"),
    "CONFIRMED L/C AT SIGHT": ("LC_SIGHT", "'CONFIRMED'(확인) + " + LCS_WORD, "높음"),
    "IRREVOCABLE L/C AT SIGHT": ("LC_SIGHT", "'IRREVOCABLE'(취소불능) + " + LCS_WORD, "높음"),
    "신용장 일람불": ("LC_SIGHT", "'신용장'(L/C) + '일람불'(at sight)", "높음"),
    # 기한부 신용장
    "USANCE L/C 90 DAYS": ("LC_USANCE", "'USANCE'(기한부) + 'L/C' + 일수", "높음"),
    "L/C 60 DAYS": ("LC_USANCE", "'L/C' + '60 DAYS' — 'USANCE' 단어는 없으나 일수가 있어 기한부로 해석", "낮음"),
    "L/C 90 DAYS": ("LC_USANCE", "'L/C' + '90 DAYS' — 'USANCE' 단어는 없으나 일수가 있어 기한부로 해석", "낮음"),
}

# 사람 판단(2026-11-30 확정) — AI 판단(RULES)을 덮어쓴다.
# 행 순서는 AI 판단 기준 정렬을 유지하고, 정렬 뒤에 값만 바꾼다.
TT_PLAIN = ("TT_ADV", "'TT'만 단순히 쓰인 표기는 TT_ADV로 하기로 함 (사람 판단)", "높음")
HUMAN_OVERRIDES = {
    "10% T/T ADVANCE + 90% O/A 90 DAYS": (
        "OA", "'90% O/A 90 DAYS' — 대금의 90%가 O/A(사후송금)이므로 OA로 판정 (사람 판단)", "높음"),
    "TT": TT_PLAIN,
}

CODE_ORDER = ["TT_ADV", "TT_SPLIT_30_70", "LC_SIGHT", "LC_USANCE", "DP", "DA", "OA", REVIEW]

raw = pd.read_excel(SRC, sheet_name="buyers", dtype=object)["payment_terms_raw"]
variants = raw.value_counts()

rows, missing = [], []
for v, n in variants.items():
    key = v.strip().upper()
    if key not in RULES:
        missing.append(v)
        continue
    code, reason, conf = RULES[key]
    rows.append({"원래 표기": v, "표준 코드": code, "판단 근거(어느 단어로)": reason, "확신(높음/낮음)": conf,
                 "_n": n, "_key": key})

assert not missing, f"규칙 없는 표기: {missing}"
unused = set(RULES) - {r["_key"] for r in rows}
assert not unused, f"원본에 없는 규칙: {unused}"

out = pd.DataFrame(rows)
out["_o"] = out["표준 코드"].map(CODE_ORDER.index)
out = out.sort_values(["_o", "_key", "원래 표기"]).reset_index(drop=True)

assert set(HUMAN_OVERRIDES) <= set(RULES), "덮어쓰기 키가 RULES에 없음"
cols = ["표준 코드", "판단 근거(어느 단어로)", "확신(높음/낮음)"]
for key, vals in HUMAN_OVERRIDES.items():
    out.loc[out["_key"] == key, cols] = vals
print(f"사람 판단 반영: {out['_key'].isin(list(HUMAN_OVERRIDES)).sum()}행")

# 요약(콘솔)
print(f"원문 표기 {len(out)}종 / 정규화 {out['_key'].nunique()}종 / 행 {int(out['_n'].sum())}건")
summ = out.groupby("표준 코드", sort=False).agg(표기수=("원래 표기", "size"), 행수=("_n", "sum"))
print(summ.to_string())
print(out.groupby(["확신(높음/낮음)"]).agg(표기수=("원래 표기", "size"), 행수=("_n", "sum")).to_string())

# 앞뒤 공백도 원문 그대로 보이도록 모든 칸을 따옴표로 감싼다
out[["원래 표기", "표준 코드", "판단 근거(어느 단어로)", "확신(높음/낮음)"]].to_csv(
    OUT, index=False, encoding="utf-8-sig", quoting=csv.QUOTE_ALL)
print("saved:", OUT)
