"""2일차: 뉴스 채점 결과를 정답(20건)과 비교해 평가 지표를 계산한다.

지표 (정답이 있는 news_id만 대상, n = 매칭 건수)
  MAE          = Σ|pred - true| / n
  ±2 이내 비율 = #(|pred - true| <= 2) / n
  라벨 일치율  = #(label == label_true) / n

실행: uv run python scripts/eval_scores.py
출력: Markdown(지표 표 · 건별 비교 표, 오차 큰 순). eval.md 작성에 쓴다.
"""

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCORED = ROOT / "workbench/day2/outputs/news_scored.jsonl"
ANSWER = ROOT / "data/checkpoints/d2_news_answer.csv"
SOURCE = ROOT / "data/checkpoints/d2_news.csv"


def read_csv(p: Path) -> dict[str, dict]:
    with p.open(encoding="utf-8-sig", newline="") as f:
        return {r["news_id"]: r for r in csv.DictReader(f)}


def main() -> None:
    pred = {}
    for line in SCORED.read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        pred[r["news_id"]] = r
    ans = read_csv(ANSWER)
    src = read_csv(SOURCE)

    missing = [k for k in ans if k not in pred]
    rows = []
    for nid, a in ans.items():
        if nid not in pred:
            continue
        p, t = pred[nid]["news_sent_0_10"], int(a["news_sent_0_10_true"])
        rows.append({
            "news_id": nid, "pred": p, "true": t, "err": abs(p - t),
            "label": pred[nid]["label"], "label_true": a["label_true"],
            "headline": src[nid]["headline"], "body": src[nid]["body_short"],
        })

    n = len(rows)
    mae = sum(r["err"] for r in rows) / n
    within2 = sum(r["err"] <= 2 for r in rows)
    label_ok = sum(r["label"] == r["label_true"] for r in rows)

    print(f"정답 {len(ans)}건 · 매칭 {n}건 · 누락 {missing or '없음'}\n")
    print("| 지표 | 계산 | 값 |\n|---|---|---|")
    print(f"| MAE | {sum(r['err'] for r in rows)} / {n} | {mae:.2f} |")
    print(f"| ±2 이내 비율 | {within2} / {n} | {within2 / n:.0%} |")
    print(f"| 라벨 일치율 | {label_ok} / {n} | {label_ok / n:.0%} |\n")

    rows.sort(key=lambda r: (-r["err"], r["news_id"]))
    print("| news_id | 내 점수 | 정답 | 오차 | 내 라벨 | 정답 라벨 |\n|---|---|---|---|---|---|")
    for r in rows:
        mark = "" if r["label"] == r["label_true"] else " ✗"
        print(f"| {r['news_id']} | {r['pred']} | {r['true']} | {r['err']} | {r['label']}{mark} | {r['label_true']} |")


if __name__ == "__main__":
    main()
