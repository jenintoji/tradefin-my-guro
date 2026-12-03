"""바이어 리스크 보드 — 레퍼런스(ref1 · ref2) 분위기판.

입력: labs/day3/lab-d/buyer_board.csv (읽기만)
출력: workbench/day3/outputs/buyer_board_ref.html
실행: uv run python scripts/board_page_ref.py

- 숫자 계산은 scripts/board_page.py 의 함수(load · summarize · grade_of · money)를 그대로 불러 쓴다.
  그래서 v1(buyer_board.html)과 숫자가 다를 수 없다.
- 모양: 머리는 ref2(짙은 파랑 구름 배경 · 큰 제목 · 반투명 카드 · 알약 단추),
  아래 대시보드는 ref1(먹색 패널 · 분홍 강조 1색 · 회색 막대 + 분홍 막대).
- 레퍼런스의 로고 · 사진 · 영어 문구는 가져오지 않는다.
- 대비(4.5 : 1)는 이 스크립트가 토큰으로 계산해 출력한다(반투명 색은 가장 밝은 바탕에 섞어 계산).
"""
import html
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import board_page as bp  # noqa: E402  — 계산 함수 재사용

OUT = Path("workbench/day3/outputs/buyer_board_ref.html")

# ── 토큰(레퍼런스 분위기판) ────────────────────────────────────────────
TOKENS = {
    # ref1: 먹색 대시보드
    "--color-bg": "#15141B",
    "--color-surface": "#1D1C25",
    "--color-surface-2": "#25242F",
    "--color-border": "#34333F",
    "--color-text": "#F4F4F7",
    "--color-text-muted": "#A6A5B2",
    "--color-accent": "#FF4D7D",       # ref1 분홍 강조 1색
    "--color-bar": "#E6E6EC",          # ref1 흰 회색 막대
    "--color-on-light": "#15141B",     # 밝은 면(알약 단추 · 등급 칩) 위 글자
    # ref2: 짙은 파랑 머리
    "--hero-base": "#0A2463",
    "--hero-light": "#1C4DB3",
    "--hero-dark": "#05143A",
    "--hero-text": "#FFFFFF",
    "--hero-muted": "rgba(255,255,255,0.86)",
    "--glass-bg": "rgba(255,255,255,0.08)",
    "--glass-border": "rgba(255,255,255,0.22)",
    "--glass-blur": "14px",
    # 등급 색(어두운 바탕에서 읽히게) — C는 강조 분홍과 같은 색
    "--grade-s": "#3CCB7F",
    "--grade-a": "#B5D334",
    "--grade-b": "#F5A524",
    "--grade-c": "#FF4D7D",
    # 글꼴
    "--font-sans": "'IBM Plex Sans KR', sans-serif",
    # 글자 크기
    "--fs-xs": "12px",
    "--fs-sm": "14px",
    "--fs-md": "16px",
    "--fs-lg": "20px",
    "--fs-xl": "28px",
    "--fs-2xl": "36px",
    "--fs-hero": "clamp(40px, 9vw, 96px)",
    # 간격
    "--sp-1": "4px",
    "--sp-2": "8px",
    "--sp-3": "12px",
    "--sp-4": "16px",
    "--sp-6": "24px",
    "--sp-8": "32px",
    "--sp-12": "48px",
    "--sp-16": "64px",
    # 모서리
    "--radius-sm": "4px",
    "--radius-md": "12px",
    "--radius-hero": "24px",
    "--radius-pill": "999px",
    "--tap": "44px",
}

# ── 대비 계산 ──────────────────────────────────────────────────────────
def _rgb(v: str):
    v = v.strip()
    if v.startswith("#"):
        return tuple(int(v[i:i + 2], 16) for i in (1, 3, 5)), 1.0
    nums = v[v.index("(") + 1:v.index(")")].split(",")
    return tuple(int(x) for x in nums[:3]), float(nums[3])


def _over(fg: str, bg_rgb):
    (r, g, b), a = _rgb(fg)
    return tuple(round(a * c + (1 - a) * d) for c, d in zip((r, g, b), bg_rgb))


