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


# ---------------------------------------------------------------- 구역 '예보 성적표' 계산 (안내서 「7. 예보관 시험」)
TEST_START = "2026-09-14"
CAT_COLS = ["요일", "날씨", "메인메뉴", "행사"]
FEATURES = ["요일", "날씨", "최고기온", "메인메뉴", "행사", "월급날", "출근예정"]
MARGIN = 10        # AI 준비 = 예보 + 10인분
COST = 4500        # 1인분 원가(가정)
MULT = {"돈가스": 1.1, "카레": 1.1, "샐러드": 0.9}


def prep_features(frame, temp_fill):
    x = frame[FEATURES].copy()
    x["최고기온"] = x["최고기온"].fillna(temp_fill)
    x["행사"] = x["행사"].replace("", "없음").fillna("없음")
    return pd.get_dummies(x, columns=CAT_COLS, dtype=int)


def align(x, columns):
    """배울 때와 같은 열로 맞추고, 없는 열은 0."""
    return x.reindex(columns=columns, fill_value=0)


def nutritionist_formula(day, weekday, menu, table):
    """그날 전 같은 요일 실제 식수 4개(가장 가까운 날부터)의 평균 × 메뉴 배수."""
    prev = table[(table["날짜"] < day) & (table["요일"] == weekday)].sort_values("날짜")
    last4 = prev["식수"].tail(4)
    return float(last4.mean()) * MULT.get(menu, 1.0)


def train_forecasters():
    from lightgbm import LGBMRegressor
    from sklearn.linear_model import LinearRegression

    train = df[df["날짜"] < TEST_START]
    test = df[df["날짜"] >= TEST_START]
    temp_fill = float(train["최고기온"].median())
    x_train = prep_features(train, temp_fill)
    cols = list(x_train.columns)
    x_test = align(prep_features(test, temp_fill), cols)

    models = {
        "선형 회귀": LinearRegression(),
        "LightGBM": LGBMRegressor(n_estimators=300, learning_rate=0.05, num_leaves=15,
                                  min_child_samples=5, random_state=42, verbose=-1),
    }
    preds, mae = {}, {}
    for name, m in models.items():
        m.fit(x_train, train["식수"])
        p = m.predict(x_test)
        preds[name] = p
        mae[name] = float(abs(p - test["식수"].to_numpy()).mean())
    chosen = min(mae, key=mae.get)
    return {"train": train, "test": test, "temp_fill": temp_fill, "cols": cols,
            "models": models, "preds": preds, "mae": mae, "chosen": chosen}


def calc_scorecard(fc):
    test = fc["test"]
    actual = test["식수"].to_numpy().astype(float)
    ai = fc["preds"][fc["chosen"]]
    formula = [nutritionist_formula(r["날짜"], r["요일"], r["메인메뉴"], df) for _, r in test.iterrows()]
    days = []
    for i, (_, r) in enumerate(test.iterrows()):
        ai_prep = ai[i] + MARGIN
        f_prep = formula[i]
        days.append({
            "date": r["날짜"], "label": f"{int(r['날짜'][5:7])}/{int(r['날짜'][8:10])}",
            "weekday": r["요일"], "menu": r["메인메뉴"], "weather": r["날씨"],
            "actual": int(actual[i]), "ai": round(float(ai[i]), 1), "formula": round(f_prep, 1),
            "ai_left": max(ai_prep - actual[i], 0), "ai_short": max(actual[i] - ai_prep, 0),
            "f_left": max(f_prep - actual[i], 0), "f_short": max(actual[i] - f_prep, 0),
        })

    def tot(k):
        return sum(d[k] for d in days)

    summary = {
        "ai_mae": round(fc["mae"][fc["chosen"]], 1),
        "f_mae": round(float(sum(abs(d["formula"] - d["actual"]) for d in days) / len(days)), 1),
        "ai_left": round(tot("ai_left")), "f_left": round(tot("f_left")),
        "ai_short": round(tot("ai_short")), "f_short": round(tot("f_short")),
        "ai_short_days": sum(1 for d in days if d["ai_short"] > 0),
        "f_short_days": sum(1 for d in days if d["f_short"] > 0),
    }
    # MAE는 반올림 전 값으로 다시 계산
    summary["f_mae"] = round(float(sum(abs(f - a) for f, a in zip(formula, actual)) / len(days)), 1)
    summary["ai_left_won"] = summary["ai_left"] * COST
    summary["f_left_won"] = summary["f_left"] * COST
    for d in days:
        for k in ("ai_left", "ai_short", "f_left", "f_short"):
            d[k] = round(d[k], 1)
    marks = {
        "2026-09-23": "추석 연휴 전날 · 돈가스",
        "2026-09-30": "비 오는 수요일 · 카레",
    }
    return {
        "models": [{"name": n, "mae": round(v, 1), "chosen": n == fc["chosen"]} for n, v in fc["mae"].items()],
        "chosen": fc["chosen"], "train_days": int(len(fc["train"])), "test_days": len(days),
        "test_range": [days[0]["date"], days[-1]["date"]],
        "days": days, "summary": summary,
        "marks": [{"date": k, "note": v, **next(d for d in days if d["date"] == k)} for k, v in marks.items()],
    }


