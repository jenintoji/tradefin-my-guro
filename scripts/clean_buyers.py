"""2일차: buyers 시트 정제 — workbench/day2/rules/정제규칙.md 1~7칸을 코드로 옮긴 것.

실행: uv run python scripts/clean_buyers.py
입력(읽기만): data/checkpoints/d2_start.xlsx (buyers, fx_at_ref) · data/checkpoints/fx_krw_daily.csv
출력: workbench/day2/outputs/d2_buyers_clean.csv · workbench/day2/outputs/dq_report.md

규칙 문서에 없는 파생 열 정의(2026-12-01 사용자 확인):
- 구성비 분모 = 연령별 잔액 합계(ar_current~ar_91p). 분모 0이면 0.
- late_ratio · dispute_ratio 분모 = invoices_12m. 0건이면 0.
- dpd_trend = avg_dpd_last3m − avg_dpd_prev3m(양수 = 악화), avg_days_late = avg_days_late_12m. 빈칸은 유지.
"""
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")

SRC = Path("data/checkpoints/d2_start.xlsx")
FX_DAILY = Path("data/checkpoints/fx_krw_daily.csv")
OUT_DIR = Path("workbench/day2/outputs")
OUT_CSV = OUT_DIR / "d2_buyers_clean.csv"
OUT_MD = OUT_DIR / "dq_report.md"
REF_DATE = pd.Timestamp("2026-08-31")

AMT_COLS = ["ar_balance", "ar_current", "ar_1_30", "ar_31_60", "ar_61_90", "ar_91p"]
BUCKETS = AMT_COLS[1:]
FIN_FLAG_COLS = ["current_assets", "current_liabilities", "total_liabilities", "equity", "revenue"]
RATIO_COLS = ["current_ratio", "debt_to_equity", "dso_buyer", "op_margin"]

# 1. 통화 — 규칙 문서의 매핑(시트 map_ccy는 비어 있음)
CCY_MAP = {"USD": "USD", "usd": "USD", "US$": "USD",
           "EUR": "EUR", "euro": "EUR",
           "CNY": "CNY", "RMB": "CNY",
           "JPY": "JPY", "yen": "JPY"}
FX_CODE = {"USD": "USD", "EUR": "EUR", "CNY": "CNY", "JPY": "JPY100"}
FX_PER_UNIT = {"USD": 1, "EUR": 1, "CNY": 1, "JPY": 100}  # JPY100 = 100엔당 원화
DAILY_COL = {"USD": "usd_krw", "EUR": "eur_krw", "CNY": "cny_krw", "JPY": "jpy100_krw"}

OUT_COLS = ["buyer_id", "payment_method", "ccy_clean", "amt_num", "ar_balance_usd",
            "pct_current", "pct_ar_31p", "pct_91plus", "max_dpd", "avg_days_late",
            "late_ratio", "dpd_trend", "dispute_ratio", "current_ratio", "debt_to_equity",
            "dso_buyer", "op_margin", "fin_missing", "neg_equity", "country_risk",
            "crc_unclassified", "unit_flag", "fx_chg_30d", "fx_chg_30d_lag30", "late_30d"]


def to_number(v):
    """2. 숫자 변환: 공백 · 콤마 · 통화문자 제거, k = ×1,000. 실패하면 예외."""
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return np.nan
    if isinstance(v, (int, float, np.integer, np.floating)):
        return float(v)
    s = str(v).strip()
    mult = 1.0
    if s.lower().endswith("k"):
        mult, s = 1000.0, s[:-1]
    s = re.sub(r"[A-Za-z$]", "", s).replace(",", "").strip()
    if not re.fullmatch(r"-?\d+(\.\d+)?", s):
        raise ValueError(f"숫자로 바꿀 수 없는 값: {v!r}")
    return float(s) * mult


def safe_div(num, den, zero_value):
    out = num / den.replace(0, np.nan)
    return out.where(den != 0, zero_value)


def asof_rate(daily, date):
    """기준 날짜가 휴일이면 직전 관측일 값."""
    sub = daily.loc[:date]
    return sub.index[-1], sub.iloc[-1]


