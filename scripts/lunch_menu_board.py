"""한빛식당 다음 주 메뉴 키오스크 — 요일 단추를 누르면 그날의 1순위 · 2순위 메뉴를 좌우 카드로 골라 보는 이용객용 화면.

순위: workbench/day3/outputs/lunch_clean.csv(정제된 hanbit_lunch_log.csv)에서
      행사가 없고 월급날이 아닌 날만, 같은 요일의 메뉴별 '출근 100명당 식수' 평균이 높은 순.
      기록이 MIN_DAYS일 이상인 메뉴만 순위에 넣는다.
겹침 없음: 월요일부터 차례로 정하며, 이번 주에 이미 나온 메뉴는 건너뛰고 다음 순위를 쓴다
          (한 주에 같은 메뉴는 한 번만).
날짜 · 날씨 · 기온: labs/day3/lab-c/next_week_plan.csv (읽기만). 행사 등 이용객에게 필요 없는 글은 넣지 않는다.

실행: uv run python scripts/lunch_menu_board.py
결과: workbench/day3/outputs/lunch_menu_board.html (기존 hanbit_lunch.html은 건드리지 않음)
"""
import json
import sys
from pathlib import Path

import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[1]
CLEAN = ROOT / "workbench" / "day3" / "outputs" / "lunch_clean.csv"
PLAN = ROOT / "labs" / "day3" / "lab-c" / "next_week_plan.csv"
OUT = ROOT / "workbench" / "day3" / "outputs" / "lunch_menu_board.html"
MIN_DAYS = 3

# ---------------------------------------------------------------- 계산
df = pd.read_csv(CLEAN, encoding="utf-8-sig", dtype={"행사": "string"})
df["행사"] = df["행사"].fillna("")
df["per100"] = df["식수"] / df["출근예정"] * 100
base = df[(df["행사"] == "") & (df["월급날"] == 0)]

plan = pd.read_csv(PLAN, encoding="utf-8-sig").sort_values("날짜")


def ranking(weekday):
    """기록 MIN_DAYS일 이상 메뉴를 먼저(높은 순), 그다음 기록이 적은 메뉴(높은 순)."""
    g = base[base["요일"] == weekday].groupby("메인메뉴")["per100"].agg(["mean", "count"])
    g = g.sort_values("mean", ascending=False)
    return list(g[g["count"] >= MIN_DAYS].index) + list(g[g["count"] < MIN_DAYS].index)


used = set()
days = []
for _, r in plan.iterrows():
    full = ranking(r["요일"])
    picks = [m for m in full if m not in used][:2]
    if len(picks) < 2:
        raise ValueError(f"{r['날짜']}: 겹치지 않는 메뉴가 2개 미만 — 확인 필요")
    used.update(picks)
    days.append({
        "date": r["날짜"], "md": f"{int(r['날짜'][5:7])}/{int(r['날짜'][8:10])}",
        "label": f"{int(r['날짜'][5:7])}월 {int(r['날짜'][8:10])}일",
        "weekday": r["요일"], "weather": r["날씨예보"], "temp": float(r["최고기온예보"]),
        "menus": picks,
        "orig_rank": [full.index(m) + 1 for m in picks],  # 화면에는 쓰지 않음(확인용 출력)
    })

page_data = [{k: d[k] for k in ("date", "md", "label", "weekday", "weather", "temp", "menus")} for d in days]

# ---------------------------------------------------------------- 날씨 그림(인라인 SVG, 이모지 아님)
CLOUD_PATH = "M18 46h28a10 10 0 0 0 0-20 14 14 0 0 0-26.5-4A11 11 0 0 0 18 46z"
WX = {
    "맑음": """<circle cx="32" cy="32" r="12" fill="var(--sun)"/><g stroke="var(--sun)" stroke-width="4" stroke-linecap="round"><line x1="32" y1="6" x2="32" y2="13"/><line x1="32" y1="51" x2="32" y2="58"/><line x1="6" y1="32" x2="13" y2="32"/><line x1="51" y1="32" x2="58" y2="32"/><line x1="13.6" y1="13.6" x2="18.5" y2="18.5"/><line x1="45.5" y1="45.5" x2="50.4" y2="50.4"/><line x1="13.6" y1="50.4" x2="18.5" y2="45.5"/><line x1="45.5" y1="18.5" x2="50.4" y2="13.6"/></g>""",
    "흐림": f"""<path d="{CLOUD_PATH}" fill="var(--cloud)"/>""",
    "비": f"""<path d="{CLOUD_PATH}" transform="translate(0 -8)" fill="var(--cloud)"/><g stroke="var(--rain)" stroke-width="4" stroke-linecap="round"><line x1="22" y1="46" x2="19" y2="55"/><line x1="33" y1="46" x2="30" y2="55"/><line x1="44" y1="46" x2="41" y2="55"/></g>""",
    "눈": f"""<path d="{CLOUD_PATH}" transform="translate(0 -8)" fill="var(--cloud)"/><g fill="var(--rain)"><circle cx="21" cy="50" r="3"/><circle cx="32" cy="54" r="3"/><circle cx="43" cy="50" r="3"/></g>""",
}

