"""한빛식당 밥 예보 페이지 — lunch_clean.csv를 읽어 계산하고 hanbit_lunch.html 한 장을 쓴다.

지금 구역: 머리 · 구역 1 '영양사님 감 검증' (안내서 「5. 감 검증」)
페이지는 손으로 고치지 않는다 — 이 스크립트를 고쳐 다시 만든다(같은 입력이면 같은 페이지).

실행: uv run python scripts/lunch_page.py
"""
import html
import json
import re
import sys
from pathlib import Path

import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[1]
CLEAN = ROOT / "workbench" / "day3" / "outputs" / "lunch_clean.csv"
MEMO = ROOT / "labs" / "day3" / "lab-c" / "nutritionist_memo.md"
OUT = ROOT / "workbench" / "day3" / "outputs" / "hanbit_lunch.html"

THRESHOLD = 2.0  # 100명당 2명 — 사람이 정한 '차이 있음' 선

# ---------------------------------------------------------------- 데이터
df = pd.read_csv(CLEAN, encoding="utf-8-sig", dtype={"행사": "string", "비고": "string"})
df["행사"] = df["행사"].fillna("")
df["per100"] = df["식수"] / df["출근예정"] * 100
PERIOD = (df["날짜"].min(), df["날짜"].max())

# 행사가 없고 월급날이 아닌 날 = 보통 날
base = df[(df["행사"] == "") & (df["월급날"] == 0)]


def memo_beliefs():
    """메모의 '제가 믿는 다섯 가지' 글을 그대로 가져온다."""
    text = MEMO.read_text(encoding="utf-8")
    out = {}
    for m in re.finditer(r"^(\d)\. \*\*(.+?)\*\*\s*(.*)$", text, re.M):
        out[int(m[1])] = (m[2].strip(), m[3].strip())
    return out


def grp(sub):
    return {"value": round(float(sub["per100"].mean()), 1), "days": int(len(sub)),
            "raw": float(sub["per100"].mean())}


def judge(diff_in_belief_direction):
    if diff_in_belief_direction >= THRESHOLD:
        return "맞음"
    if diff_in_belief_direction <= -THRESHOLD:
        return "틀림"
    return "반만"


# ---------------------------------------------------------------- 구역 1 계산
def calc_beliefs():
    beliefs = memo_beliefs()
    cards = []

    def pair_card(no, a_label, a, b_label, b, belief_says_a_higher, extra=""):
        diff = a["raw"] - b["raw"]
        verdict = judge(diff if belief_says_a_higher else -diff)
        title, body = beliefs[no]
        cards.append({
            "no": no, "kind": "pair", "title": title, "body": body,
            "bars": [{"label": a_label, **a}, {"label": b_label, **b}],
            "diff": round(diff, 1), "verdict": verdict, "extra": extra,
        })

    # 믿음 1 비 오는 날 vs 맑은 날 — 비가 더 많다
    pair_card(1, "비 오는 날", grp(base[base["날씨"] == "비"]),
              "맑은 날", grp(base[base["날씨"] == "맑음"]), True)
    # 믿음 2 금요일 vs 월–목 — 금요일이 더 적다
    pair_card(2, "금요일", grp(base[base["요일"] == "금"]),
              "월–목", grp(base[base["요일"].isin(list("월화수목"))]), False)
    # 믿음 3 메뉴별(높은 순) — 돈가스가 1등
    menu = (base.groupby("메인메뉴")["per100"].agg(["mean", "count"])
            .sort_values("mean", ascending=False))
    first, second = menu.iloc[0], menu.iloc[1]
    don = menu.loc["돈가스", "mean"]
    if menu.index[0] == "돈가스" and first["mean"] - second["mean"] >= THRESHOLD:
        v3 = "맞음"
    elif first["mean"] - don < THRESHOLD:
        v3 = "반만"
    else:
        v3 = "틀림"
    don_rank = list(menu.index).index("돈가스") + 1
    t3, b3 = beliefs[3]
    cards.append({
        "no": 3, "kind": "menu", "title": t3, "body": b3,
        "bars": [{"label": k, "value": round(float(r["mean"]), 1), "days": int(r["count"]),
                  "raw": float(r["mean"])} for k, r in menu.iterrows()],
        "first": menu.index[0], "second": menu.index[1],
        "don_rank": don_rank, "don": round(float(don), 1),
        "diff": round(float(first["mean"] - second["mean"]), 1), "verdict": v3,
    })
    # 믿음 4 31도 이상 vs 25도 이상 31도 미만 — 더우면 덜 온다
    t = base["최고기온"]
    hot = base[t >= 31]
    warm = base[(t >= 25) & (t < 31)]
    pair_card(4, "31도 이상", grp(hot), "25–31도 미만", grp(warm), False,
              extra=f"31도 이상인 날 {len(hot)}일")
    # 믿음 5 월요일 vs 화–목 — 월요일이 더 적다
    pair_card(5, "월요일", grp(base[base["요일"] == "월"]),
              "화–목", grp(base[base["요일"].isin(list("화수목"))]), False)
    cards.sort(key=lambda c: c["no"])

    # 메모에 없던 규칙: 월급날(모두) vs 보통 날
    pay = grp(df[df["월급날"] == 1])
    norm = grp(base)
    pdiff = pay["raw"] - norm["raw"]
    cards.append({
        "no": 0, "kind": "pair", "title": "월급날은 어떨까요?",
        "body": "메모에 없던 규칙 — 월급날인 날 모두와 보통 날(행사 없고 월급날 아닌 날)을 견주었습니다.",
        "bars": [{"label": "월급날", **pay}, {"label": "보통 날", **norm}],
        "diff": round(pdiff, 1), "verdict": "메모에 없음",
        "extra": ("차이 있음" if abs(pdiff) >= THRESHOLD else "차이 2명 미만")
                 + f" — 월급날이 100명당 {abs(round(pdiff, 1))}명 " + ("많음" if pdiff > 0 else "적음"),
    })
    return cards