def main():
    raw = pd.read_excel(SRC, sheet_name="buyers", dtype=object)  # 글자 그대로
    fx_ref = pd.read_excel(SRC, sheet_name="fx_at_ref")
    daily = pd.read_csv(FX_DAILY, parse_dates=["date"]).set_index("date").sort_index()
    assert len(raw) == 150 and raw["buyer_id"].is_unique

    df = raw.copy()

    # 1. 통화
    stripped = df["currency"].astype(str).str.strip()
    unknown = sorted(set(stripped) - set(CCY_MAP))
    if unknown:
        raise SystemExit(f"[멈춤] 매핑에 없는 통화 표기: {unknown}")
    df["ccy_clean"] = stripped.map(CCY_MAP)

    # 2. 숫자 변환
    for c in AMT_COLS:
        df[c] = df[c].map(to_number)
    num_cols = ["max_dpd", "avg_days_late_12m", "invoices_12m", "late_invoices_12m",
                "dispute_cnt_12m", "avg_dpd_last3m", "avg_dpd_prev3m",
                "current_assets", "current_liabilities", "total_liabilities", "equity",
                "accounts_receivable", "revenue", "operating_income", "credit_limit_usd", "late_30d"]
    for c in num_cols:
        df[c] = pd.to_numeric(df[c], errors="raise")

    # 7-①. 기준일 환율로 USD 환산
    ref = fx_ref[pd.to_datetime(fx_ref["ref_date"]) == REF_DATE].set_index("ccy")
    assert set(FX_CODE.values()) <= set(ref.index), "fx_at_ref에 기준일 통화가 빠짐"
    usd_krw = ref.loc["USD", "krw_close"]
    to_usd = {c: ref.loc[FX_CODE[c], "krw_close"] / FX_PER_UNIT[c] / usd_krw for c in FX_CODE}
    df["usd_per_unit"] = df["ccy_clean"].map(to_usd)

    # 4. 단위 의심 (환산 후 판정)
    bal_usd_before = df["ar_balance"] * df["usd_per_unit"]
    df["unit_flag"] = (bal_usd_before > df["credit_limit_usd"] * 10).astype(int)
    df["amt_num"] = np.where(df["unit_flag"] == 1, df["ar_balance"] / 1000, df["ar_balance"])
    df["ar_balance_usd"] = df["amt_num"] * df["usd_per_unit"]

    # 파생: 잔액 구성비(분모 = 연령별 잔액 합계, 0이면 0)
    bucket_sum = df[BUCKETS].sum(axis=1)
    df["pct_current"] = safe_div(df["ar_current"], bucket_sum, 0.0)
    df["pct_ar_31p"] = safe_div(df[["ar_31_60", "ar_61_90", "ar_91p"]].sum(axis=1), bucket_sum, 0.0)
    df["pct_91plus"] = safe_div(df["ar_91p"], bucket_sum, 0.0)

    # 파생: 연체 · 분쟁 지표
    df["avg_days_late"] = df["avg_days_late_12m"]
    df["late_ratio"] = safe_div(df["late_invoices_12m"], df["invoices_12m"], 0.0)
    df["dispute_ratio"] = safe_div(df["dispute_cnt_12m"], df["invoices_12m"], 0.0)
    df["dpd_trend"] = df["avg_dpd_last3m"] - df["avg_dpd_prev3m"]

    # 3-①. 결측 플래그
    df["fin_missing"] = df[FIN_FLAG_COLS].isna().any(axis=1).astype(int)

    # 3-②. 비율 먼저 계산
    df["current_ratio"] = df["current_assets"] / df["current_liabilities"]
    df["debt_to_equity"] = df["total_liabilities"] / df["equity"]
    df["dso_buyer"] = df["accounts_receivable"] / df["revenue"] * 365
    df["op_margin"] = df["operating_income"] / df["revenue"]

    # 5. 자본잠식
    df["neg_equity"] = (df["equity"] <= 0).astype(int)  # 빈칸은 False → 0
    df.loc[df["neg_equity"] == 1, "debt_to_equity"] = np.nan

    # 3-③. 중위수 채우기(채우기 전 150행 기준), 자본잠식 D/E는 제외
    ratio_na_before = df[RATIO_COLS].isna().sum()
    medians = {c: df[c].median() for c in RATIO_COLS}
    for c in RATIO_COLS:
        fill_mask = df[c].isna()
        if c == "debt_to_equity":
            fill_mask &= df["neg_equity"] == 0
        df.loc[fill_mask, c] = medians[c]

    # 6. 국가위험
    crc = df["oecd_crc"].astype(str).str.strip()
    df["crc_unclassified"] = (crc == "-").astype(int)
    df["country_risk"] = pd.to_numeric(crc.where(crc != "-", "0"), errors="raise").astype(int)

    # 7-②③. 환율 변화
    chg = {c: ref.loc[FX_CODE[c], "chg_30d"] for c in FX_CODE}
    df["fx_chg_30d"] = df["ccy_clean"].map(chg)
    d30, r30 = asof_rate(daily, REF_DATE - pd.Timedelta(days=30))
    d60, r60 = asof_rate(daily, REF_DATE - pd.Timedelta(days=60))
    lag30 = {c: r30[DAILY_COL[c]] / r60[DAILY_COL[c]] - 1 for c in DAILY_COL}
    df["fx_chg_30d_lag30"] = df["ccy_clean"].map(lag30)

    # 출력
    out = df[OUT_COLS].copy()
    for c in ["max_dpd", "late_30d"]:
        out[c] = out[c].astype(int)

    # 검증
    checks = {
        "150행 · buyer_id 첫 열 · late_30d 마지막 열": len(out) == 150 and out.columns[0] == "buyer_id" and out.columns[-1] == "late_30d",
        "buyer_id 중복 없음": out["buyer_id"].is_unique,
        "ccy_clean 4종 이내": set(out["ccy_clean"]) <= {"USD", "EUR", "CNY", "JPY"},
        "amt_num · ar_balance_usd 빈칸 없음": out[["amt_num", "ar_balance_usd"]].notna().all().all(),
        "구성비 0~1": out[["pct_current", "pct_ar_31p", "pct_91plus"]].stack().between(0, 1).all(),
        "비율 3개 빈칸 없음": out[["current_ratio", "dso_buyer", "op_margin"]].notna().all().all(),
        "D/E 빈칸 = 자본잠식 행만": (out["debt_to_equity"].isna() == (out["neg_equity"] == 1)).all(),
        "환산 후 잔액 ≤ 한도×10": (out["ar_balance_usd"] <= df["credit_limit_usd"] * 10).all(),
        "late_30d 원본과 동일": (out["late_30d"].values == pd.to_numeric(raw["late_30d"]).values).all(),
    }
    failed = [k for k, ok in checks.items() if not ok]
    if failed:
        raise SystemExit(f"[멈춤] 검증 실패: {failed}")

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT_CSV, index=False, encoding="utf-8-sig")

    write_report(raw, df, out, medians, ratio_na_before, to_usd, chg, lag30, (d30, d60), checks)
    print(f"저장: {OUT_CSV} ({out.shape[0]}행 × {out.shape[1]}열)")
    print(f"저장: {OUT_MD}")