# ---------------------------------------------------------------- 구역 '다음 주 예보' 계산 (안내서 「8. 다음 주 예보」)
PLAN = ROOT / "labs" / "day3" / "lab-c" / "next_week_plan.csv"


def round_half_up(x):
    import math
    return int(math.floor(x + 0.5))


def calc_next_week(fc, beliefs):
    plan = pd.read_csv(PLAN, encoding="utf-8-sig", dtype={"행사": "string", "월급날": "string"})
    plan = plan.rename(columns={"날씨예보": "날씨", "최고기온예보": "최고기온"})
    plan["월급날"] = (plan["월급날"].fillna("").str.strip() == "Y").astype(int)
    plan["행사"] = plan["행사"].fillna("")
    x = align(prep_features(plan, fc["temp_fill"]), fc["cols"])
    model = fc["models"][fc["chosen"]]
    raw = model.predict(x)

    b = {c["no"]: c for c in beliefs}
    rain_diff = b[1]["diff"]           # 비 − 맑음 (100명당)
    fri_diff = -b[2]["diff"]           # 월–목 − 금
    mon_diff = b[5]["diff"]            # 월 − 화–목
    pay_diff = -b[0]["diff"]           # 보통 날 − 월급날

    days = []
    for i, r in plan.iterrows():
        fcst = round_half_up(float(raw[i]))
        formula = round_half_up(nutritionist_formula(r["날짜"], r["요일"], r["메인메뉴"], df))
        gap = fcst - formula
        # 그날 조건에서 근거 한 가지(감 검증에서 계산한 숫자만 씀)
        if r["월급날"] == 1:
            hint = f"월급날이라 지난 기록에서 출근 100명당 {pay_diff}명 적게 오셨어요."
        elif r["날씨"] == "비":
            hint = f"비 예보가 있어요. 비 오는 날은 맑은 날보다 출근 100명당 {rain_diff}명 더 오셨어요."
        elif r["행사"] == "전사 교육":
            hint = f"전사 교육이 있어 출근예정이 {int(r['출근예정'])}명이에요."
        elif r["행사"]:
            hint = f"{r['행사']}이 있는 날이에요."
        elif r["요일"] == "금":
            hint = f"금요일은 월–목보다 출근 100명당 {fri_diff}명 적게 오셨어요."
        elif r["요일"] == "월":
            hint = f"월요일은 오히려 화–목보다 출근 100명당 {mon_diff}명 더 오셨어요."
        else:
            hint = f"{r['날씨']} · {r['메인메뉴']}, 특별한 일정은 없는 날이에요."
        if gap == 0:
            vs = f"공식({formula}인분)과 같은 인원으로 봤습니다."
        else:
            vs = f"공식({formula}인분)보다 {abs(gap)}명 {'많게' if gap > 0 else '적게'} 봤습니다."
        days.append({
            "date": r["날짜"], "label": f"{int(r['날짜'][5:7])}/{int(r['날짜'][8:10])}",
            "weekday": r["요일"], "weather": r["날씨"], "temp": float(r["최고기온"]),
            "menu": r["메인메뉴"], "event": r["행사"], "payday": int(r["월급날"]),
            "attend": int(r["출근예정"]), "raw": round(float(raw[i]), 2),
            "forecast": fcst, "prep": fcst + MARGIN, "formula": formula, "gap": gap,
            "comment": f"영양사님, {hint} {vs}",
        })
    hi = max(days, key=lambda d: d["forecast"])
    lo = min(days, key=lambda d: d["forecast"])
    for d in days:
        d["mark"] = "max" if d is hi else ("min" if d is lo else "")
    return {"days": days, "max": hi["date"], "min": lo["date"], "chosen": fc["chosen"]}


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