# ---------------------------------------------------------------- HTML 조각
def esc(s):
    return html.escape(str(s))


BADGE_CLASS = {"맞음": "ok", "반만": "half", "틀림": "bad", "메모에 없음": "note"}


def card_html(c, idx):
    if c["no"]:
        head = f'<span class="no">믿음 {c["no"]}</span>'
    else:
        head = '<span class="no">메모에 없던 규칙</span>'
    if c["kind"] == "menu":
        b = c["bars"]
        nums = (f'<div class="nums"><div><b>{b[0]["value"]}</b><span>1등 {esc(c["first"])}</span></div>'
                f'<div><b>{b[1]["value"]}</b><span>2등 {esc(c["second"])}</span></div></div>'
                f'<p class="note-line">돈가스는 {c["don_rank"]}등 · 100명당 {c["don"]}명 · 1등과 2등 차이 {c["diff"]}명</p>')
        h = 34 * len(b) + 30
    else:
        a, bb = c["bars"]
        nums = (f'<div class="nums"><div><b>{a["value"]}</b><span>{esc(a["label"])} · {a["days"]}일</span></div>'
                f'<div><b>{bb["value"]}</b><span>{esc(bb["label"])} · {bb["days"]}일</span></div></div>'
                f'<p class="note-line">차이 {c["diff"]:+}명(100명당)'
                + (f' · {esc(c["extra"])}' if c.get("extra") else "") + "</p>")
        h = 110
    return f"""
    <article class="card{' card-extra' if not c['no'] else ''}">
      <div class="card-top">{head}<span class="badge {BADGE_CLASS[c['verdict']]}">{esc(c['verdict'])}</span></div>
      <h3>{esc(c['title'])}</h3>
      <p class="quote">{esc(c['body'])}</p>
      {nums}
      <div class="chart" style="height:{h}px"><canvas id="belief-{idx}" aria-label="{esc(c['title'])} 막대 그래프"></canvas></div>
    </article>"""


def section_beliefs(cards):
    body = "".join(card_html(c, i) for i, c in enumerate(cards))
    return f"""
  <section id="beliefs">
    <h2>영양사님 감 검증</h2>
    <p class="lead">출근 인원이 다른 날도 견줄 수 있게 <b>출근 100명당 식수</b>(식수 ÷ 출근예정 × 100, 하루씩 구해 평균)로 비교했습니다.
    행사가 없고 월급날이 아닌 날만 썼습니다. 100명당 2명 이상 차이 나면 '차이 있음'으로 봅니다(사람이 정한 선).</p>
    <div class="legend"><span class="badge ok">맞음</span> 믿음대로 차이 있음
      <span class="badge half">반만</span> 차이가 2명보다 작음
      <span class="badge bad">틀림</span> 믿음과 반대로 차이 있음</div>
    <div class="cards">{body}
    </div>
  </section>"""


def header_html():
    return f"""
  <header>
    <h1>한빛식당 밥 예보</h1>
    <p>(가상) 한빛정밀(주) 본사 구내식당 · 기록 기간 {PERIOD[0]} ~ {PERIOD[1]} · 만든 사람 총무팀 최 대리(가상)</p>
  </header>"""


