"""1일차: 바이어 원본(d1_buyers_raw.xlsx) 품질 진단 — 읽기 전용, 값을 고치지 않는다.

실행: uv run python scripts/d1_quality_check.py
결과 숫자는 workbench/day1/outputs/d1_quality_report.md 작성에 사용.
"""
import re
import sys

import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")
pd.set_option("display.width", 300)
pd.set_option("display.max_colwidth", 80)

SRC = "data/day1/d1_buyers_raw.xlsx"
DICT = "data/data_dictionary.xlsx"
REF_DATE = pd.Timestamp("2026-09-30")

df = pd.read_excel(SRC, sheet_name="buyers", dtype=object)  # 글자 그대로 읽기
df.index = df.index + 2  # 엑셀 행 번호(1행 = 머리글)


def show(title, obj):
    print(f"\n===== {title}")
    print(obj if not isinstance(obj, pd.DataFrame) else obj.to_string())


# 1) 열별 기본 프로파일
prof = pd.DataFrame({
    "python_types": df.apply(lambda s: s.dropna().map(lambda v: type(v).__name__).value_counts().to_dict()),
    "na": df.isna().sum(),
    "nunique": df.nunique(),
})
show("열별 프로파일", prof)

# 2) 앞뒤 공백
text_cols = [c for c in df.columns if df[c].map(lambda v: isinstance(v, str)).any()]
ws = {c: df.index[df[c].map(lambda v: isinstance(v, str) and v != v.strip())].tolist() for c in text_cols}
show("앞뒤 공백이 있는 행", {k: v for k, v in ws.items() if v})

# 3) 중복
show("완전 중복 행(모든 열 동일)", df[df.duplicated(keep=False)][["buyer_id", "buyer_name"]])
dup_id = df[df.duplicated("buyer_id", keep=False)].sort_values("buyer_id")
for bid, g in dup_id.groupby("buyer_id"):
    diff = [c for c in df.columns if g[c].astype(str).nunique() > 1]
    show(f"buyer_id 중복 {bid} (엑셀 행 {g.index.tolist()}) 서로 다른 열", g[["buyer_name"] + diff] if diff else "모든 열 동일")
show("buyer_name 중복", df[df.duplicated("buyer_name", keep=False)][["buyer_id", "buyer_name"]])
# 이름 대소문자·공백만 다른 중복
norm = df["buyer_name"].str.strip().str.upper()
show("이름 정규화 후 중복", df[norm.duplicated(keep=False)][["buyer_id", "buyer_name"]])

# 4) 숫자처럼 보이는 글자(숫자 열에 문자열로 들어간 값)
num_cols = ["ar_balance", "max_dpd_days", "overdue_amount", "pay_score", "oecd_crc",
            "revenue_usd_fy2025", "current_ratio_fy2025", "debt_to_equity_fy2025", "dso_fy2025", "op_margin_fy2025"]
rows = []
for c in num_cols:
    for i, v in df[c].items():
        if isinstance(v, str):
            rows.append((c, i, df.at[i, "buyer_id"], repr(v)))
show("숫자 열의 문자열 값", pd.DataFrame(rows, columns=["column", "excel_row", "buyer_id", "value"]))

# 5) 날짜 형식 분류
PATTERNS = [
    ("YYYY-MM-DD", r"^\d{4}-\d{2}-\d{2}$"),
    ("YYYY.M.D", r"^\d{4}\.\d{1,2}\.\d{1,2}$"),
    ("DD/MM/YYYY 또는 MM/DD/YYYY", r"^\d{2}/\d{2}/\d{4}$"),
    ("Mon D YYYY", r"^[A-Z][a-z]{2} \d{1,2} \d{4}$"),
]


def classify(v):
    if not isinstance(v, str):
        return f"비문자({type(v).__name__})"
    for name, p in PATTERNS:
        if re.match(p, v.strip()):
            return name
    return "기타"


fmt = df["since_date"].map(classify)
show("since_date 형식별 건수", fmt.value_counts())
for name in fmt.unique():
    show(f"예시 [{name}]", df.loc[fmt == name, "since_date"].head(3).tolist())
slash = df.loc[fmt.str.startswith("DD/MM"), "since_date"].str.strip()
a = slash.str.slice(0, 2).astype(int)
b = slash.str.slice(3, 5).astype(int)
show("슬래시 형식: 앞>12(일/월 확정)", slash[a > 12].tolist())
show("슬래시 형식: 뒤>12(월/일 확정)", slash[b > 12].tolist())
show("슬래시 형식: 둘 다 ≤12(모호)", slash[(a <= 12) & (b <= 12)].tolist())


def parse(v):
    v = v.strip()
    for f in ("%Y-%m-%d", "%Y.%m.%d", "%d/%m/%Y", "%b %d %Y"):
        try:
            return pd.to_datetime(v, format=f)
        except ValueError:
            pass
    return pd.NaT


parsed = df["since_date"].map(parse)
show("파싱 실패", df.loc[parsed.isna(), "since_date"].tolist())
show("기준일(2026-09-30) 이후 날짜(DD/MM 가정)", df.loc[parsed > REF_DATE, ["buyer_id", "since_date"]])
show("날짜 범위(DD/MM 가정)", (parsed.min(), parsed.max()))

