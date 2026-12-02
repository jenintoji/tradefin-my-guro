"""바이어 리스크 보드 첫 화면(v1)을 만든다.

입력: labs/day3/lab-d/buyer_board.csv (읽기만)
출력: workbench/day3/outputs/buyer_board.html (HTML 한 장 — 데이터 · CSS · JS 포함)
실행: uv run python scripts/board_page.py

- 모양 값은 맨 위 TOKENS 한 곳에만 둔다(workbench/day3/outputs/design.md 2절에서 옮김).
- 등급 규칙(선 t%): pd_30d >= t → C, >= t/2 → B, >= t/4 → A, 나머지 S (C부터 검사).
  부동소수 오차를 피하려고 pd_30d를 만분율 정수(bp)로 바꿔 정수끼리 비교한다.
- 같은 입력이면 같은 결과(시각 · 난수 없음).
"""
import html
import json
import math
import sys
from pathlib import Path

import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")

# ── 토큰: design.md 2절 그대로 ─────────────────────────────────────────
TOKENS = {
    # 색 6개
    "--color-bg": "#F5F6F8",
    "--color-surface": "#FFFFFF",
    "--color-border": "#DDE1E6",
    "--color-text": "#1A1F26",
    "--color-text-muted": "#59626E",
    "--color-accent": "#1F5E8C",
    # 등급 색 4개
    "--grade-s": "#1E7A46",
    "--grade-a": "#5B7614",
    "--grade-b": "#9A5A00",
    "--grade-c": "#B42318",
    # 글꼴 (숫자 tabular-nums는 .num 클래스에서 씀)
    "--font-sans": "'IBM Plex Sans KR', sans-serif",
    # 글자 크기 6단계
    "--fs-xs": "12px",
    "--fs-sm": "14px",
    "--fs-md": "16px",
    "--fs-lg": "20px",
    "--fs-xl": "28px",
    "--fs-2xl": "36px",
    # 간격(4의 배수)
    "--sp-1": "4px",
    "--sp-2": "8px",
    "--sp-3": "12px",
    "--sp-4": "16px",
    "--sp-6": "24px",
    "--sp-8": "32px",
    "--sp-12": "48px",
    # 모서리 · 그림자
    "--radius-sm": "4px",
    "--radius-md": "8px",
    "--shadow": "none",
}

CSV = Path("labs/day3/lab-d/buyer_board.csv")
OUT = Path("workbench/day3/outputs/buyer_board.html")
AS_OF = "2026-09-30"
BASE_LINE = 17  # 처음 위험 선(%)
GRADES = ["S", "A", "B", "C"]

# 국가코드 → 한글 이름 (scripts/d1_eda_prep.py 의 COUNTRY_KO 를 옮김)
COUNTRY_KO = {
    "ARE": "아랍에미리트", "BRA": "브라질", "CHN": "중국", "DEU": "독일", "EGY": "이집트",
    "GBR": "영국", "IDN": "인도네시아", "IND": "인도", "JPN": "일본", "MEX": "멕시코",
    "MYS": "말레이시아", "NGA": "나이지리아", "NLD": "네덜란드", "POL": "폴란드",
    "SAU": "사우디아라비아", "THA": "태국", "TUR": "튀르키예", "TWN": "대만",
    "USA": "미국", "VNM": "베트남",
}


# ── 계산 ────────────────────────────────────────────────────────────────
def grade_of(bp: int, line: int) -> str:
    """bp = pd_30d 만분율 정수, line = 위험 선(%) 정수. C부터 검사."""
    t = line * 100
    if bp >= t:
        return "C"
    if 2 * bp >= t:
        return "B"
    if 4 * bp >= t:
        return "A"
    return "S"


def money(v: float) -> str:
    return f"${v:,.0f}"


def signed_money(v: float) -> str:
    return ("+" if v >= 0 else "−") + money(abs(v))


def signed_int(v: int) -> str:
    return ("+" if v >= 0 else "−") + f"{abs(v)}"


def clean(v):
    """JSON용: NaN → None, numpy 수 → 파이썬 수."""
    if v is None:
        return None
    if isinstance(v, float) and math.isnan(v):
        return None
    if hasattr(v, "item"):
        v = v.item()
        if isinstance(v, float) and math.isnan(v):
            return None
    return v


