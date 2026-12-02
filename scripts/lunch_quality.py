"""한빛식당 점심 기록 진단 — 원본을 읽기만 하고 엉망인 곳을 센다(고치지 않는다).

실행: uv run python scripts/lunch_quality.py
결과: workbench/day3/outputs/lunch_quality.md
"""
import csv
import re
import sys
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")  # Windows 콘솔(cp949)에서도 한글 출력
ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "labs" / "day3" / "lab-c" / "hanbit_lunch_log.csv"
OUT = ROOT / "workbench" / "day3" / "outputs" / "lunch_quality.md"

WD = "월화수목금토일"
WD_MAP = {"Mon": "월", "Tue": "화", "Wed": "수", "Thu": "목", "Fri": "금"}
WEATHER_OK = {"맑음", "흐림", "비", "눈"}
MENU_BAD = {"돈까스", "카레라이스", "제육", "치킨마요덮밥", "김치 찌개"}
EVENT_BAD = {"외부손님", "전사교육"}


def parse_date(s):
    s = s.strip()
    m = re.fullmatch(r"(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})", s)
    if m:
        return date(int(m[1]), int(m[2]), int(m[3]))
    m = re.fullmatch(r"(\d{1,2})월 (\d{1,2})일", s)
    if m:
        mo = int(m[1])
        return date(2025 if mo >= 10 else 2026, mo, int(m[2]))
    return None


def norm_wd(s):
    s = s.strip()
    if s in WD_MAP:
        return WD_MAP[s]
    if s.endswith("요일"):
        return s[0]
    return s


def to_int(s):
    s = s.strip()
    return int(s) if re.fullmatch(r"-?\d+", s) else None


# --- 읽기(원본은 고치지 않는다) ---
text = SRC.read_text(encoding="utf-8-sig")
raw_lines = text.splitlines()
header = next(csv.reader([raw_lines[0]]))
rows = []
for i, line in enumerate(raw_lines[1:], start=2):
    if not line.strip():
        continue
    vals = next(csv.reader([line]))
    r = dict(zip(header, vals))
    r["_raw"] = line
    r["_line"] = i
    r["_date"] = parse_date(r["날짜"])
    rows.append(r)

n = len(rows)
dates = [r["_date"] for r in rows if r["_date"]]
dmin, dmax = min(dates), max(dates)
unparsed = [r for r in rows if r["_date"] is None]

is_off = lambda r: r["비고"].strip() == "휴무"
non_off = [r for r in rows if not is_off(r)]


def ex(rs, k=2):
    return "<br>".join(f"`{r['_raw']}`" for r in rs[:k]) if rs else "-"


findings = []  # (종류, 줄 수, 예시 줄들, 메모)


def add(kind, rs, note=""):
    findings.append((kind, len(rs), ex(rs), note))