# 6) 국가·코드·권역 일관성
show("country별 country_code", df.groupby("country")["country_code"].agg(lambda s: sorted(set(s))))
show("country_code별 region", df.groupby("country_code")["region"].agg(lambda s: sorted(set(s))))

# 7) 구분 열 일관성
show("segment × buyer_type", pd.crosstab(df["segment"], df["buyer_type"]))
show("industry × segment (NaN 포함)", pd.crosstab(df["industry"].fillna("<NaN>"), df["segment"]))
show("industry 결측 행", df.loc[df["industry"].isna(), ["buyer_id", "buyer_name", "segment", "buyer_type"]])

# 8) 통화
show("ar_currency 값", df["ar_currency"].map(repr).value_counts())
show("기호 통화 행의 국가", df.loc[df["ar_currency"].isin(["¥", "€", "US$"]), ["buyer_id", "country_code", "ar_currency"]])
show("통화 × 국가코드", pd.crosstab(df["country_code"], df["ar_currency"]))

# 9) 결제조건 매핑 커버리지(데이터 사전 payment_terms_map 기준)
pmap = pd.read_excel(DICT, sheet_name="payment_terms_map", header=2, dtype=object)
keys = set(pmap["raw_upper"].dropna().astype(str))
upper = df["payment_terms_raw"].str.strip().str.upper()
show("결제조건 표기 종류(원문) / TRIM·UPPER 후", (df["payment_terms_raw"].nunique(), upper.nunique()))
show("매핑표에 없는 표기", df.loc[~upper.isin(keys), ["buyer_id", "payment_terms_raw"]])
mapped = upper.map(dict(zip(pmap["raw_upper"], pmap["payment_method"])))
show("표준 코드 분포", mapped.value_counts(dropna=False))

# 10) 논리 점검(숫자로 읽히는 값만)
num = df[["ar_balance", "max_dpd_days", "overdue_amount"]].apply(pd.to_numeric, errors="coerce")
show("연체일>0 인데 연체금액=0", df.loc[(num.max_dpd_days > 0) & (num.overdue_amount == 0), ["buyer_id", "max_dpd_days", "overdue_amount"]])
show("연체금액>0 인데 연체일=0", df.loc[(num.max_dpd_days == 0) & (num.overdue_amount > 0), ["buyer_id", "max_dpd_days", "overdue_amount"]])
show("연체금액 > 잔액", df.loc[num.overdue_amount > num.ar_balance, ["buyer_id", "ar_balance", "overdue_amount", "ar_currency"]])
show("잔액 결측 행", df.loc[df["ar_balance"].isna(), ["buyer_id", "max_dpd_days", "overdue_amount"]])
show("잔액 상위 5", df.assign(n=num.ar_balance).nlargest(5, "n")[["buyer_id", "ar_balance", "ar_currency", "revenue_usd_fy2025"]])
show("pay_score 범위", (pd.to_numeric(df.pay_score).min(), pd.to_numeric(df.pay_score).max()))
show("oecd_crc '-' 인 국가", sorted(df.loc[df.oecd_crc.astype(str) == "-", "country_code"].unique()))
show("oecd_crc 숫자 국가", df.loc[df.oecd_crc.astype(str) != "-"].groupby("country_code")["oecd_crc"].agg(lambda s: sorted(set(s))))

# 11) 재무 요약문 ↔ 숫자 열
fin_cols = ["revenue_usd_fy2025", "current_ratio_fy2025", "debt_to_equity_fy2025", "dso_fy2025", "op_margin_fy2025"]
nr = df["fin_summary_text"].str.contains("not received")
show("'not received' 행수 / 그중 재무 5열 모두 빈칸", (nr.sum(), df.loc[nr, fin_cols].isna().all(axis=1).sum()))
show("revenue 빈칸인데 'not received' 아님", df.loc[df.revenue_usd_fy2025.isna() & ~nr, ["buyer_id", "fin_summary_text"]])
rev_txt = df["fin_summary_text"].str.extract(r"USD ([\d.]+)M")[0].astype(float)
rev_num = pd.to_numeric(df.revenue_usd_fy2025) / 1e6
bad = (rev_txt.round(1) != rev_num.round(1)) & rev_txt.notna() & rev_num.notna()
show("요약문 매출 ≠ 매출 열", df.loc[bad, ["buyer_id", "fin_summary_text", "revenue_usd_fy2025"]])
neg = df["fin_summary_text"].str.contains("equity is negative")
show("자본잠식 문구 행의 D/E", df.loc[neg, ["buyer_id", "debt_to_equity_fy2025"]])
show("D/E 음수 행", df.loc[pd.to_numeric(df.debt_to_equity_fy2025) < 0, ["buyer_id", "debt_to_equity_fy2025", "fin_summary_text"]])
nd = df["fin_summary_text"].str.contains("not disclosed")
show("'not disclosed' 행 / 그중 일부 재무열 빈칸", (nd.sum(), df.loc[nd, fin_cols].isna().any(axis=1).sum()))
show("재무열 일부 빈칸인데 문구 없음",
     df.loc[df[fin_cols].isna().any(axis=1) & ~nd & ~nr, ["buyer_id"] + fin_cols])