def load() -> pd.DataFrame:
    df = pd.read_csv(CSV, encoding="utf-8-sig")
    df["bp"] = (df["pd_30d"] * 10000).round().astype(int)
    df["country_ko"] = df["country_code"].map(COUNTRY_KO)
    missing = df.loc[df["country_ko"].isna(), "country_code"].unique().tolist()
    if missing:
        print("한글 이름이 없는 국가코드(확인 필요):", missing)
        df["country_ko"] = df["country_ko"].fillna(df["country_code"])
    return df.sort_values(["pd_30d", "buyer_id"], ascending=[False, True]).reset_index(drop=True)


def summarize(df: pd.DataFrame, line: int) -> dict:
    g = df["bp"].map(lambda b: grade_of(b, line))
    total = int(df["open_ar_usd"].sum())
    by = {k: {"n": int((g == k).sum()), "ar": int(df.loc[g == k, "open_ar_usd"].sum())} for k in GRADES}
    c_reg = df.loc[g == "C"].groupby("region")["open_ar_usd"].sum()
    return {"grade": g, "total": total, "by": by, "c_region": {k: int(v) for k, v in c_reg.items()}}


# ── HTML ────────────────────────────────────────────────────────────────
CSS = """
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--color-bg);color:var(--color-text);font-family:var(--font-sans);font-size:var(--fs-md);line-height:1.5;word-break:keep-all}
.wrap{max-width:1280px;margin:0 auto;padding:var(--sp-12)}
.top{display:flex;justify-content:space-between;align-items:baseline;gap:var(--sp-4);flex-wrap:wrap}
h1{margin:0;font-size:var(--fs-xl);font-weight:600;line-height:1.3;color:var(--color-text)}
.asof{font-size:var(--fs-sm);font-weight:500;color:var(--color-text-muted)}
.lede{margin:var(--sp-1) 0 0;font-size:var(--fs-sm);color:var(--color-text-muted)}
section{margin-top:var(--sp-8)}
.card{background:var(--color-surface);border:1px solid var(--color-border);border-radius:var(--radius-md);padding:var(--sp-6);box-shadow:var(--shadow);min-width:0}
h2{margin:0;font-size:var(--fs-lg);font-weight:600;line-height:1.4;color:var(--color-text)}
.desc{margin:var(--sp-1) 0 var(--sp-6);font-size:var(--fs-sm);color:var(--color-text-muted)}
.num{font-variant-numeric:tabular-nums;white-space:nowrap}
.r{text-align:right}

.kpis{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:1px;background:var(--color-border);border:1px solid var(--color-border);border-radius:var(--radius-md);overflow:hidden}
.kpi{background:var(--color-surface);padding:var(--sp-6);min-width:0}
.kpi-label{font-size:var(--fs-sm);font-weight:500;letter-spacing:0.02em;color:var(--color-text-muted)}
.kpi-value{display:block;overflow:hidden;margin-top:var(--sp-1);font-size:var(--fs-2xl);font-weight:600;line-height:1.2;color:var(--color-text)}
.kpi-value.shrink{font-size:var(--fs-xl)}
.kpi-sub{margin-top:var(--sp-1);font-size:var(--fs-sm);color:var(--color-text-muted)}
.scope{margin-top:var(--sp-2);font-size:var(--fs-xs);color:var(--color-text-muted)}

.row2{display:grid;grid-template-columns:minmax(0,2fr) minmax(0,1fr);gap:var(--sp-6)}
.gbar{display:flex;height:var(--sp-6);border-radius:var(--radius-sm);overflow:hidden;background:var(--color-border)}
.gbar span{display:block;height:100%}
.bg-S{background:var(--grade-s)}
.bg-A{background:var(--grade-a)}
.bg-B{background:var(--grade-b)}
.bg-C{background:var(--grade-c)}
.legend{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:var(--sp-4);margin-top:var(--sp-4)}
.leg{display:flex;flex-direction:column;gap:var(--sp-1);min-width:0}
.leg-n{font-size:var(--fs-lg);font-weight:600;color:var(--color-text)}
.leg-ar{font-size:var(--fs-sm);color:var(--color-text-muted)}
.chip{display:inline-block;min-width:var(--sp-6);padding:0 var(--sp-2);border-radius:var(--radius-sm);color:var(--color-surface);font-size:var(--fs-sm);font-weight:600;line-height:var(--sp-6);text-align:center}

.line-head{display:flex;justify-content:space-between;align-items:baseline;gap:var(--sp-3)}
.line-label{font-size:var(--fs-sm);font-weight:500;color:var(--color-text-muted)}
.line-val{font-size:var(--fs-xl);font-weight:600;color:var(--color-accent)}
input[type=range]{width:100%;margin:var(--sp-4) 0 var(--sp-1);accent-color:var(--color-accent)}
.ends{display:flex;justify-content:space-between;font-size:var(--fs-xs);color:var(--color-text-muted)}
.delta{margin-top:var(--sp-4);font-size:var(--fs-sm);font-weight:500;color:var(--color-text)}
.rule{margin-top:var(--sp-2);font-size:var(--fs-xs);color:var(--color-text-muted)}

table{width:100%;border-collapse:collapse;font-size:var(--fs-sm)}
th{padding:var(--sp-2) var(--sp-3);border-bottom:1px solid var(--color-border);text-align:left;font-weight:500;white-space:nowrap;color:var(--color-text-muted)}
td{padding:var(--sp-3);border-bottom:1px solid var(--color-border);vertical-align:top;color:var(--color-text)}
tbody tr:last-child td{border-bottom:0}
th.r,td.r{text-align:right}
.bname{font-weight:500}
.cards{display:none;margin:0;padding:0;list-style:none}
.cards li{padding:var(--sp-3) 0;border-top:1px solid var(--color-border)}
.cards li:first-child{border-top:0;padding-top:0}
.c-top{display:flex;justify-content:space-between;align-items:flex-start;gap:var(--sp-3)}
.c-name{display:flex;align-items:flex-start;gap:var(--sp-2);min-width:0;font-weight:500;color:var(--color-text)}
.c-pd{font-weight:600;color:var(--color-text)}
.c-meta{display:flex;flex-wrap:wrap;gap:var(--sp-1) var(--sp-4);margin-top:var(--sp-1);font-size:var(--fs-sm);color:var(--color-text-muted)}
.c-sig{margin-top:var(--sp-1);font-size:var(--fs-sm);color:var(--color-text)}

.reg-row{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,4fr) auto;align-items:center;gap:var(--sp-4);padding:var(--sp-2) 0}
.reg-name{font-size:var(--fs-sm);font-weight:500;color:var(--color-text)}
.track{position:relative;height:var(--sp-4)}
.track span{position:absolute;top:0;bottom:0;left:0;border-radius:var(--radius-sm)}
.tot{background:var(--color-border)}
.cpart{background:var(--grade-c)}
.reg-val{text-align:right;font-size:var(--fs-sm);color:var(--color-text)}
.reg-c{font-size:var(--fs-xs);color:var(--color-text-muted)}
.reg-key{display:flex;flex-wrap:wrap;gap:var(--sp-4);margin-bottom:var(--sp-4);font-size:var(--fs-xs);color:var(--color-text-muted)}
.sw{display:inline-block;width:var(--sp-3);height:var(--sp-3);margin-right:var(--sp-1);border-radius:var(--radius-sm);vertical-align:-1px}

footer{margin-top:var(--sp-8);padding-top:var(--sp-4);border-top:1px solid var(--color-border);font-size:var(--fs-xs);color:var(--color-text-muted)}

@media (max-width:600px){
  .wrap{padding:var(--sp-6) var(--sp-4)}
  section{margin-top:var(--sp-6)}
  .card{padding:var(--sp-4)}
  .desc{margin-bottom:var(--sp-4)}
  .kpis{grid-template-columns:repeat(2,minmax(0,1fr))}
  .kpi{padding:var(--sp-4)}
  .kpi-value{font-size:var(--fs-xl)}
  .kpi-value.shrink{font-size:var(--fs-lg)}
  .row2{grid-template-columns:minmax(0,1fr);gap:var(--sp-6)}
  .legend{grid-template-columns:repeat(2,minmax(0,1fr))}
  table.top10{display:none}
  .cards{display:block}
  .reg-row{grid-template-columns:minmax(0,1fr) auto;gap:var(--sp-1) var(--sp-3)}
  .reg-row .track{grid-column:1 / -1;order:3}
}
"""