# 1) 날짜 형식 섞임
add("날짜 형식 섞임 (YYYY-MM-DD 아님)",
    [r for r in rows if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", r["날짜"])],
    "`2025/10/06` · `2025.10.17` · `1월 15일` 등")

# 2) 요일 표기 섞임 / 실제 요일과 다름
add("요일 표기 섞임 (월~금 한 글자 아님)",
    [r for r in rows if r["요일"] not in list("월화수목금")],
    "`월요일` · `Mon` 등 표기만 다른 경우 포함")
mism = [r for r in rows if r["_date"] and norm_wd(r["요일"]) != WD[r["_date"].weekday()]]
add("요일이 실제 날짜의 요일과 다름", mism, "표기가 아니라 값 자체가 틀린 줄")

# 3) 같은 날짜가 두 줄
groups = defaultdict(list)
for r in rows:
    if r["_date"]:
        groups[r["_date"]].append(r)
dup_groups = {d: g for d, g in groups.items() if len(g) > 1}
dup_rows = [r for g in dup_groups.values() for r in g]
same = sum(1 for g in dup_groups.values() if len({x["_raw"] for x in g}) == 1)
rec = sum(1 for g in dup_groups.values() if any("재집계" in x["비고"] for x in g))
add("같은 날짜가 두 줄", dup_rows,
    f"날짜 {len(dup_groups)}쌍 = 완전 같은 줄 {same}쌍 + 재집계 줄 있는 쌍 {rec}쌍 + 그 밖 {len(dup_groups) - same - rec}쌍")

# 4) 휴무
add("휴무 줄 (비고 = 휴무)", [r for r in rows if is_off(r)], "출근예정 · 식수가 0")

# 5) 식수 빈칸
add("식수 빈칸", [r for r in rows if r["식수"].strip() == ""],
    "비고 `식권 기계 고장 — 집계 못 함` 줄들")

# 6) 불가능해 보이는 식수 (휴무 · 식수 빈칸 · 출근예정 빈칸 제외)
imp = []
for r in non_off:
    a, s = to_int(r["출근예정"]), to_int(r["식수"])
    if a is None or s is None or a == 0:
        continue
    if s > a or s < a * 0.2:
        imp.append(r)
add("불가능해 보이는 식수 (출근예정보다 많거나 20% 미만)", imp,
    "`9999` · `수기 집계` 27 등")

# 7) 날씨 표기 섞임 / 빈칸 (휴무 제외)
add("날씨 표기 섞임 (맑음·흐림·비·눈 외)",
    [r for r in non_off if r["날씨"].strip() and r["날씨"].strip() not in WEATHER_OK],
    "휴무 줄 제외")
add("날씨 빈칸", [r for r in non_off if not r["날씨"].strip()], "휴무 줄 제외")

# 8) 최고기온 단위 / 빈칸 (휴무 제외)
add("최고기온에 단위(℃ · °C) 붙음",
    [r for r in non_off if "℃" in r["최고기온"] or "°C" in r["최고기온"]])
add("최고기온 빈칸", [r for r in non_off if not r["최고기온"].strip()], "휴무 줄 제외")

# 9) 메뉴 · 행사 이름 섞임
add("메인메뉴 이름 섞임 (돈까스 · 카레라이스 · 제육 · 치킨마요덮밥 · 김치 찌개)",
    [r for r in rows if r["메인메뉴"].strip() in MENU_BAD])
add("행사 이름 섞임 (외부손님 · 전사교육)",
    [r for r in rows if r["행사"].strip() in EVENT_BAD])

# 10) 출근예정 빈칸 (휴무는 0이라 제외)
add("출근예정 빈칸", [r for r in non_off if not r["출근예정"].strip()], "휴무 줄 제외")

# --- 비고 ---
remark = Counter(r["비고"].strip() for r in rows if r["비고"].strip())

# --- 사람이 정할 줄 ---
human = []
for r in rows:
    note = r["비고"].strip()
    s = to_int(r["식수"])
    a = to_int(r["출근예정"])
    if note == "수기 집계":
        human.append((r, "비고 `수기 집계` — 식수가 출근예정의 20% 미만. 뺄지 ×10 보정할지 사람이 정함"))
    elif s is not None and a and s > a * 3:
        human.append((r, "식수가 출근예정의 3배 넘음 — 입력 오류로 보임(제외 여부 사람이 확인)"))
    elif note.startswith("재집계"):
        pass
# 정제 규칙으로 자동 처리되지 않는 불가능 식수도 함께 표시
shown = {r["_line"] for r, _ in human}
for r in imp:
    if r["_line"] not in shown:
        human.append((r, "불가능해 보이는 식수 — R6 규칙(뺀다)으로 처리할지 확인"))

# --- 보고서 쓰기 ---
L = []
L.append("# 한빛식당 점심 기록 진단 (lunch_quality)\n")
L.append("> (가상) 한빛정밀(주) 본사 구내식당 '한빛식당' 기록. 원본은 고치지 않고 코드로 센 값만 적었습니다. "
         "세는 코드: `scripts/lunch_quality.py`\n")
L.append("## 1. 줄 수 · 열 이름 · 날짜 범위\n")
L.append("| 항목 | 값 |\n|---|---|")
L.append(f"| 데이터 줄 수 (머리글 제외) | {n}줄 |")
L.append(f"| 열 이름 ({len(header)}개) | {' · '.join(header)} |")
L.append(f"| 날짜 범위 | {dmin} ~ {dmax} (연도 없는 `M월 D일`은 10–12월=2025, 1–9월=2026으로 해석) |")
L.append(f"| 날짜를 읽지 못한 줄 | {len(unparsed)}줄 |")
L.append("")
L.append("## 2. 엉망인 곳 — 종류별 표\n")
L.append("예시는 원본 줄을 글자 그대로 옮겼습니다. 한 줄이 여러 종류에 함께 걸릴 수 있어 줄 수의 합이 전체 줄 수와 같지 않습니다.\n")
L.append("| 종류 | 줄 수 | 예시 2개(원본 그대로) | 메모 |\n|---|---:|---|---|")
for kind, cnt, e, note in findings:
    L.append(f"| {kind} | {cnt} | {e} | {note} |")
L.append("")
L.append("## 3. 비고 열에 나오는 글\n")
L.append("| 비고 | 줄 수 |\n|---|---:|")
for k, v in remark.most_common():
    L.append(f"| {k} | {v} |")
L.append(f"| (빈칸) | {n - sum(remark.values())} |")
L.append("")
L.append("## 4. 사람이 정해야 할 줄\n")
if human:
    L.append("| 날짜 | 출근예정 | 식수 | 비고 | 왜 사람이 정해야 하나 |\n|---|---:|---:|---|---|")
    for r, why in human:
        L.append(f"| {r['날짜']} | {r['출근예정'] or '(빈칸)'} | {r['식수'] or '(빈칸)'} | {r['비고'] or '(빈칸)'} | {why} |")
else:
    L.append("없음")
L.append("")
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text("\n".join(L) + "\n", encoding="utf-8")

# --- 화면 요약 ---
print(f"줄 수 {n} / 날짜 범위 {dmin} ~ {dmax} / 열 {len(header)}개")
for kind, cnt, _, _ in findings:
    print(f"{cnt:4d}  {kind}")
print("비고:", dict(remark))
print("사람이 정할 줄:")
for r, why in human:
    print(f"  {r['날짜']} 출근예정={r['출근예정']} 식수={r['식수']} 비고={r['비고']!r}")
print("->", OUT)
