"""한빛식당 점심 기록 정제 — workbench/day3/outputs/lunch_rules.md 표 그대로.

적용 순서: R1 → R2 → R3 → R4 → R5 → R10 → R6 → R7 → R8 → R9
'수기 집계' 줄: 뺀다 (수강생 결정)

실행: uv run python scripts/lunch_clean.py
결과: workbench/day3/outputs/lunch_clean.csv · lunch_clean_log.md
"""
import csv
import math
import re
import statistics
import sys
from datetime import date
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "labs" / "day3" / "lab-c" / "hanbit_lunch_log.csv"
OUT_DIR = ROOT / "workbench" / "day3" / "outputs"
OUT_CSV = OUT_DIR / "lunch_clean.csv"
OUT_LOG = OUT_DIR / "lunch_clean_log.md"

HANDWRITTEN_DECISION = "뺀다"  # '수기 집계' 줄: 뺀다 / ×10 보정

WD = "월화수목금토일"
WD_EN = {"Mon": "월", "Tue": "화", "Wed": "수", "Thu": "목", "Fri": "금", "Sat": "토", "Sun": "일"}
WEATHER = {
    "맑음": "맑음", "맑": "맑음", "sunny": "맑음",
    "흐림": "흐림", "구름많음": "흐림", "cloudy": "흐림",
    "비": "비", "rain": "비", "우천": "비", "소나기": "비", "흐리고 비": "비",
    "눈": "눈", "snow": "눈",
    "": "모름",
}
MENU = {"돈까스": "돈가스", "카레라이스": "카레", "제육": "제육볶음",
        "치킨마요덮밥": "치킨마요", "김치 찌개": "김치찌개"}
EVENT = {"외부손님": "외부 손님 방문", "전사교육": "전사 교육"}


def round_half_up(x):
    return int(math.floor(x + 0.5))


def parse_date(s):
    s = s.strip()
    m = re.fullmatch(r"(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})", s)
    if m:
        return date(int(m[1]), int(m[2]), int(m[3]))
    m = re.fullmatch(r"(\d{1,2})월\s*(\d{1,2})일", s)
    if m:
        mo = int(m[1])
        return date(2025 if mo >= 10 else 2026, mo, int(m[2]))
    raise ValueError(f"날짜를 읽지 못함: {s!r}")


def norm_wd(s):
    s = s.strip()
    if s in WD_EN:
        return WD_EN[s]
    return s[0] if s else s


# --- 읽기 (원본은 읽기만) ---
with SRC.open(encoding="utf-8-sig", newline="") as f:
    reader = csv.DictReader(f)
    COLS = reader.fieldnames
    rows = [dict(r) for r in reader]
for i, r in enumerate(rows):
    r["_order"] = i  # 원본 순서 ('나중 줄' 판단용)

log = []  # (순서, 규칙, 할 일, 고친/뺀 줄 수, 남은 줄 수)
start_n = len(rows)


def record(rule, what, n):
    log.append((len(log) + 1, rule, what, n, len(rows)))


# R1 날짜 통일
cnt = 0
for r in rows:
    d = parse_date(r["날짜"])
    new = d.isoformat()
    if new != r["날짜"]:
        cnt += 1
    r["날짜"] = new
    r["_date"] = d
record("R1", "날짜를 YYYY-MM-DD로", cnt)

# R2 요일 다시 계산 (실제 요일과 달랐던 줄만 셈)
cnt = 0
for r in rows:
    real = WD[r["_date"].weekday()]
    if norm_wd(r["요일"]) != real:
        cnt += 1
    r["요일"] = real
record("R2", "요일을 날짜에서 다시 계산(실제와 달랐던 줄)", cnt)

# R3 휴무 줄 빼기
before = len(rows)
rows = [r for r in rows if r["비고"].strip() != "휴무"]
record("R3", "휴무 줄 빼기", before - len(rows))

# R4 같은 날짜 두 줄 — 재집계 줄, 없으면 나중 줄
groups = {}
for r in rows:
    groups.setdefault(r["날짜"], []).append(r)
keep = []
for g in groups.values():
    if len(g) == 1:
        keep.append(g[0])
        continue
    rec = [x for x in g if "재집계" in x["비고"]]
    keep.append(rec[-1] if rec else max(g, key=lambda x: x["_order"]))
before = len(rows)
rows = sorted(keep, key=lambda x: x["_order"])
record("R4", "같은 날짜 두 줄 → 재집계/나중 줄만 남김", before - len(rows))

# R5 식수 빈칸 빼기
before = len(rows)
rows = [r for r in rows if r["식수"].strip() != ""]
record("R5", "식수 빈칸 줄 빼기", before - len(rows))

# R10 출근예정 빈칸 채우기 — 같은 요일 바로 앞 기록 4개(출근예정 있는 줄)의 median 반올림
rows.sort(key=lambda x: x["_date"])
filled = []
cnt = 0
for idx, r in enumerate(rows):
    if r["출근예정"].strip() != "":
        continue
    prev = [int(x["출근예정"]) for x in rows[:idx]
            if x["요일"] == r["요일"] and x["출근예정"].strip() != ""][-4:]
    if len(prev) < 4:
        raise ValueError(f"{r['날짜']}: 같은 요일 앞 기록이 4개 미만 — 확인 필요")
    val = round_half_up(statistics.median(prev))
    r["출근예정"] = str(val)
    filled.append((r["날짜"], r["요일"], prev, val))
    cnt += 1