JS = """
(function(){
  var D = JSON.parse(document.getElementById('board-data').textContent);
  var B = D.buyers, BASE = D.base_line, TOTAL = D.total_ar, MAXR = D.max_region_ar;
  B.forEach(function(b){ b.bp = Math.round(b.pd * 10000); });
  function gradeOf(bp, line){ var t = line * 100;
    if (bp >= t) return 'C'; if (2 * bp >= t) return 'B'; if (4 * bp >= t) return 'A'; return 'S'; }
  function money(v){ return '$' + Math.round(Math.abs(v)).toLocaleString('en-US'); }
  function sgn(v){ return v >= 0 ? '+' : '\\u2212'; }
  function pct1(a, b){ return (b ? a / b * 100 : 0).toFixed(1) + '%'; }
  function $(id){ return document.getElementById(id); }
  function calc(line){
    var by = {S:{n:0,ar:0},A:{n:0,ar:0},B:{n:0,ar:0},C:{n:0,ar:0}}, reg = {}, g = {};
    B.forEach(function(b){ var k = gradeOf(b.bp, line); g[b.id] = k; by[k].n++; by[k].ar += b.ar;
      if (k === 'C') reg[b.region] = (reg[b.region] || 0) + b.ar; });
    return {by: by, reg: reg, g: g};
  }
  var base = calc(BASE);
  function fit(){
    document.querySelectorAll('.kpi-value').forEach(function(el){
      el.classList.remove('shrink');
      if (el.scrollWidth > el.clientWidth) el.classList.add('shrink');
    });
  }
  function render(line){
    var r = calc(line), c = r.by.C, n = B.length;
    $('line-val').textContent = line + '%';
    $('k-c-n').textContent = c.n + '곳';
    $('k-c-sub').textContent = 'C등급 · 위험 선 ' + line + '% 이상';
    $('k-c-ar').textContent = money(c.ar);
    $('k-c-pct').textContent = '전체 채권의 ' + pct1(c.ar, TOTAL);
    $('scope-line').textContent = line + '%';
    ['S','A','B','C'].forEach(function(k){
      $('seg-' + k).style.width = (r.by[k].n / n * 100) + '%';
      $('leg-n-' + k).textContent = r.by[k].n + '곳';
      $('leg-ar-' + k).textContent = money(r.by[k].ar);
    });
    $('gbar').setAttribute('aria-label', ['S','A','B','C'].map(function(k){ return k + ' ' + r.by[k].n + '곳'; }).join(', '));
    var dn = c.n - base.by.C.n, da = c.ar - base.by.C.ar;
    $('delta').textContent = '처음 ' + BASE + '%보다 C등급 ' + sgn(dn) + Math.abs(dn) + '곳 · ' + sgn(da) + money(da);
    document.querySelectorAll('[data-gid]').forEach(function(el){
      var k = r.g[el.getAttribute('data-gid')]; el.textContent = k; el.className = 'chip bg-' + k;
    });
    D.regions.forEach(function(rg, i){
      var ca = r.reg[rg.region] || 0;
      $('reg-c-' + i).style.width = (ca / MAXR * 100) + '%';
      $('reg-ct-' + i).textContent = 'C등급 ' + money(ca);
    });
    fit();
  }
  var s = $('line');
  s.addEventListener('input', function(){ render(parseInt(s.value, 10)); });
  window.addEventListener('resize', fit);
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(fit);
  render(parseInt(s.value, 10));
})();
"""