CSS = """
:root{--bg:#f4f5f7;--card:#ffffff;--ink:#1d2330;--muted:#5d6472;--line:#dfe3e9;
  --accent:#1f5fbf;--sun:#f2a516;--cloud:#a9b1bd;--rain:#1f5fbf}
*{box-sizing:border-box}
html,body{height:100%}
body{margin:0;background:var(--bg);color:var(--ink);font-family:'Noto Sans KR',sans-serif;
  font-size:16px;line-height:1.45;word-break:keep-all;overflow-wrap:break-word;
  -webkit-tap-highlight-color:transparent;user-select:none}
.kiosk{max-width:1200px;min-height:100%;margin:0 auto;padding:20px 16px 24px;display:flex;flex-direction:column;gap:18px}
.top{text-align:center}
.place{font-size:15px;color:var(--muted);margin:0}
h1{font-size:clamp(28px,4.5vw,44px);margin:2px 0 0;letter-spacing:-0.5px}
.days{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:10px}
.day-btn{font:inherit;color:var(--ink);background:var(--card);border:2px solid var(--line);border-radius:16px;
  padding:12px 4px;min-height:76px;cursor:pointer;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:2px}
.day-btn .wd{font-size:clamp(20px,3vw,28px);font-weight:700;line-height:1.1}
.day-btn .md{font-size:15px;color:var(--muted)}
.day-btn[aria-selected="true"]{background:var(--ink);border-color:var(--ink);color:#fff}
.day-btn[aria-selected="true"] .md{color:#d6dbe3}
.day-btn:focus-visible,.menu:focus-visible,.confirm:focus-visible{outline:3px solid var(--accent);outline-offset:3px}
.today{display:flex;align-items:center;justify-content:center;gap:14px;flex-wrap:wrap}
.today .when{font-size:clamp(22px,3.4vw,32px);font-weight:700}
.today .wx-box{display:flex;align-items:center;gap:8px;font-size:clamp(17px,2.4vw,22px);color:var(--muted)}
.wx{width:clamp(48px,7vw,72px);height:clamp(48px,7vw,72px)}
.choose{font-size:17px;color:var(--muted);text-align:center;margin:-6px 0 0}
.menus{display:grid;grid-template-columns:1fr 1fr;gap:16px;flex:1;min-height:clamp(220px,42vh,440px)}
.menu{font:inherit;color:var(--ink);background:var(--card);border:3px solid var(--line);border-radius:24px;
  padding:20px 12px;cursor:pointer;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:10px;
  min-width:0;transition:transform .12s ease,border-color .12s ease,background .12s ease}
.menu:active{transform:scale(.98)}
.corner{font-size:clamp(15px,2vw,20px);font-weight:700;color:var(--muted);letter-spacing:1px}
.rank{font-size:15px;font-weight:500;padding:2px 12px;border-radius:999px;background:var(--bg);color:var(--muted)}
.menu-name{font-size:clamp(34px,7vw,76px);font-weight:700;line-height:1.15;text-align:center}
.pick{font-size:16px;font-weight:700;color:var(--accent);min-height:24px}
.menu[aria-pressed="true"]{border-color:var(--accent);background:#eef3fc}
.menu[aria-pressed="true"] .corner{color:var(--accent)}
.bar{display:flex;align-items:center;justify-content:center;gap:14px;flex-wrap:wrap;min-height:64px}
.bar .msg{font-size:clamp(17px,2.4vw,22px);font-weight:500}
.confirm{font:inherit;font-size:20px;font-weight:700;color:#fff;background:var(--accent);border:0;border-radius:14px;
  padding:14px 36px;min-height:60px;cursor:pointer}
.confirm[disabled]{background:var(--cloud);cursor:default}
.done{font-size:clamp(20px,3vw,28px);font-weight:700;color:var(--accent);text-align:center}
footer{text-align:center;font-size:14px;color:var(--muted)}
@media (max-width:600px){
  .days{gap:6px}
  .day-btn{min-height:64px;border-radius:12px;padding:8px 2px}
  .menus{gap:10px}
  .menu{border-radius:18px;padding:16px 6px}
  .confirm{width:100%}
}
"""

