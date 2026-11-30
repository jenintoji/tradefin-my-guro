"""1일차 EDA: 바이어 원본 → 분석용 표(메모리) 만들기.

사용: 노트북에서 `from scripts.d1_eda_prep import build_analysis_table`
단독 점검: uv run python scripts/d1_eda_prep.py

원본(data/day1/d1_buyers_raw.xlsx)과 코드표(workbench/day1/outputs/d1_code_table.csv)는 읽기만 한다.
정리 규칙은 d1_quality_report.md 진단 결과를 따른다.

정리 규칙
R1 중복: buyer_id 기준으로 첫 행만 남긴다(B047 완전 중복, B094 · B114 이름 표기만 다름) → 150행.
R2 국가: country_code(일관됨)를 기준 키로 쓰고, 표준 국가명(country_std)은 코드에서 다시 붙인다.
   원문 country 열은 그대로 둔다.
R3 결제조건: 코드표 '원래 표기'와 원문을 글자 그대로 맞춘다. 안 맞으면 앞뒤 공백 제거 + 대문자로 맞춘다.
   그래도 없으면 '미매핑'. 코드표는 사람이 확정한 판단(B085 → OA, 'TT' → TT_ADV)을 담고 있다.
R4 최장 연체일수: '90일' · '381 days'처럼 단위가 붙은 값은 숫자만 남긴다.
   '-' · '확인중'은 0이 아니다 → dpd_days 빈칸 + dpd_status '확인필요'.
R5 연체 바이어(is_overdue): dpd_days > 0. '확인필요' 바이어는 보수적으로 연체로 센다(사용자 결정, 2026-11-30).
R6 금액: 콤마 · 'USD ' 접두어 · 'k'(천) 표기는 숫자로 바꾼다. '약 ~' 어림값은 빈칸 + 원장 확인 표시.
R7 통화: USD/usd/US$ → USD, € → EUR, ¥ → JPY(일본 바이어라 추정, 확인 필요 표시).
"""
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "data/day1/d1_buyers_raw.xlsx"
CODE_TABLE = ROOT / "workbench/day1/outputs/d1_code_table.csv"

UNMAPPED = "미매핑"
DPD_UNKNOWN = "확인필요"

# R2: 국가코드 → 표준 국가명(한글)
COUNTRY_KO = {
    "ARE": "아랍에미리트", "BRA": "브라질", "CHN": "중국", "DEU": "독일", "EGY": "이집트",
    "GBR": "영국", "IDN": "인도네시아", "IND": "인도", "JPN": "일본", "MEX": "멕시코",
    "MYS": "말레이시아", "NGA": "나이지리아", "NLD": "네덜란드", "POL": "폴란드",
    "SAU": "사우디아라비아", "THA": "태국", "TUR": "튀르키예", "TWN": "대만",
    "USA": "미국", "VNM": "베트남",
}

# R7: 통화 표기 → ISO 4217
CURRENCY_MAP = {"USD": "USD", "usd": "USD", "US$": "USD", "EUR": "EUR", "€": "EUR",
                "JPY": "JPY", "¥": "JPY", "CNY": "CNY"}

# 표준 결제방식 7종 (보기 순서: 은행 보증·선수금 → 외상)
PAY_ORDER = ["TT_ADV", "TT_SPLIT_30_70", "LC_SIGHT", "LC_USANCE", "DP", "DA", "OA"]


def parse_dpd(v):
    """R4: 최장 연체일수 → (숫자 또는 None, 상태)."""
    if pd.isna(v):
        return None, DPD_UNKNOWN
    s = str(v).strip()
    m = re.fullmatch(r"(\d+)\s*(일|days?)?", s, flags=re.IGNORECASE)
    if m:
        return int(m.group(1)), "숫자"
    return None, DPD_UNKNOWN


def parse_amount(v):
    """R6: 금액 표기 → (숫자 또는 None, 메모)."""
    if pd.isna(v):
        return None, "빈칸"
    s = str(v).strip()
    if s.startswith("약"):
        return None, "어림값 — 원장 확인"
    s2 = re.sub(r"^USD\s*", "", s).replace(",", "")
    m = re.fullmatch(r"(\d+(?:\.\d+)?)\s*([kK])?", s2)
    if not m:
        return None, "변환 불가"
    num = float(m.group(1)) * (1000 if m.group(2) else 1)
    note = "k 약식 — 반올림 값" if m.group(2) else ("변환" if s2 != s else "")
    return num, note


def load_code_map():
    ct = pd.read_csv(CODE_TABLE, encoding="utf-8-sig", dtype=str, keep_default_na=False)
    exact = dict(zip(ct["원래 표기"], ct["표준 코드"]))
    norm = dict(zip(ct["원래 표기"].str.strip().str.upper(), ct["표준 코드"]))
    return exact, norm


def build_analysis_table():
    raw = pd.read_excel(SRC, sheet_name="buyers", dtype=str, keep_default_na=False, na_values=[""])
    df = raw.drop_duplicates(subset="buyer_id", keep="first").copy()  # R1

    df["country_std"] = df["country_code"].map(COUNTRY_KO)  # R2

    exact, norm = load_code_map()  # R3
    def to_code(v):
        if v in exact:
            return exact[v]
        return norm.get(str(v).strip().upper(), UNMAPPED)
    df["pay_code"] = df["payment_terms_raw"].map(to_code)

    dpd = df["max_dpd_days"].map(parse_dpd)  # R4
    df["dpd_days"] = pd.array([d[0] for d in dpd], dtype="Int64")
    df["dpd_status"] = [d[1] for d in dpd]
    df["is_overdue"] = (df["dpd_days"].fillna(0) > 0) | (df["dpd_status"] == DPD_UNKNOWN)  # R5

    for col in ["ar_balance", "overdue_amount"]:  # R6
        parsed = df[col].map(parse_amount)
        df[col + "_num"] = [p[0] for p in parsed]
        df[col + "_note"] = [p[1] for p in parsed]

    df["currency_std"] = df["ar_currency"].map(CURRENCY_MAP)  # R7
    df["currency_note"] = df["ar_currency"].map(lambda c: "¥ → JPY 추정, 확인 필요" if c == "¥" else "")

    return df.reset_index(drop=True)


if __name__ == "__main__":
    import sys
    sys.stdout.reconfigure(encoding="utf-8")
    t = build_analysis_table()
    print("행 수:", len(t), "/ 고유 buyer_id:", t["buyer_id"].nunique())
    print("미매핑 결제조건:", (t["pay_code"] == UNMAPPED).sum())
    print("국가명 누락:", t["country_std"].isna().sum())
    print("연체일 확인필요:", t.loc[t["dpd_status"] == DPD_UNKNOWN, "buyer_id"].tolist())
    print("연체 바이어:", int(t["is_overdue"].sum()))