def fmt(x, nd=4):
    if isinstance(x, (float, np.floating)):
        return f"{x:,.{nd}f}"
    return f"{x:,}" if isinstance(x, (int, np.integer)) else str(x)


def write_report(raw, df, out, medians, ratio_na_before, to_usd, chg, lag30, lag_dates, checks):
    L = []
    L.append("# 데이터 품질 전·후 비교 — buyers 정제\n")
    L.append(f"- 입력(읽기만): `{SRC.as_posix()}` (buyers · fx_at_ref) · `{FX_DAILY.as_posix()}`")
    L.append("- 규칙: `workbench/day2/rules/정제규칙.md` 1~7칸 · 코드: `scripts/clean_buyers.py`")
    L.append(f"- 출력: `{OUT_CSV.as_posix()}` ({out.shape[0]}행 × {out.shape[1]}열) · 기준일 {REF_DATE.date()}\n")

    # 1. 타입 · 표기
    def str_cnt(s):
        return int(s.map(lambda v: isinstance(v, str)).sum())
    L.append("## 1. 표기 · 타입 (전 → 후)\n")
    L.append("| 항목 | 정제 전 | 정제 후 |")
    L.append("|---|---|---|")
    vc_b = raw["currency"].value_counts()
    vc_a = out["ccy_clean"].value_counts()
    L.append(f"| 통화 표기 종류 | {len(vc_b)}종 ({' · '.join(f'{k} {v}' for k, v in vc_b.items())}) | "
             f"{len(vc_a)}종 ({' · '.join(f'{k} {v}' for k, v in vc_a.items())}) |")
    for c in ["ar_balance", "ar_current", "ar_1_30"]:
        L.append(f"| `{c}` 문자 값 | {str_cnt(raw[c])}건 | 0건 (숫자) |")
    L.append(f"| `oecd_crc` 문자 `-` | {int((raw['oecd_crc'].astype(str) == '-').sum())}건 | "
             f"0건 (`country_risk` 정수, `crc_unclassified`=1 {int(out['crc_unclassified'].sum())}건) |\n")

    # 2. 문자 금액 변환 내역
    L.append("## 2. 문자 금액 변환 내역\n")
    L.append("| buyer_id | 열 | 원문 | 변환 값 |")
    L.append("|---|---|---|---|")
    for c in ["ar_balance", "ar_current", "ar_1_30"]:
        m = raw[c].map(lambda v: isinstance(v, str))
        for i in raw.index[m]:
            L.append(f"| {raw.at[i, 'buyer_id']} | `{c}` | `{raw.at[i, c]!r}` | {fmt(df.at[i, c], 2)} |")
    L.append("")

    # 3. 단위 의심
    L.append("## 3. 단위 의심 (USD 환산 잔액 > 한도 × 10)\n")
    L.append("| buyer_id | 통화 | 원 잔액 | 환산 잔액(USD, 보정 전) | 한도(USD) | 보정 후 amt_num | 보정 후 USD |")
    L.append("|---|---|---|---|---|---|---|")
    for i in df.index[df["unit_flag"] == 1]:
        L.append(f"| {df.at[i, 'buyer_id']} | {df.at[i, 'ccy_clean']} | {fmt(df.at[i, 'ar_balance'], 0)} | "
                 f"{fmt(df.at[i, 'ar_balance'] * df.at[i, 'usd_per_unit'], 0)} | {fmt(df.at[i, 'credit_limit_usd'], 0)} | "
                 f"{fmt(df.at[i, 'amt_num'], 0)} | {fmt(df.at[i, 'ar_balance_usd'], 0)} |")
    ratio = (out["ar_balance_usd"] / df["credit_limit_usd"])
    L.append(f"\n보정 후 잔액/한도 최대 = {ratio.max():.2f}배 ({out.loc[ratio.idxmax(), 'buyer_id']}).\n")

    # 4. 결측
    L.append("## 4. 결측 (전 → 후)\n")
    L.append("| 열 | 정제 전 빈칸 | 채운 값(중위수) | 정제 후 빈칸 |")
    L.append("|---|---|---|---|")
    for c in RATIO_COLS:
        L.append(f"| `{c}` | {int(ratio_na_before[c])} | {medians[c]:.4f} | {int(out[c].isna().sum())} |")
    for c in ["avg_days_late", "dpd_trend"]:
        L.append(f"| `{c}` (채우지 않음) | {int(out[c].isna().sum())} | — | {int(out[c].isna().sum())} |")
    L.append(f"\n- `fin_missing`=1: {int(out['fin_missing'].sum())}행 · `neg_equity`=1: "
             f"{int(out['neg_equity'].sum())}행 ({', '.join(out.loc[out['neg_equity'] == 1, 'buyer_id'])}) — 이 행의 `debt_to_equity`는 빈칸 유지.")
    L.append("- `debt_to_equity`의 '정제 전 빈칸'은 자본잠식으로 비운 2행을 포함합니다.\n")

    # 5. 환율
    L.append("## 5. 환율\n")
    L.append("| 통화 | 1단위 → USD | fx_chg_30d | fx_chg_30d_lag30 | 바이어 수 |")
    L.append("|---|---|---|---|---|")
    for c in ["USD", "EUR", "CNY", "JPY"]:
        L.append(f"| {c} | {to_usd[c]:.6f} | {chg[c]:.4f} | {lag30[c]:.4f} | {int((out['ccy_clean'] == c).sum())} |")
    L.append(f"\n- 환산: `fx_at_ref` {REF_DATE.date()} 행, 통화 `krw_close` ÷ 단위 ÷ USD `krw_close` (JPY는 100엔 단위).")
    L.append(f"- lag30: `fx_krw_daily.csv` {lag_dates[0].date()} ÷ {lag_dates[1].date()} − 1 (휴일이면 직전 관측일).\n")

    # 6. 결과 요약 · 검증
    L.append("## 6. 결과 열 요약\n")
    L.append("| 열 | 빈칸 | 최소 | 중위수 | 최대 |")
    L.append("|---|---|---|---|---|")
    for c in out.columns:
        if pd.api.types.is_numeric_dtype(out[c]):
            s = out[c]
            L.append(f"| `{c}` | {int(s.isna().sum())} | {s.min():,.4g} | {s.median():,.4g} | {s.max():,.4g} |")
        else:
            L.append(f"| `{c}` | {int(out[c].isna().sum())} | — | — | — ({out[c].nunique()}종) |")
    L.append("\n## 7. 자동 검증\n")
    L.append("| 점검 | 결과 |")
    L.append("|---|---|")
    for k, ok in checks.items():
        L.append(f"| {k} | {'통과' if ok else '실패'} |")
    L.append("\n## 8. 규칙 문서 외 정의 (2026-12-01 사용자 확인)\n")
    L.append("- 구성비 분모 = 연령별 잔액 합계, 분모 0이면 0. `late_ratio` · `dispute_ratio`는 인보이스 0건이면 0.")
    L.append("- `dpd_trend` = `avg_dpd_last3m` − `avg_dpd_prev3m`(양수 = 악화), `avg_days_late` = `avg_days_late_12m`. 빈칸은 유지.")
    L.append("- `amt_num` = 숫자 변환 · 단위 보정 후 잔액(청구 통화).")
    OUT_MD.write_text("\n".join(L) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