JS = """
const DAYS = JSON.parse(document.getElementById('menu-data').textContent);
const WX = JSON.parse(document.getElementById('wx-data').textContent);
const $ = s => document.querySelector(s);
let cur = 0, picked = null, resetTimer = null;

function renderTabs() {
  $('#days').innerHTML = DAYS.map((d, i) =>
    `<button class="day-btn" role="tab" aria-selected="${i === cur}" data-i="${i}">
       <span class="wd">${d.weekday}</span><span class="md">${d.md}</span></button>`).join('');
  document.querySelectorAll('.day-btn').forEach(b => b.onclick = () => selectDay(+b.dataset.i));
}
function renderDay() {
  const d = DAYS[cur];
  $('#when').textContent = `${d.label} ${d.weekday}요일`;
  $('#wx').innerHTML = `<svg viewBox="0 0 64 64" class="wx" role="img" aria-label="${d.weather}">${WX[d.weather] || WX['흐림']}</svg>`;
  $('#wx-text').textContent = `${d.weather} · ${d.temp}도`;
  $('#menus').innerHTML = d.menus.map((m, i) =>
    `<button class="menu" aria-pressed="false" data-i="${i}">
       <span class="corner">${i === 0 ? 'A 코너' : 'B 코너'}</span>
       <span class="rank">${i === 0 ? '1순위' : '2순위'}</span>
       <span class="menu-name">${m}</span>
       <span class="pick"></span></button>`).join('');
  document.querySelectorAll('.menu').forEach(b => b.onclick = () => pick(+b.dataset.i));
  picked = null; renderBar();
}
function selectDay(i) { cur = i; clearTimeout(resetTimer); renderTabs(); renderDay(); }
function pick(i) {
  picked = i;
  document.querySelectorAll('.menu').forEach((b, j) => {
    b.setAttribute('aria-pressed', j === i);
    b.querySelector('.pick').textContent = j === i ? '선택됨' : '';
  });
  renderBar();
}
function renderBar() {
  const d = DAYS[cur];
  if (picked === null) {
    $('#bar').innerHTML = `<span class="msg">드시고 싶은 메뉴를 눌러 주세요</span>
      <button class="confirm" disabled>선택 완료</button>`;
    return;
  }
  const corner = picked === 0 ? 'A 코너' : 'B 코너';
  $('#bar').innerHTML = `<span class="msg">${d.weekday}요일 <b>${d.menus[picked]}</b>을(를) 고르셨어요</span>
    <button class="confirm" id="confirm">선택 완료</button>`;
  $('#confirm').onclick = () => {
    $('#bar').innerHTML = `<div class="done">${d.label} ${d.weekday}요일 · ${corner}에서 ${d.menus[picked]}을(를) 받아 가세요</div>`;
    clearTimeout(resetTimer);
    resetTimer = setTimeout(renderDay, 5000);  // 5초 뒤 다음 분을 위해 처음 화면으로
  };
}
renderTabs(); renderDay();
"""


def build():
    data = json.dumps(page_data, ensure_ascii=False).replace("</", "<\\/")
    wx = json.dumps(WX, ensure_ascii=False).replace("</", "<\\/")
    return f"""<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>한빛식당 메뉴 고르기</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@400;500;700&display=swap" rel="stylesheet">
<style>{CSS}</style>
</head>
<body>
<div class="kiosk">
  <div class="top">
    <p class="place">(가상) 한빛정밀(주) 본사 구내식당 · 한빛식당</p>
    <h1>오늘 점심, 무엇을 드실까요?</h1>
  </div>
  <nav class="days" id="days" role="tablist" aria-label="요일 고르기"></nav>
  <div class="today"><span class="when" id="when"></span><span class="wx-box"><span id="wx"></span><span id="wx-text"></span></span></div>
  <p class="choose">두 가지 메뉴 중 하나를 골라 주세요</p>
  <div class="menus" id="menus"></div>
  <div class="bar" id="bar" aria-live="polite"></div>
  <footer>날씨는 예보이며 바뀔 수 있습니다 · 메뉴는 영양사님이 최종 확정합니다</footer>
</div>
<script id="menu-data" type="application/json">{data}</script>
<script id="wx-data" type="application/json">{wx}</script>
<script>{JS}</script>
</body>
</html>
"""


if __name__ == "__main__":
    OUT.write_text(build(), encoding="utf-8")
    for d in days:
        print(f"{d['date']}({d['weekday']}) {d['weather']} {d['temp']:g}도 | "
              f"A {d['menus'][0]}(요일 순위 {d['orig_rank'][0]}) · B {d['menus'][1]}(요일 순위 {d['orig_rank'][1]})")
    all_menus = [m for d in days for m in d["menus"]]
    print("겹침 없음:", len(all_menus) == len(set(all_menus)))
    print("->", OUT)