def won(n):
    return f"{n:,.0f}원"


def section_scorecard(sc):
    s = sc["summary"]
    model_cards = "".join(
        f'<div class="model{" chosen" if m["chosen"] else ""}"><span class="mname">{esc(m["name"])}</span>'
        f'<b>{m["mae"]}인분</b><span class="msub">하루 평균 차이</span>'
        + ('<span class="badge ok">우리 예보관</span>' if m["chosen"] else "") + "</div>"
        for m in sc["models"])
    marks = "".join(
        f'<li><b>{m["label"]}({esc(m["weekday"])}) {esc(m["note"])}</b> — 실제 {m["actual"]}명 · '
        f'AI 예보 {m["ai"]:.0f}명 · 영양사님 공식 {m["formula"]:.0f}인분</li>'
        for m in sc["marks"])

    def cmp(title, ai_main, ai_sub, f_main, f_sub, foot=""):
        return f"""
      <div class="cmp">
        <h3>{title}</h3>
        <div class="cmp-row">
          <div><span class="who">AI 예보관</span><b class="ai">{ai_main}</b><span class="sub">{ai_sub}</span></div>
          <div><span class="who">영양사님 공식</span><b>{f_main}</b><span class="sub">{f_sub}</span></div>
        </div>{f'<p class="note-line">{foot}</p>' if foot else ''}
      </div>"""

    cards = (
        cmp("하루 평균 몇 인분 차이", f'{s["ai_mae"]}인분', "예보와 실제의 차이",
            f'{s["f_mae"]}인분', "공식과 실제의 차이")
        + cmp("남은 밥 (20일 합계)", f'{s["ai_left"]:,}인분', won(s["ai_left_won"]),
              f'{s["f_left"]:,}인분', won(s["f_left_won"]), "1인분 원가 4,500원(가정)")
        + cmp("모자란 밥 (20일 합계)", f'{s["ai_short"]:,}인분', f'모자란 날 {s["ai_short_days"]}일',
              f'{s["f_short"]:,}인분', f'모자란 날 {s["f_short_days"]}일', "모자란 인분 = 컵라면을 드신 분")
    )
    return f"""
  <section id="scorecard">
    <h2>예보 성적표</h2>
    <p class="lead">{TEST_START} 전 {sc["train_days"]}일로 배우고, 그 뒤 {sc["test_days"]}일({sc["test_range"][0]} ~ {sc["test_range"][1]})로 시험했습니다.
    시험 기간은 배울 때 쓰지 않았습니다.</p>
    <div class="models">{model_cards}</div>
    <p class="punch">복잡한 쪽이 늘 이기지는 않는다 — 시험으로 고른다</p>
    <p class="note-line">예보관의 설정은 모두 같은 결과를 보려고 고정했습니다.</p>
    <div class="panel">
      <h3>시험 {sc["test_days"]}일 — 실제 · 우리 예보관({esc(sc["chosen"])}) · 영양사님 공식</h3>
      <div class="chart" style="height:300px"><canvas id="score-line" aria-label="시험 기간 실제와 예보 선 그래프"></canvas></div>
      <ul class="marks">{marks}</ul>
    </div>
    <p class="lead">AI 준비 = 예보 + {MARGIN}인분, 영양사님 준비 = 공식대로. 남은 밥 = 준비 − 실제, 모자란 밥 = 실제 − 준비(0보다 작으면 0).</p>
    <div class="cmps">{cards}
    </div>
  </section>"""