record("R10", "출근예정 빈칸 채우기(같은 요일 앞 4개 median)", cnt)

# R6 불가능한 식수 빼기 / '수기 집계' 줄은 결정대로
before = len(rows)
kept, dropped6, fixed6 = [], [], []
for r in rows:
    a, s = int(r["출근예정"]), int(r["식수"])
    if r["비고"].strip() == "수기 집계":
        if HANDWRITTEN_DECISION == "×10 보정":
            r["식수"] = str(s * 10)
            fixed6.append(r)
            kept.append(r)
        else:
            dropped6.append(r)
        continue
    if s > a or s < a * 0.2:
        dropped6.append(r)
    else:
        kept.append(r)
rows = kept
record("R6", f"불가능한 식수 빼기 · '수기 집계' 줄은 {HANDWRITTEN_DECISION}", len(dropped6) + len(fixed6))

# R7 날씨 넷으로(빈칸 → 모름)
cnt = 0
for r in rows:
    w = r["날씨"].strip()
    if w not in WEATHER:
        raise ValueError(f"{r['날짜']}: 규칙에 없는 날씨 {w!r} — 확인 필요")
    if WEATHER[w] != r["날씨"]:
        cnt += 1
    r["날씨"] = WEATHER[w]
record("R7", "날씨를 맑음·흐림·비·눈(빈칸 → 모름)", cnt)

# R8 최고기온 숫자만
cnt = 0
for r in rows:
    t = r["최고기온"].replace("℃", "").replace("°C", "").replace(" ", "").strip()
    if t and not re.fullmatch(r"-?\d+(\.\d+)?", t):
        raise ValueError(f"{r['날짜']}: 숫자로 읽지 못한 최고기온 {r['최고기온']!r}")
    if t != r["최고기온"]:
        cnt += 1
    r["최고기온"] = t
record("R8", "최고기온 단위·공백 떼기", cnt)

# R9 이름 통일 (메뉴 · 행사 따로 세어 더함)
c_menu = c_event = 0
for r in rows:
    m, e = r["메인메뉴"].strip(), r["행사"].strip()
    if m in MENU:
        r["메인메뉴"] = MENU[m]
        c_menu += 1
    if e in EVENT:
        r["행사"] = EVENT[e]
        c_event += 1
record("R9", f"이름 통일(메뉴 {c_menu} + 행사 {c_event})", c_menu + c_event)

# 마무리: 월급날 0/1 · 정수 · 날짜순 · UTF-8 BOM · 10개 열
for r in rows:
    r["월급날"] = "1" if r["월급날"].strip() == "Y" else "0"
    r["출근예정"] = str(int(r["출근예정"]))
    r["식수"] = str(int(r["식수"]))
rows.sort(key=lambda x: x["_date"])
assert len({r["날짜"] for r in rows}) == len(rows), "날짜 중복이 남아 있음"

OUT_DIR.mkdir(parents=True, exist_ok=True)
with OUT_CSV.open("w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=COLS, extrasaction="ignore")
    w.writeheader()
    w.writerows(rows)

# --- 로그 ---
L = ["# 한빛식당 점심 기록 정제 로그 (lunch_clean_log)\n",
     "> 코드: `scripts/lunch_clean.py` · 규칙표: `workbench/day3/outputs/lunch_rules.md`. "
     "줄 수는 그 규칙을 적용할 때 남아 있던 줄에서 셌습니다.\n",
     f"- 처음 줄 수: **{start_n}줄** → 남은 줄 수: **{len(rows)}줄** "
     f"(날짜 {rows[0]['날짜']} ~ {rows[-1]['날짜']})",
     f"- '수기 집계' 줄: **{HANDWRITTEN_DECISION}** "
     + ", ".join(f"{r['날짜']}(출근예정 {r['출근예정']} · 식수 {r['식수']})"
                 for r in dropped6 + fixed6 if r["비고"].strip() == "수기 집계"),
     "",
     "| 순서 | 규칙 | 할 일 | 고친(뺀) 줄 수 | 적용 뒤 남은 줄 수 |",
     "|---:|---|---|---:|---:|"]
for o, rule, what, n, left in log:
    L.append(f"| {o} | {rule} | {what} | {n} | {left} |")
L += ["", "## R6에서 뺀 줄", "",
      "| 날짜 | 출근예정 | 식수 | 비고 |", "|---|---:|---:|---|"]
for r in dropped6:
    L.append(f"| {r['날짜']} | {r['출근예정']} | {r['식수']} | {r['비고'] or '(빈칸)'} |")
L += ["", "## R10에서 채운 출근예정", "",
      "| 날짜 | 요일 | 같은 요일 앞 4개 | 가운데 값 → 채운 값 |", "|---|---|---|---:|"]
for d, wd, prev, val in filled:
    L.append(f"| {d} | {wd} | {' · '.join(map(str, prev))} | {statistics.median(prev)} → {val} |")
OUT_LOG.write_text("\n".join(L) + "\n", encoding="utf-8")

# --- 화면 요약 ---
print(f"처음 {start_n}줄 → 남은 {len(rows)}줄")
for o, rule, what, n, left in log:
    print(f"{o:2d} {rule:4s} {n:4d}  (남은 {left})  {what}")
print("R6에서 뺀 줄:", [(r["날짜"], r["식수"], r["비고"]) for r in dropped6])
print("R10 채움:", filled)
print("->", OUT_CSV)
print("->", OUT_LOG)