PAGE = """<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>바이어 리스크 한눈에</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans+KR:wght@400;500;600&amp;display=swap">
<style>
:root{
__ROOT__
}
__CSS__
</style>
</head>
<body>
<div class="wrap">

<header class="top">
  <h1>바이어 리스크 한눈에</h1>
  <span class="asof num">기준일 __ASOF__</span>
</header>
<p class="lede">(가상) 한빛정밀(주) 바이어 150곳 · 합성 데이터</p>

<section aria-label="핵심 지표">
  <div class="kpis">
    <div class="kpi">
      <div class="kpi-label">위험 바이어</div>
      <div class="kpi-value num" id="k-c-n">__K_C_N__</div>
      <div class="kpi-sub" id="k-c-sub">__K_C_SUB__</div>
    </div>
    <div class="kpi">
      <div class="kpi-label">C등급 채권</div>
      <div class="kpi-value num" id="k-c-ar">__K_C_AR__</div>
      <div class="kpi-sub num" id="k-c-pct">__K_C_PCT__</div>
    </div>
    <div class="kpi">
      <div class="kpi-label">전체 채권</div>
      <div class="kpi-value num">__K_TOT__</div>
      <div class="kpi-sub num">__K_TOT_N__</div>
    </div>
    <div class="kpi">
      <div class="kpi-label">연체 금액</div>
      <div class="kpi-value num">__K_OD__</div>
      <div class="kpi-sub num">__K_OD_N__</div>
    </div>
  </div>
  <p class="scope">바이어 150곳 · 기준일 __ASOF__ · 위험 선 <span id="scope-line" class="num">__LINE__%</span> 기준 · 금액은 미화(USD)</p>
</section>

<section class="row2">
  <div class="card">
    <h2>신호등 등급 분포</h2>
    <p class="desc">막대 폭은 곳 수 비율입니다. 아래 숫자는 등급별 곳 수와 채권 금액입니다.</p>
    <div class="gbar" id="gbar" role="img" aria-label="__GBAR_LABEL__">__GBAR__</div>
    <div class="legend">__LEGEND__</div>
  </div>
  <div class="card">
    <h2>위험 선</h2>
    <p class="desc">위험 점수(30일 안에 연체할 가능성)가 선 이상이면 C등급입니다.</p>
    <div class="line-head">
      <label class="line-label" for="line">지금 선</label>
      <span class="line-val num" id="line-val">__LINE__%</span>
    </div>
    <input type="range" id="line" min="5" max="30" step="1" value="__LINE__">
    <div class="ends num"><span>5%</span><span>30%</span></div>
    <p class="delta num" id="delta">__DELTA__</p>
    <p class="rule">선 이상 C · 선의 절반 이상 B · 선의 4분의 1 이상 A · 나머지 S</p>
  </div>
</section>

<section class="card">
  <h2>위험 상위 10</h2>
  <p class="desc">위험 점수가 높은 순서입니다. 위험 신호는 자료에 적힌 문장 그대로입니다.</p>
  <table class="top10">
    <thead><tr>
      <th>바이어</th><th>나라</th><th>등급</th><th class="r">위험 점수</th><th class="r">채권</th><th class="r">연체</th><th>위험 신호</th>
    </tr></thead>
    <tbody>
__ROWS__
    </tbody>
  </table>
  <ol class="cards">
__CARDS__
  </ol>
</section>

<section class="card">
  <h2>지역별 채권</h2>
  <p class="desc">지역별 채권 합계(큰 순서)와 그중 지금 C등급인 몫입니다.</p>
  <div class="reg-key"><span><span class="sw tot"></span>전체 채권</span><span><span class="sw cpart"></span>지금 C등급인 몫</span></div>
__REGIONS__
</section>

<footer>(가상) 합성 데이터 · 기준일 __ASOF__ · 위험 점수는 판단을 돕는 값이고 결정은 사람이 합니다</footer>

</div>
<script type="application/json" id="board-data">__DATA__</script>
<script>__JS__</script>
</body>
</html>
"""


