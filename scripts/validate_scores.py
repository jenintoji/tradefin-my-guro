"""2일차: 뉴스 채점 결과(news_scored.jsonl) 형식 검증.

검사 항목
  1. 줄 수가 기대값(기본 100)과 같은가
  2. news_sent_0_10이 0~10 정수인가 (bool 제외)
  3. label이 점수 대역과 맞는가: 0-2 severe, 3-4 high, 5 watch, 6-10 low
  4. evidence가 원문 headline 또는 body_short 안에 글자 그대로 있는가

원문은 news_id로 찾는다. 검증만 하며 채점이나 수정은 하지 않는다.
실행: uv run python scripts/validate_scores.py [--expected 100]
위반이 있으면 종료 코드 1.
"""

import argparse
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCORED = ROOT / "workbench/day2/outputs/news_scored.jsonl"
SOURCE = ROOT / "data/checkpoints/d2_news.csv"


def band(score: int) -> str:
    if score <= 2:
        return "severe"
    if score <= 4:
        return "high"
    if score == 5:
        return "watch"
    return "low"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--expected", type=int, default=100)
    ap.add_argument("--file", type=Path, default=SCORED)
    args = ap.parse_args()
    scored = args.file.resolve()

    with SOURCE.open(encoding="utf-8-sig", newline="") as f:  # 원본 CSV에 BOM이 있음
        src = {r["news_id"]: r for r in csv.DictReader(f)}

    lines = scored.read_text(encoding="utf-8").splitlines()
    violations: list[tuple[int, str, str]] = []  # (줄 번호, news_id, 사유)

    if len(lines) != args.expected:
        violations.append((0, "-", f"줄 수 {len(lines)} ≠ 기대 {args.expected}"))

    for no, line in enumerate(lines, start=1):
        try:
            r = json.loads(line)
        except json.JSONDecodeError as e:
            violations.append((no, "?", f"JSON 해석 실패: {e}"))
            continue
        nid = r.get("news_id", "?")
        s = r.get("news_sent_0_10")

        if not (isinstance(s, int) and not isinstance(s, bool) and 0 <= s <= 10):
            violations.append((no, nid, f"점수가 0~10 정수가 아님: {s!r}"))
        elif r.get("label") != band(s):
            violations.append((no, nid, f"라벨 불일치: 점수 {s} → {band(s)}, 실제 {r.get('label')!r}"))

        row = src.get(nid)
        if row is None:
            violations.append((no, nid, "원문에 없는 news_id"))
            continue
        ev = r.get("evidence", "")
        if not ev or (ev not in row["headline"] and ev not in row["body_short"]):
            violations.append((no, nid, f"evidence가 원문에 그대로 없음: {ev!r}"))

    print(f"검사 파일: {scored} ({len(lines)}줄)")
    if not violations:
        print("위반 없음")
        return 0
    print(f"위반 {len(violations)}건")
    print("| 줄 | news_id | 사유 |\n|---|---|---|")
    for no, nid, why in violations:
        print(f"| {no} | {nid} | {why} |")
    return 1


if __name__ == "__main__":
    sys.exit(main())
