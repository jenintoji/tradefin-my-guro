# 뉴스 채점 평가 — news_score_v1

- 대상: `workbench/day2/outputs/news_scored.jsonl`(100건) 중 정답이 있는 20건
- 정답: `data/checkpoints/d2_news_answer.csv` (20건, 매칭 20건, 누락 없음)
- 채점 방식: Claude가 `prompts/news_score_v1.md` 규칙으로 직접 읽고 채점(외부 API · 키워드 규칙 미사용, 채점 시 정답 미열람)
- 계산 코드: `scripts/eval_scores.py` (`uv run python scripts/eval_scores.py`)

## 지표

| 지표 | 계산식 | 계산 | 값 |
|---|---|---|---|
| MAE(평균 절대 오차) | Σ\|내 점수 − 정답\| / n | 9 / 20 | **0.45** |
| ±2 이내 비율 | #(\|오차\| ≤ 2) / n | 20 / 20 | **100%** |
| 라벨 일치율 | #(내 라벨 = 정답 라벨) / n | 18 / 20 | **90%** |

## 건별 비교 (오차 큰 순)

| news_id | 내 점수 | 정답 | 오차 | 내 라벨 | 정답 라벨 |
|---|---|---|---|---|---|
| N01339 | 4 | 5 | 1 | high ✗ | watch |
| N01343 | 4 | 5 | 1 | high ✗ | watch |
| N01314 | 4 | 3 | 1 | high | high |
| N01321 | 7 | 8 | 1 | low | low |
| N01347 | 9 | 10 | 1 | low | low |
| N01356 | 7 | 8 | 1 | low | low |
| N01360 | 8 | 9 | 1 | low | low |
| N01361 | 7 | 8 | 1 | low | low |
| N01371 | 4 | 3 | 1 | high | high |
| N01295 | 7 | 7 | 0 | low | low |
| N01311 | 0 | 0 | 0 | severe | severe |
| N01312 | 7 | 7 | 0 | low | low |
| N01327 | 7 | 7 | 0 | low | low |
| N01334 | 5 | 5 | 0 | watch | watch |
| N01351 | 9 | 9 | 0 | low | low |
| N01354 | 0 | 0 | 0 | severe | severe |
| N01357 | 7 | 7 | 0 | low | low |
| N01374 | 2 | 2 | 0 | severe | severe |
| N01381 | 9 | 9 | 0 | low | low |
| N01383 | 7 | 7 | 0 | low | low |

## 차이가 가장 큰 2건

최대 오차는 1점이며 9건이 같습니다. 그중 라벨 대역까지 바뀐 2건을 골랐습니다.

| news_id | 원문(headline / body_short) | 내 점수 → 정답 | 이유 |
|---|---|---|---|
| N01339 | "Nilora Water & Wastewater Authority warns margins will narrow on higher input costs" / "Management expects operating margin to fall by about 19 points this year." | 4 (high) → 5 (watch) | '19포인트'라는 폭을 '뚜렷한 부정'으로 보았으나, 척도상 원가 상승에 따른 이익률 하락 '전망'은 5(약한 부정)입니다. |
| N01343 | "Ralora Kogyo K.K., 분기 매출 12% 감소" / "수요 둔화와 프로젝트 지연이 원인으로 꼽혔다." | 4 (high) → 5 (watch) | 매출 감소를 '실적 둔화 전망'보다 무겁게 보았으나, 감원 · 대금 지연 같은 지급 직결 신호가 없어 정답은 5입니다. |

## 해석과 다음 판 후보

- 심각(severe) 3건은 점수와 라벨이 모두 맞았습니다. 오차는 전부 1점 이내입니다.
- 틀린 방향이 일정합니다. 실적 악화(매출 감소 · 이익률 하락)는 한 단계 비관적으로, 중립 소식은 7로 몰아 매겨 정답(8)보다 1점 낮게 주는 경향이 있습니다.
- `news_score_v2.md` 후보: "매출 감소 · 이익률 하락은 지급 직결 신호(감원 · 대금 지연 · 결제기간 연장 요청)가 없으면 5" 같은 문장을 [척도] 5에 더하는 안. 채점 중 같은 이유로 4를 준 N01377(분기 매출 17% 감소) · N01393(분기 적자 확대)도 이 기준이면 다시 봐야 합니다. 정답 20건 밖이라 맞는지는 **확인 필요**입니다.