def build(df: pd.DataFrame) -> tuple[str, dict]:
    s = summarize(df, BASE_LINE)
    g, total, by = s["grade"], s["total"], s["by"]
    n = len(df)
    c = by["C"]
    od_sum = int(df["overdue_usd"].sum())
    od_n = int((df["overdue_usd"] > 0).sum())

    regions = (
        df.groupby("region")["open_ar_usd"].sum().reset_index()
        .sort_values(["open_ar_usd", "region"], ascending=[False, True]).reset_index(drop=True)
    )
    max_r = int(regions["open_ar_usd"].max())

    e = html.escape
    gbar = "".join(
        f'<span class="bg-{k}" id="seg-{k}" style="width:{by[k]["n"] / n * 100:.4f}%"></span>' for k in GRADES
    )
    legend = "".join(
        f'<div class="leg"><span><span class="chip bg-{k}">{k}</span></span>'
        f'<span class="leg-n num" id="leg-n-{k}">{by[k]["n"]}곳</span>'
        f'<span class="leg-ar num" id="leg-ar-{k}">{money(by[k]["ar"])}</span></div>'
        for k in GRADES
    )

    top = df.head(10)
    rows, cards = [], []
    for i, b in top.iterrows():
        k = g[i]
        chip = f'<span class="chip bg-{k}" data-gid="{e(b.buyer_id)}">{k}</span>'
        pd_txt = f"{b.pd_30d * 100:.1f}%"
        rows.append(
            f'      <tr><td class="bname">{e(b.buyer_name)}</td><td>{e(b.country_ko)}</td><td>{chip}</td>'
            f'<td class="r num">{pd_txt}</td><td class="r num">{money(b.open_ar_usd)}</td>'
            f'<td class="r num">{money(b.overdue_usd)}</td><td>{e(b.signal_1)}</td></tr>'
        )
        cards.append(
            f'    <li><div class="c-top"><span class="c-name">{chip}<span>{e(b.buyer_name)}</span></span>'
            f'<span class="c-pd num">{pd_txt}</span></div>'
            f'<div class="c-meta"><span>{e(b.country_ko)}</span><span class="num">채권 {money(b.open_ar_usd)}</span>'
            f'<span class="num">연체 {money(b.overdue_usd)}</span></div>'
            f'<div class="c-sig">{e(b.signal_1)}</div></li>'
        )

    reg_html = []
    for i, r in regions.iterrows():
        ca = s["c_region"].get(r.region, 0)
        reg_html.append(
            f'  <div class="reg-row"><span class="reg-name">{e(r.region)}</span>'
            f'<div class="track"><span class="tot" style="width:{r.open_ar_usd / max_r * 100:.4f}%"></span>'
            f'<span class="cpart" id="reg-c-{i}" style="width:{ca / max_r * 100:.4f}%"></span></div>'
            f'<div class="reg-val"><div class="num">{money(r.open_ar_usd)}</div>'
            f'<div class="reg-c num" id="reg-ct-{i}">C등급 {money(ca)}</div></div></div>'
        )

    cols = ["buyer_id", "buyer_name", "country_ko", "region", "open_ar_usd", "overdue_usd", "pd_30d", "grade", "signal_1"]
    keys = ["id", "name", "country", "region", "ar", "od", "pd", "grade", "signal_1"]
    buyers = [{k: clean(rec[c_]) for k, c_ in zip(keys, cols)} for rec in df[cols].to_dict("records")]
    data = {
        "as_of": AS_OF,
        "base_line": BASE_LINE,
        "total_ar": total,
        "max_region_ar": max_r,
        "regions": [{"region": r.region, "ar": int(r.open_ar_usd)} for r in regions.itertuples()],
        "buyers": buyers,
    }
    data_json = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")

    root = "\n".join(f"  {k}: {v};" for k, v in TOKENS.items())
    rep = {
        "__ROOT__": root,
        "__CSS__": CSS.strip(),
        "__ASOF__": AS_OF,
        "__LINE__": str(BASE_LINE),
        "__K_C_N__": f"{c['n']}곳",
        "__K_C_SUB__": f"C등급 · 위험 선 {BASE_LINE}% 이상",
        "__K_C_AR__": money(c["ar"]),
        "__K_C_PCT__": f"전체 채권의 {c['ar'] / total * 100:.1f}%",
        "__K_TOT__": money(total),
        "__K_TOT_N__": f"{n}곳",
        "__K_OD__": money(od_sum),
        "__K_OD_N__": f"연체 있는 곳 {od_n}곳",
        "__GBAR_LABEL__": ", ".join(f"{k} {by[k]['n']}곳" for k in GRADES),
        "__GBAR__": gbar,
        "__LEGEND__": legend,
        "__DELTA__": f"처음 {BASE_LINE}%보다 C등급 {signed_int(0)}곳 · {signed_money(0)}",
        "__ROWS__": "\n".join(rows),
        "__CARDS__": "\n".join(cards),
        "__REGIONS__": "\n".join(reg_html),
        "__DATA__": data_json,
        "__JS__": JS.strip(),
    }
    page = PAGE
    for k, v in rep.items():
        page = page.replace(k, v)

    facts = {"by": by, "total": total, "c": c, "od_sum": od_sum, "od_n": od_n, "regions": regions, "c_region": s["c_region"]}
    return page, facts


