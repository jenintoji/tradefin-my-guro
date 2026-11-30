"""1일차 A-2: Halden(가상) 연차보고서 재무 비율 계산.

원천: data/day1/reports/halden_fictional_annual_report.md 의 [H6] 손익계산서 · [H7] 재무상태표 · [H2] KPI.
단위: 재무표는 £'000, EBITDA·순차입금은 [H2]의 £m.
실행: uv run python scripts/d1_halden_ratios.py
"""

# [H6] 손익계산서 (£'000)
pl = {
    2026: dict(rev=86_420, cogs=68_790, gp=17_630, op=-920, fin=1_240, pbt=-2_160, net=-1_770),
    2025: dict(rev=92_950, cogs=71_570, gp=21_380, op=3_500, fin=980, pbt=2_520, net=1_890),
}
# [H7] 재무상태표 (£'000)
bs = {
    2026: dict(inv=19_450, tr=18_700, cash=1_140, ca=40_500, tp=16_580, cl=28_920,
               bank=8_370, tl=34_070, eq=21_110, intang=3_960),
    2025: dict(inv=19_860, tr=14_940, cash=2_860, ca=39_000, tp=12_160, cl=16_450,
               bank=9_000, tl=31_770, eq=22_880, intang=4_120),
}
# [H2] KPI (£m)
ebitda = {2026: 1.1, 2025: 5.5}


def pct(x):
    return f"{x * 100:.1f}%"


rows = []
for y in (2026, 2025):
    p, b = pl[y], bs[y]
    rows.append((y, {
        "매출총이익률 = 매출총이익/매출": pct(p["gp"] / p["rev"]),
        "영업이익률 = 영업손익/매출": pct(p["op"] / p["rev"]),
        "유동비율 = 유동자산/유동부채": f"{b['ca'] / b['cl']:.2f}x",
        "당좌비율 = (유동자산-재고)/유동부채": f"{(b['ca'] - b['inv']) / b['cl']:.2f}x",
        "부채비율 = 총부채/자본": pct(b["tl"] / b["eq"]),
        "순차입금(리스 제외) = 은행차입-현금 (£'000)": f"{b['bank'] - b['cash']:,}",
        "순차입금/EBITDA": f"{(b['bank'] - b['cash']) / 1000 / ebitda[y]:.2f}x",
        "EBITDA/금융비용": f"{ebitda[y] * 1000 / p['fin']:.2f}x",
        "매출채권회전일수 = 매출채권/매출*365": f"{b['tr'] / p['rev'] * 365:.1f}",
        "매입채무회전일수 = 매입채무/매출원가*365": f"{b['tp'] / p['cogs'] * 365:.1f}",
        "유형순자산 = 자본-무형·영업권 (£'000)": f"{b['eq'] - b['intang']:,}",
    }))

keys = list(rows[0][1].keys())
print("| 지표 | FY2026 | FY2025 |")
print("|---|---:|---:|")
for k in keys:
    print(f"| {k} | {rows[0][1][k]} | {rows[1][1][k]} |")

print()
print(f"매출 증감률: {pct((pl[2026]['rev'] - pl[2025]['rev']) / pl[2025]['rev'])}")
print(f"현금 증감률: {pct((bs[2026]['cash'] - bs[2025]['cash']) / bs[2025]['cash'])}")
print(f"60일 초과 연체채권 배수: {2.6 / 0.9:.2f}x  (Note 13, £m)")
print(f"60일 초과 연체 비중(순채권 기준): {pct(2.6 / 18.7)}  (총채권 18.7+0.4=19.1 기준 {pct(2.6 / 19.1)})")
print(f"RCF 한도 여유(6/30, 축소 후 한도 11.0 - 인출 8.4): £{11.0 - 8.4:.1f}m")
print(f"공급망금융 한도 초과분(이용 7.6 - 새 한도 3.0): £{7.6 - 3.0:.1f}m")
print(f"EBITDA 약정 갭(최소 2.5 - FY2026 1.1): £{2.5 - 1.1:.1f}m")
print(f"증자 후 자본(단순 합산): £{(bs[2026]['eq'] + 4_000):,}k")