CSS = """
:root{--bg:#f4f5f7;--card:#ffffff;--ink:#1d2330;--muted:#5d6472;--line:#e2e5ea;
  --accent:#1f5fbf;--warn:#c8423b;--gray:#9aa1ad}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--bg);color:var(--ink);font-family:'Noto Sans KR',sans-serif;
  font-size:16px;line-height:1.6;word-break:keep-all;overflow-wrap:break-word}
main{max-width:1080px;margin:0 auto;padding:24px 16px 48px}
header{padding:8px 0 20px;border-bottom:2px solid var(--ink);margin-bottom:28px}
h1{font-size:30px;margin:0 0 6px;letter-spacing:-0.5px}
header p{margin:0;color:var(--muted);font-size:15px}
h2{font-size:22px;margin:0 0 8px}
.lead{color:var(--muted);font-size:15px;margin:0 0 12px}
.legend{display:flex;flex-wrap:wrap;gap:6px 10px;align-items:center;font-size:14px;color:var(--muted);margin-bottom:16px}
.cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:16px}
.card{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:18px;min-width:0}
.card-extra{border-style:dashed}
.card-top{display:flex;justify-content:space-between;align-items:center;gap:8px}
.no{font-size:14px;color:var(--muted);font-weight:500}
.card h3{font-size:18px;margin:6px 0 4px}
.quote{font-size:15px;color:var(--muted);margin:0 0 12px}
.nums{display:flex;gap:12px}
.nums div{flex:1;background:var(--bg);border-radius:8px;padding:8px 10px;min-width:0}
.nums b{display:block;font-size:24px;line-height:1.2}
.nums span{font-size:14px;color:var(--muted)}
.note-line{font-size:14px;color:var(--muted);margin:8px 0}
.chart{position:relative;width:100%}
.badge{display:inline-block;font-size:14px;font-weight:700;padding:2px 10px;border-radius:999px;white-space:nowrap}
.badge.ok{background:var(--accent);color:#fff}
.badge.half{background:var(--gray);color:#fff}
.badge.bad{background:var(--warn);color:#fff}
.badge.note{background:#fff;color:var(--ink);border:1px solid var(--ink)}
@media (max-width:480px){h1{font-size:26px}.cards{grid-template-columns:1fr}}
"""

JS = """
const DATA = JSON.parse(document.getElementById('page-data').textContent);
const css = getComputedStyle(document.documentElement);
const C = k => css.getPropertyValue(k).trim();
Chart.defaults.font.family = "'Noto Sans KR', sans-serif";
Chart.defaults.font.size = 14;
Chart.defaults.color = C('--muted');
const valueLabels = {
  id: 'valueLabels',
  afterDatasetsDraw(chart) {
    const {ctx} = chart;
    ctx.save();
    ctx.fillStyle = C('--ink');
    ctx.font = "500 14px 'Noto Sans KR', sans-serif";
    ctx.textBaseline = 'middle';
    chart.getDatasetMeta(0).data.forEach((bar, i) => {
      ctx.fillText(chart.data.datasets[0].data[i].toFixed(1), bar.x + 6, bar.y);
    });
    ctx.restore();
  }
};
DATA.beliefs.forEach((c, idx) => {
  const labels = c.bars.map(b => b.label);
  const values = c.bars.map(b => b.value);
  let colors;
  if (c.kind === 'menu') colors = labels.map(l => l === '돈가스' ? C('--accent') : C('--gray'));
  else colors = [C('--accent'), C('--gray')];
  const max = Math.max(...values);
  new Chart(document.getElementById('belief-' + idx), {
    type: 'bar',
    data: {labels, datasets: [{data: values, backgroundColor: colors, borderRadius: 4, barThickness: c.kind === 'menu' ? 18 : 24}]},
    options: {
      indexAxis: 'y', responsive: true, maintainAspectRatio: false, animation: false,
      layout: {padding: {right: 44}},
      plugins: {legend: {display: false},
        tooltip: {callbacks: {label: ctx => `100명당 ${ctx.parsed.x.toFixed(1)}명 · ${c.bars[ctx.dataIndex].days}일`}}},
      scales: {x: {beginAtZero: true, suggestedMax: Math.ceil(max / 10) * 10, grid: {color: C('--line')}, ticks: {maxTicksLimit: 4}},
               y: {grid: {display: false}}}
    },
    plugins: [valueLabels]
  });
});
"""


def build_page(sections, data):
    payload = json.dumps(data, ensure_ascii=False, indent=1).replace("</", "<\\/")
    return f"""<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>한빛식당 밥 예보</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@400;500;700&display=swap" rel="stylesheet">
<style>{CSS}</style>
</head>
<body>
<main>{header_html()}{''.join(sections)}
</main>
<script id="page-data" type="application/json">{payload}</script>
<script src="https://cdnjs.cloudflare.com/ajax/libs/Chart.js/4.4.1/chart.umd.min.js"></script>
<script>{JS}</script>
</body>
</html>
"""


# ---------------------------------------------------------------- 실행
if __name__ == "__main__":
    beliefs = calc_beliefs()
    data = {"beliefs": [{k: v for k, v in c.items()} for c in beliefs]}
    for c in data["beliefs"]:
        for b in c["bars"]:
            b.pop("raw", None)
    sections = [section_beliefs(beliefs)]  # 구역 순서: 감 검증 (다음 단계에서 위에 더함)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(build_page(sections, data), encoding="utf-8")

    print(f"기록 기간 {PERIOD[0]} ~ {PERIOD[1]} · 보통 날 {len(base)}일 / 전체 {len(df)}일")
    for c in beliefs:
        name = f"믿음 {c['no']}" if c["no"] else "월급날"
        if c["kind"] == "menu":
            ranks = " > ".join(f"{b['label']} {b['value']}" for b in c["bars"])
            print(f"{name} [{c['verdict']}] {ranks} (1–2등 차 {c['diff']})")
        else:
            a, b = c["bars"]
            print(f"{name} [{c['verdict']}] {a['label']} {a['value']}({a['days']}일) vs "
                  f"{b['label']} {b['value']}({b['days']}일) 차이 {c['diff']:+} {c.get('extra', '')}")
    print("->", OUT)