def _lum(rgb):
    def ch(c):
        s = c / 255
        return s / 12.92 if s <= 0.04045 else ((s + 0.055) / 1.055) ** 2.4
    r, g, b = (ch(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def _ratio(a, b):
    x, y = sorted((_lum(a), _lum(b)), reverse=True)
    return (x + 0.05) / (y + 0.05)


def contrast_rows():
    T = TOKENS
    solid = lambda k: _rgb(T[k])[0]  # noqa: E731
    hero_light = solid("--hero-light")
    glass_on_light = _over(T["--glass-bg"], hero_light)  # 가장 밝은 머리 위 반투명 카드
    rows = [
        ("본문 글자 / 페이지", T["--color-text"], solid("--color-text"), solid("--color-bg")),
        ("본문 · KPI 숫자 / 패널", T["--color-text"], solid("--color-text"), solid("--color-surface")),
        ("보조 글자 · 표 머리 / 패널", T["--color-text-muted"], solid("--color-text-muted"), solid("--color-surface")),
        ("보조 글자 · 바닥글 / 페이지", T["--color-text-muted"], solid("--color-text-muted"), solid("--color-bg")),
        ("슬라이더 값(분홍) / 패널", T["--color-accent"], solid("--color-accent"), solid("--color-surface")),
        ("등급 칩 S(어두운 글자)", T["--color-on-light"], solid("--color-on-light"), solid("--grade-s")),
        ("등급 칩 A(어두운 글자)", T["--color-on-light"], solid("--color-on-light"), solid("--grade-a")),
        ("등급 칩 B(어두운 글자)", T["--color-on-light"], solid("--color-on-light"), solid("--grade-b")),
        ("등급 칩 C(어두운 글자)", T["--color-on-light"], solid("--color-on-light"), solid("--grade-c")),
        ("머리 제목 / 가장 밝은 파랑", T["--hero-text"], solid("--hero-text"), hero_light),
        ("머리 설명 / 가장 밝은 파랑", T["--hero-muted"], _over(T["--hero-muted"], hero_light), hero_light),
        ("KPI 숫자 / 반투명 카드(밝은 쪽)", T["--hero-text"], solid("--hero-text"), glass_on_light),
        ("KPI 라벨 · 설명 / 반투명 카드(밝은 쪽)", T["--hero-muted"], _over(T["--hero-muted"], glass_on_light), glass_on_light),
        ("알약 단추 글자 / 흰 단추", T["--color-on-light"], solid("--color-on-light"), solid("--hero-text")),
    ]
    return [(name, fgv, _ratio(fg, bg)) for name, fgv, fg, bg in rows]


# ── HTML ────────────────────────────────────────────────────────────────
NOISE = (
    "url(\"data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='180' height='180'>"
    "<filter id='n'><feTurbulence type='fractalNoise' baseFrequency='0.85' numOctaves='2' stitchTiles='stitch'/>"
    "<feColorMatrix values='0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  0 0 0 0.07 0'/></filter>"
    "<rect width='100%' height='100%' filter='url(%23n)'/></svg>\")"
)

CSS = """
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%;scroll-behavior:smooth}
body{margin:0;background:var(--color-bg);color:var(--color-text);font-family:var(--font-sans);font-size:var(--fs-md);line-height:1.5;word-break:keep-all}
a{color:inherit}
.num{font-variant-numeric:tabular-nums;white-space:nowrap}
.r{text-align:right}
.wrap{max-width:1280px;margin:0 auto;padding:var(--sp-4)}
.ico{width:14px;height:14px;flex:none;stroke:currentColor;fill:none;stroke-width:2;stroke-linecap:round;stroke-linejoin:round}

/* ── ref2: 머리 ── */
.hero{position:relative;overflow:hidden;border-radius:var(--radius-hero);padding:var(--sp-6) var(--sp-12) var(--sp-12);
  background-color:var(--hero-base);color:var(--hero-text);
  background-image:__NOISE__,
    radial-gradient(55% 60% at 18% 30%, var(--hero-light) 0%, transparent 70%),
    radial-gradient(45% 55% at 85% 75%, var(--hero-light) 0%, transparent 72%),
    radial-gradient(40% 45% at 62% 18%, var(--hero-dark) 0%, transparent 70%),
    radial-gradient(35% 40% at 30% 85%, var(--hero-dark) 0%, transparent 70%)}
.nav{display:flex;align-items:center;justify-content:space-between;gap:var(--sp-4)}
.brand{font-size:var(--fs-sm);font-weight:600;color:var(--hero-text)}
.navlinks{display:flex;gap:var(--sp-6);font-size:var(--fs-sm);color:var(--hero-muted)}
.navlinks a{text-decoration:none;color:var(--hero-muted)}
.navlinks a:hover{color:var(--hero-text)}
.pill{display:inline-flex;align-items:center;justify-content:center;gap:var(--sp-2);min-height:var(--tap);padding:0 var(--sp-6);border-radius:var(--radius-pill);font-size:var(--fs-md);font-weight:600;text-decoration:none;white-space:nowrap}
.pill-light{background:var(--hero-text);color:var(--color-on-light)}
.pill-glass{background:var(--glass-bg);border:1px solid var(--glass-border);color:var(--hero-text);-webkit-backdrop-filter:blur(var(--glass-blur));backdrop-filter:blur(var(--glass-blur))}
.pill-sm{min-height:36px;padding:0 var(--sp-4);font-size:var(--fs-sm)}
.hero-body{text-align:center;padding-top:var(--sp-16)}
.hero h1{margin:0;font-size:var(--fs-hero);font-weight:700;line-height:1.05;letter-spacing:-0.035em;color:var(--hero-text)}
.hero-sub{margin:var(--sp-6) auto 0;max-width:640px;font-size:var(--fs-lg);line-height:1.6;color:var(--hero-muted)}
.hero-sub b{font-weight:600;color:var(--hero-text)}
.glass{margin:var(--sp-12) auto 0;max-width:960px;text-align:left;background:var(--glass-bg);border:1px solid var(--glass-border);border-radius:var(--radius-md);
  -webkit-backdrop-filter:blur(var(--glass-blur));backdrop-filter:blur(var(--glass-blur))}
.kpis{display:grid;grid-template-columns:repeat(4,minmax(0,1fr))}
.kpi{padding:var(--sp-6);min-width:0;border-left:1px solid var(--glass-border)}
.kpi:first-child{border-left:0}
.kpi-label{font-size:var(--fs-xs);font-weight:500;letter-spacing:0.08em;color:var(--hero-muted)}
.kpi-value{display:block;overflow:hidden;margin-top:var(--sp-2);font-size:var(--fs-2xl);font-weight:600;line-height:1.15;color:var(--hero-text)}
.kpi-value.shrink{font-size:var(--fs-xl)}
.kpi-sub{margin-top:var(--sp-1);font-size:var(--fs-sm);color:var(--hero-muted)}
.ctas{display:flex;justify-content:center;flex-wrap:wrap;gap:var(--sp-3);margin-top:var(--sp-8)}
.checks{display:flex;justify-content:center;flex-wrap:wrap;gap:var(--sp-2) var(--sp-6);margin:var(--sp-6) 0 0;padding:0;list-style:none;font-size:var(--fs-sm);color:var(--hero-muted)}
.checks li{display:inline-flex;align-items:center;gap:var(--sp-2)}

/* ── ref1: 먹색 대시보드 ── */
section.block{margin-top:var(--sp-4)}
.panel{background:var(--color-surface);border:1px solid var(--color-border);border-radius:var(--radius-md);padding:var(--sp-8);min-width:0}
.eyebrow{font-size:var(--fs-xs);font-weight:500;letter-spacing:0.08em;color:var(--color-text-muted)}
h2{margin:var(--sp-1) 0 0;font-size:var(--fs-lg);font-weight:600;line-height:1.4;color:var(--color-text)}
.desc{margin:var(--sp-1) 0 var(--sp-6);font-size:var(--fs-sm);color:var(--color-text-muted)}
.row2{display:grid;grid-template-columns:minmax(0,2fr) minmax(0,1fr);gap:var(--sp-4)}
.gbar{display:flex;height:var(--sp-3);border-radius:var(--radius-pill);overflow:hidden;background:var(--color-border)}
.gbar span{display:block;height:100%}
.bg-S{background:var(--grade-s)}
.bg-A{background:var(--grade-a)}
.bg-B{background:var(--grade-b)}
.bg-C{background:var(--grade-c)}
.legend{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));margin-top:var(--sp-6);border-top:1px solid var(--color-border)}
.leg{display:flex;flex-direction:column;gap:var(--sp-1);min-width:0;padding:var(--sp-4) var(--sp-4) 0;border-left:1px solid var(--color-border)}
.leg:first-child{border-left:0;padding-left:0}
.leg-n{font-size:var(--fs-xl);font-weight:600;line-height:1.2;color:var(--color-text)}
.leg-ar{font-size:var(--fs-sm);color:var(--color-text-muted)}
.chip{display:inline-block;min-width:var(--sp-6);padding:0 var(--sp-2);border-radius:var(--radius-sm);color:var(--color-on-light);font-size:var(--fs-sm);font-weight:700;line-height:var(--sp-6);text-align:center}

.line-head{display:flex;justify-content:space-between;align-items:baseline;gap:var(--sp-3)}
.line-val{font-size:var(--fs-2xl);font-weight:600;line-height:1.1;color:var(--color-accent)}
input[type=range]{width:100%;height:var(--tap);margin:var(--sp-2) 0 0;accent-color:var(--color-accent);background:transparent}
.ends{display:flex;justify-content:space-between;font-size:var(--fs-xs);color:var(--color-text-muted)}
.delta{margin:var(--sp-4) 0 0;padding:var(--sp-3) var(--sp-4);border-radius:var(--radius-sm);background:var(--color-surface-2);font-size:var(--fs-sm);font-weight:500;color:var(--color-text)}
.rule{margin:var(--sp-3) 0 0;font-size:var(--fs-xs);color:var(--color-text-muted)}

table{width:100%;border-collapse:collapse;font-size:var(--fs-sm)}
th{padding:var(--sp-2) var(--sp-3);border-bottom:1px solid var(--color-border);text-align:left;font-size:var(--fs-xs);font-weight:500;letter-spacing:0.06em;white-space:nowrap;color:var(--color-text-muted)}
td{padding:var(--sp-4) var(--sp-3);border-bottom:1px solid var(--color-border);vertical-align:top;color:var(--color-text)}
tbody tr:last-child td{border-bottom:0}
tbody tr:hover td{background:var(--color-surface-2)}
th.r,td.r{text-align:right}
.rank{color:var(--color-text-muted)}
.bname{font-weight:500}
.cards{display:none;margin:0;padding:0;list-style:none}
.cards li{padding:var(--sp-4) 0;border-top:1px solid var(--color-border)}
.cards li:first-child{border-top:0;padding-top:0}
.c-top{display:flex;justify-content:space-between;align-items:flex-start;gap:var(--sp-3)}
.c-name{display:flex;align-items:flex-start;gap:var(--sp-2);min-width:0;font-weight:500;color:var(--color-text)}
.c-pd{font-weight:600;color:var(--color-text)}
.c-meta{display:flex;flex-wrap:wrap;gap:var(--sp-1) var(--sp-4);margin-top:var(--sp-2);font-size:var(--fs-sm);color:var(--color-text-muted)}
.c-meta b{font-weight:500;color:var(--color-text)}
.c-sig{margin-top:var(--sp-1);font-size:var(--fs-sm);color:var(--color-text)}

.chart{position:relative}
.reg-row{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,4fr) auto;align-items:center;gap:var(--sp-4);padding:var(--sp-3) 0;border-bottom:1px dashed var(--color-border)}
.reg-row:last-child{border-bottom:0}
.reg-name{font-size:var(--fs-sm);font-weight:500;color:var(--color-text)}
.track{position:relative;height:var(--sp-6)}
.track span{position:absolute;top:0;bottom:0;left:0;border-radius:var(--radius-sm)}
.tot{background:var(--color-bar)}
.cpart{background:var(--grade-c)}
.reg-val{text-align:right;font-size:var(--fs-sm);color:var(--color-text)}
.reg-c{font-size:var(--fs-xs);color:var(--color-text-muted)}
.reg-key{display:flex;flex-wrap:wrap;gap:var(--sp-4);margin-bottom:var(--sp-2);font-size:var(--fs-xs);color:var(--color-text-muted)}
.sw{display:inline-block;width:var(--sp-3);height:var(--sp-3);margin-right:var(--sp-1);border-radius:var(--radius-sm);vertical-align:-1px}

footer{margin:var(--sp-6) 0 var(--sp-4);padding-top:var(--sp-4);border-top:1px solid var(--color-border);font-size:var(--fs-xs);color:var(--color-text-muted)}

@media (max-width:760px){
  .navlinks{display:none}
  .hero{padding:var(--sp-4) var(--sp-4) var(--sp-8);border-radius:var(--radius-md)}
  .hero-body{padding-top:var(--sp-8)}
  .hero-sub{font-size:var(--fs-md)}
  .glass{margin-top:var(--sp-8)}
  .kpis{grid-template-columns:repeat(2,minmax(0,1fr))}
  .kpi{padding:var(--sp-4)}
  .kpi:nth-child(3){border-left:0}
  .kpi:nth-child(n+3){border-top:1px solid var(--glass-border)}
  .kpi-value{font-size:var(--fs-xl)}
  .kpi-value.shrink{font-size:var(--fs-lg)}
  .ctas .pill{flex:1 1 100%}
  .checks{justify-content:flex-start;flex-direction:column;align-items:flex-start;padding-left:var(--sp-2)}
  .panel{padding:var(--sp-4)}
  .row2{grid-template-columns:minmax(0,1fr)}
  .legend{grid-template-columns:repeat(2,minmax(0,1fr))}
  .leg:nth-child(3){border-left:0;padding-left:0}
  .leg:nth-child(n+3){border-top:1px solid var(--color-border);margin-top:var(--sp-4)}
  .leg-n{font-size:var(--fs-lg)}
  table.top10{display:none}
  .cards{display:block}
  .reg-row{grid-template-columns:minmax(0,1fr) auto;gap:var(--sp-2) var(--sp-3)}
  .reg-row .track{grid-column:1 / -1;order:3;height:var(--sp-3)}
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
    $('h-c-n').textContent = c.n + '곳';
    $('h-c-ar').textContent = money(c.ar);
    $('h-line').textContent = line + '%';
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

ICON_CHECK = '<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg>'
ICON_ARROW = '<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6"/></svg>'
ICON_DOWN = '<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M6 9l6 6 6-6"/></svg>'

PAGE = """<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>바이어 리스크 한눈에</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans+KR:wght@400;500;600;700&amp;display=swap">
<style>
:root{
__ROOT__
}
__CSS__
</style>
</head>
<body>
<div class="wrap">

<header class="hero">
  <div class="nav">
    <span class="brand">(가상) 한빛정밀 채권관리팀</span>
    <nav class="navlinks" aria-label="구역 바로가기">
      <a href="#grades">등급 분포</a><a href="#top10">위험 상위 10</a><a href="#regions">지역별 채권</a>
    </nav>
    <span class="pill pill-light pill-sm num">기준일 __ASOF__</span>
  </div>

  <div class="hero-body">
    <h1>바이어 리스크 한눈에</h1>
    <p class="hero-sub">(가상) 한빛정밀(주) 바이어 <b class="num">150곳</b> 가운데<br>
      위험 선 <b class="num" id="h-line">__LINE__%</b> 기준 C등급은 <b class="num" id="h-c-n">__K_C_N__</b>, 물린 채권은 <b class="num" id="h-c-ar">__K_C_AR__</b>입니다.</p>

    <div class="glass">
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
    </div>

    <div class="ctas">
      <a class="pill pill-light" href="#top10">이번 주 전화할 10곳 __ARROW__</a>
      <a class="pill pill-glass" href="#line-card">위험 선 움직여 보기 __DOWN__</a>
    </div>
    <ul class="checks">
      <li>__CHECK__바이어 150곳 · 합성 데이터</li>
      <li>__CHECK__금액은 미화(USD)</li>
      <li>__CHECK__<span>위험 선 <span id="scope-line" class="num">__LINE__%</span> 기준</span></li>
    </ul>
  </div>
</header>

<section class="block row2" id="grades">
  <div class="panel">
    <div class="eyebrow">등급 분포</div>
    <h2>신호등 등급 분포</h2>
    <p class="desc">막대 폭은 곳 수 비율입니다. 아래 숫자는 등급별 곳 수와 채권 금액입니다.</p>
    <div class="gbar" id="gbar" role="img" aria-label="__GBAR_LABEL__">__GBAR__</div>
    <div class="legend">__LEGEND__</div>
  </div>
  <div class="panel" id="line-card">
    <div class="eyebrow">시나리오</div>
    <div class="line-head">
      <h2><label for="line">위험 선</label></h2>
      <span class="line-val num" id="line-val">__LINE__%</span>
    </div>
    <p class="desc">위험 점수(30일 안에 연체할 가능성)가 선 이상이면 C등급입니다.</p>
    <input type="range" id="line" min="5" max="30" step="1" value="__LINE__">
    <div class="ends num"><span>5%</span><span>30%</span></div>
    <p class="delta num" id="delta">__DELTA__</p>
    <p class="rule">선 이상 C · 선의 절반 이상 B · 선의 4분의 1 이상 A · 나머지 S</p>
  </div>
</section>

<section class="block panel" id="top10">
  <div class="eyebrow">이번 주 연락</div>
  <h2>위험 상위 10</h2>
  <p class="desc">위험 점수가 높은 순서입니다. 위험 신호는 자료에 적힌 문장 그대로입니다.</p>
  <table class="top10">
    <thead><tr>
      <th>순위</th><th>바이어</th><th>나라</th><th>등급</th><th class="r">위험 점수</th><th class="r">채권</th><th class="r">연체</th><th>위험 신호</th>
    </tr></thead>
    <tbody>
__ROWS__
    </tbody>
  </table>
  <ol class="cards">
__CARDS__
  </ol>
</section>

<section class="block panel" id="regions">
  <div class="eyebrow">지역</div>
  <h2>지역별 채권</h2>
  <p class="desc">지역별 채권 합계(큰 순서)와 그중 지금 C등급인 몫입니다.</p>
  <div class="reg-key"><span><span class="sw tot"></span>전체 채권</span><span><span class="sw cpart"></span>지금 C등급인 몫</span></div>
  <div class="chart">
__REGIONS__
  </div>
</section>

<footer>(가상) 합성 데이터 · 기준일 __ASOF__ · 위험 점수는 판단을 돕는 값이고 결정은 사람이 합니다</footer>

</div>
<script type="application/json" id="board-data">__DATA__</script>
<script>__JS__</script>
</body>
</html>
"""


def build(df) -> tuple[str, dict]:
    s = bp.summarize(df, bp.BASE_LINE)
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
    money = bp.money

    gbar = "".join(
        f'<span class="bg-{k}" id="seg-{k}" style="width:{by[k]["n"] / n * 100:.4f}%"></span>' for k in bp.GRADES
    )
    legend = "".join(
        f'<div class="leg"><span><span class="chip bg-{k}">{k}</span></span>'
        f'<span class="leg-n num" id="leg-n-{k}">{by[k]["n"]}곳</span>'
        f'<span class="leg-ar num" id="leg-ar-{k}">{money(by[k]["ar"])}</span></div>'
        for k in bp.GRADES
    )

    rows, cards = [], []
    for rank, (i, b) in enumerate(df.head(10).iterrows(), start=1):
        k = g[i]
        chip = f'<span class="chip bg-{k}" data-gid="{e(b.buyer_id)}">{k}</span>'
        pd_txt = f"{b.pd_30d * 100:.1f}%"
        rows.append(
            f'      <tr><td class="rank num">{rank:02d}</td><td class="bname">{e(b.buyer_name)}</td><td>{e(b.country_ko)}</td>'
            f'<td>{chip}</td><td class="r num">{pd_txt}</td><td class="r num">{money(b.open_ar_usd)}</td>'
            f'<td class="r num">{money(b.overdue_usd)}</td><td>{e(b.signal_1)}</td></tr>'
        )
        cards.append(
            f'    <li><div class="c-top"><span class="c-name">{chip}<span>{e(b.buyer_name)}</span></span>'
            f'<span class="c-pd num">{pd_txt}</span></div>'
            f'<div class="c-meta"><span>{e(b.country_ko)}</span><span class="num">채권 <b>{money(b.open_ar_usd)}</b></span>'
            f'<span class="num">연체 <b>{money(b.overdue_usd)}</b></span></div>'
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
    buyers = [{k: bp.clean(rec[c_]) for k, c_ in zip(keys, cols)} for rec in df[cols].to_dict("records")]
    data = {
        "as_of": bp.AS_OF, "base_line": bp.BASE_LINE, "total_ar": total, "max_region_ar": max_r,
        "regions": [{"region": r.region, "ar": int(r.open_ar_usd)} for r in regions.itertuples()],
        "buyers": buyers,
    }
    data_json = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")

    rep = {
        "__ROOT__": "\n".join(f"  {k}: {v};" for k, v in TOKENS.items()),
        "__CSS__": CSS.strip().replace("__NOISE__", NOISE),
        "__ASOF__": bp.AS_OF,
        "__LINE__": str(bp.BASE_LINE),
        "__K_C_N__": f"{c['n']}곳",
        "__K_C_SUB__": f"C등급 · 위험 선 {bp.BASE_LINE}% 이상",
        "__K_C_AR__": money(c["ar"]),
        "__K_C_PCT__": f"전체 채권의 {c['ar'] / total * 100:.1f}%",
        "__K_TOT__": money(total),
        "__K_TOT_N__": f"{n}곳",
        "__K_OD__": money(od_sum),
        "__K_OD_N__": f"연체 있는 곳 {od_n}곳",
        "__GBAR_LABEL__": ", ".join(f"{k} {by[k]['n']}곳" for k in bp.GRADES),
        "__GBAR__": gbar,
        "__LEGEND__": legend,
        "__DELTA__": f"처음 {bp.BASE_LINE}%보다 C등급 {bp.signed_int(0)}곳 · {bp.signed_money(0)}",
        "__ROWS__": "\n".join(rows),
        "__CARDS__": "\n".join(cards),
        "__REGIONS__": "\n".join(reg_html),
        "__CHECK__": ICON_CHECK,
        "__ARROW__": ICON_ARROW,
        "__DOWN__": ICON_DOWN,
        "__DATA__": data_json,
        "__JS__": JS.strip(),
    }
    page = PAGE
    for k, v in rep.items():
        page = page.replace(k, v)
    return page, {"by": by, "total": total, "c": c, "od_sum": od_sum, "od_n": od_n}


def main() -> int:
    df = bp.load()
    regraded = df["bp"].map(lambda b: bp.grade_of(b, bp.BASE_LINE))
    match = int((regraded == df["grade"]).sum())
    print(f"grade 열 일치({bp.BASE_LINE}% 규칙): {match}/{len(df)}")
    if match != len(df):
        print("일치하지 않아 HTML을 쓰지 않습니다.")
        return 1

    rows = contrast_rows()
    print("| 글자 / 바탕 | 글자 토큰 값 | 대비 | 4.5 이상 |")
    print("|---|---|---:|---|")
    for name, fgv, r in rows:
        print(f"| {name} | {fgv} | {r:.2f} : 1 | {'예' if r >= 4.5 else '아니오'} |")
    low = min(rows, key=lambda x: x[2])
    print(f"가장 낮은 대비: {low[0]} {low[2]:.2f} : 1")
    if low[2] < 4.5:
        print("4.5 미만이 있어 HTML을 쓰지 않습니다.")
        return 1

    page, f = build(df)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(page, encoding="utf-8", newline="\n")
    by, c = f["by"], f["c"]
    print("등급별 곳 수:", " · ".join(f"{k} {by[k]['n']}" for k in bp.GRADES))
    print(f"C등급 채권 {bp.money(c['ar'])} / 전체 {bp.money(f['total'])} · 연체 {bp.money(f['od_sum'])} ({f['od_n']}곳)")
    print(f"썼습니다: {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