def main() -> int:
    df = load()
    regraded = df["bp"].map(lambda b: grade_of(b, BASE_LINE))
    match = int((regraded == df["grade"]).sum())
    print(f"grade 열 일치({BASE_LINE}% 규칙으로 다시 매김): {match}/{len(df)}")
    if match != len(df):
        diff = df.loc[regraded != df["grade"], ["buyer_id", "pd_30d", "grade"]].assign(regraded=regraded)
        print(diff.to_string(index=False))
        print("일치하지 않아 HTML을 쓰지 않습니다.")
        return 1

    page, f = build(df)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(page, encoding="utf-8", newline="\n")

    by, total, c = f["by"], f["total"], f["c"]
    print("등급별 곳 수 · 채권:", " · ".join(f"{k} {by[k]['n']}곳 {money(by[k]['ar'])}" for k in GRADES))
    print(f"C등급 채권 {money(c['ar'])} / 전체 채권 {money(total)} ({c['ar'] / total * 100:.1f}%)")
    print(f"연체 금액 {money(f['od_sum'])} · 연체 있는 곳 {f['od_n']}곳")
    print("지역별 채권(큰 순서):", " · ".join(
        f"{r.region} {money(r.open_ar_usd)}(C {money(f['c_region'].get(r.region, 0))})" for r in f["regions"].itertuples()))
    print(f"썼습니다: {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