def section_next_week(nw):
    cards = []
    for d in nw["days"]:
        tags = [d["weather"], f'{d["temp"]:g}도', d["menu"]]
        if d["event"]:
            tags.append(d["event"])
        if d["payday"]:
            tags.append("월급날")
        tag_html = "".join(f'<span class="tag">{esc(t)}</span>' for t in tags)
        mark = {"max": '<span class="mark max">이번 주 가장 많은 날</span>',
                "min": '<span class="mark min">이번 주 가장 적은 날</span>'}.get(d["mark"], "")
        cards.append(f"""
      <article class="day{' day-' + d['mark'] if d['mark'] else ''}">
        {mark}
        <div class="day-date">{d['label']} <span>{esc(d['weekday'])}요일</span></div>
        <div class="day-num">{d['forecast']}<small>명</small></div>
        <div class="day-prep">준비 {d['prep']}인분</div>
        <div class="day-formula">영양사님 공식이면 {d['formula']}인분</div>
        <div class="tags">{tag_html}</div>
        <p class="day-comment">{esc(d['comment'])}</p>
      </article>""")
    return f"""
  <section id="next-week">
    <h2>다음 주 예보 <span class="h-sub">{nw['days'][0]['date']} ~ {nw['days'][-1]['date']}</span></h2>
    <p class="lead">시험에서 이긴 우리 예보관({esc(nw['chosen'])})에게 다음 주 계획(메뉴 · 날씨예보 · 행사 · 출근예정)을 물었습니다.
    준비 인분 = 예보 + {MARGIN}인분입니다. 준비량은 영양사님이 정해 주세요.</p>
    <div class="week">{''.join(cards)}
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
section{margin-bottom:40px}
.models{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;margin:4px 0 12px}
.model{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:14px 16px;display:flex;flex-direction:column;gap:2px;align-items:flex-start}
.model.chosen{border:2px solid var(--accent)}
.mname{font-size:15px;font-weight:700}
.model b{font-size:28px;line-height:1.2}
.msub{font-size:14px;color:var(--muted)}
.punch{font-size:17px;font-weight:700;margin:8px 0 2px}
.panel{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:16px;margin:16px 0}
.panel h3{font-size:16px;margin:0 0 8px}
.marks{margin:10px 0 0;padding-left:18px;font-size:15px}
.marks li{margin:4px 0}
.cmps{display:grid;grid-template-columns:repeat(auto-fill,minmax(280px,1fr));gap:16px}
.cmp{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:16px;min-width:0}
.cmp h3{font-size:16px;margin:0 0 10px}
.cmp-row{display:flex;gap:10px}
.cmp-row div{flex:1;background:var(--bg);border-radius:8px;padding:8px 10px;min-width:0;display:flex;flex-direction:column}
.who{font-size:14px;color:var(--muted)}
.cmp-row b{font-size:22px;line-height:1.3}
.cmp-row b.ai{color:var(--accent)}
.sub{font-size:14px;color:var(--muted)}
.h-sub{font-size:15px;font-weight:400;color:var(--muted);margin-left:6px}
.week{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:12px}
.day{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:16px 14px;min-width:0;display:flex;flex-direction:column;gap:4px;position:relative}
.day-max{border:2px solid var(--accent)}
.day-min{border:2px dashed var(--gray)}
.mark{align-self:flex-start;font-size:14px;font-weight:700;padding:1px 8px;border-radius:6px}
.mark.max{background:var(--accent);color:#fff}
.mark.min{background:var(--bg);color:var(--muted);border:1px solid var(--gray)}
.day-date{font-size:18px;font-weight:700}
.day-date span{font-size:15px;font-weight:400;color:var(--muted)}
.day-num{font-size:44px;font-weight:700;line-height:1.1;letter-spacing:-1px}
.day-num small{font-size:20px;font-weight:500;margin-left:2px}
.day-max .day-num{color:var(--accent)}
.day-prep{font-size:17px;font-weight:700}
.day-formula{font-size:14px;color:var(--muted)}
.tags{display:flex;flex-wrap:wrap;gap:4px;margin:6px 0 2px}
.tag{font-size:14px;padding:1px 8px;border:1px solid var(--line);border-radius:999px;background:var(--bg);white-space:nowrap}
.day-comment{font-size:14px;margin:4px 0 0;color:var(--ink)}
@media (max-width:960px){.week{grid-template-columns:repeat(auto-fill,minmax(240px,1fr))}}
@media (max-width:600px){.week{grid-template-columns:1fr}}
@media (max-width:480px){h1{font-size:26px}.cards,.cmps{grid-template-columns:1fr}.model b{font-size:24px}}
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
if (DATA.scorecard) {
  const sc = DATA.scorecard;
  const labels = sc.days.map(d => d.label);
  const markIdx = sc.marks.map(m => sc.days.findIndex(d => d.date === m.date));
  const markLines = {
    id: 'markLines',
    beforeDatasetsDraw(chart) {
      const {ctx, chartArea, scales} = chart;
      ctx.save();
      ctx.strokeStyle = C('--warn'); ctx.setLineDash([4, 4]); ctx.lineWidth = 1.5;
      ctx.fillStyle = C('--warn'); ctx.font = "700 14px 'Noto Sans KR', sans-serif"; ctx.textAlign = 'center';
      markIdx.forEach(i => {
        const x = scales.x.getPixelForValue(i);
        ctx.beginPath(); ctx.moveTo(x, chartArea.top + 18); ctx.lineTo(x, chartArea.bottom); ctx.stroke();
        ctx.fillText(labels[i], x, chartArea.top + 12);
      });
      ctx.restore();
    }
  };
  const radius = labels.map((_, i) => markIdx.includes(i) ? 6 : 2);
  new Chart(document.getElementById('score-line'), {
    type: 'line',
    data: {labels, datasets: [
      {label: '실제', data: sc.days.map(d => d.actual), borderColor: C('--ink'), backgroundColor: C('--ink'),
       pointRadius: radius, borderWidth: 2.5, tension: 0},
      {label: '우리 예보관(' + sc.chosen + ')', data: sc.days.map(d => d.ai), borderColor: C('--accent'),
       backgroundColor: C('--accent'), pointRadius: 2, borderWidth: 2, tension: 0},
      {label: '영양사님 공식', data: sc.days.map(d => d.formula), borderColor: C('--gray'),
       backgroundColor: C('--gray'), pointRadius: 2, borderWidth: 2, borderDash: [6, 4], tension: 0}
    ]},
    options: {
      responsive: true, maintainAspectRatio: false, animation: false,
      interaction: {mode: 'index', intersect: false},
      layout: {padding: {top: 8}},
      plugins: {legend: {position: 'bottom', labels: {boxWidth: 14, boxHeight: 2}},
        tooltip: {callbacks: {label: ctx => `${ctx.dataset.label} ${Math.round(ctx.parsed.y)}`}}},
      scales: {x: {grid: {display: false}, ticks: {autoSkip: true, maxRotation: 0}},
               y: {grid: {color: C('--line')}, ticks: {maxTicksLimit: 5}}}
    },
    plugins: [markLines]
  });
}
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
    fc = train_forecasters()
    sc = calc_scorecard(fc)
    data["scorecard"] = {k: sc[k] for k in ("chosen", "days", "marks")}
    nw = calc_next_week(fc, beliefs)
    data["next_week"] = nw
    # 구역 순서: 머리 → 다음 주 예보 → 예보 성적표 → 영양사님 감 검증
    sections = [section_next_week(nw), section_scorecard(sc), section_beliefs(beliefs)]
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
    print(f"\n[예보 성적표] 배우는 기간 {sc['train_days']}일 · 시험 {sc['test_days']}일 {sc['test_range']}")
    for m in sc["models"]:
        print(f"  {m['name']}: 하루 평균 {m['mae']}인분 차이" + ("  <- 우리 예보관" if m["chosen"] else ""))
    for m in sc["marks"]:
        print(f"  {m['date']} 실제 {m['actual']} · AI 예보 {m['ai']} · 공식 {m['formula']}")
    print("  요약:", sc["summary"])
    print(f"\n[다음 주 예보] 우리 예보관 {nw['chosen']}")
    for d in nw["days"]:
        print(f"  {d['date']}({d['weekday']}) 예보 {d['forecast']}명(원값 {d['raw']}) · 준비 {d['prep']}인분 · "
              f"공식 {d['formula']}인분 · 차이 {d['gap']:+} {d['mark']}")
        print(f"    {d['comment']}")
    print("  구역 순서: 머리 → 다음 주 예보 → 예보 성적표 → 영양사님 감 검증")
    print("->", OUT)
