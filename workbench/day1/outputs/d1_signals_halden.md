# Halden Industrial Supplies Ltd. — 대금 지급 위험 신호 점검 (1일차 A-2 · 프롬프트 A1)

> **가상(FICTIONAL) 기업 · 교육용.** 원천: `data/day1/reports/halden_fictional_annual_report.md` (FY2026, 2025-07-01 ~ 2026-06-30)
> 역할: 수출기업 신용관리 분석가 · 맥락: 이 바이어에게 **60일 외상(O/A, Open Account: 서류 없이 물품을 먼저 보내고 나중에 송금받는 방식)** 으로 수출 · **결정은 사람이 합니다.**
> 계산 코드: `scripts/d1_halden_ratios.py` (`uv run python scripts/d1_halden_ratios.py`) · 작성일 2026-11-30

---

## 1. 체크리스트 8개 유형 점검 결과

| # | 유형 | 판정 | 심각도 |
|---|---|---|:---:|
| 1 | 계속기업 불확실성 | 발견 | 상 |
| 2 | 유동성 부족 | 발견 | 상 |
| 3 | 차입 약정 위반 | 발견 | 상 |
| 4 | 차입 만기 | 발견 | 상 |
| 5 | 매출 감소 · 영업손실 | 발견 | 중 |
| 6 | 자본잠식 | **명시되지 않음** | — |
| 7 | 결제조건 변경 | 발견 | 상 |
| 8 | 구조조정 | **명시되지 않음** | — |

## 2. 위험 신호 표

| 신호 | 원문 인용 | 위치 | 심각도 |
|---|---|---|:---:|
| **① 계속기업 불확실성** — 감사인이 '중요한 불확실성(Material uncertainty, 회사가 계속 영업할 수 있을지 의심이 드는 상태)'을 강조 | "these events or conditions, along with the other matters set out in note 2, indicate that a material uncertainty exists that may cast significant doubt on the Company's ability to continue as a going concern." | [H5] 감사보고서, p.14 | 상 |
| ① 경영진도 동일하게 인정 — 하방 시나리오(매출 −5%)에서 약정 미달 | "In a reasonably possible downside scenario, in which revenue is 5% below the base case, the Company would not meet the minimum EBITDA covenant at 31 December 2026 and would require a further waiver from the bank." | [H8] Note 2, p.21 | 상 |
| **② 유동성 부족** — 기본 시나리오에서도 최소 여유자금이 £0.9m에 불과 | "In the base case the Company operates within its facilities, with minimum headroom of £0.9 million in November 2026." | [H8] Note 2, p.21 | 상 |
| ② 공급망금융(Supplier finance, 은행이 공급사에 먼저 대금을 지급해 주는 프로그램) 한도 70% 축소 — 이용액 £7.6m 대비 새 한도 £3.0m | "Following its annual review, the bank reduced the programme limit from £10.0 million to £3.0 million with effect from 1 August 2026." | [H8] Note 16, p.31 | 상 |
| ② 현금 감소 £2,860k → £1,140k (−60.1%) | "Cash and cash equivalents \| 1,140 \| 2,860" | [H7] 재무상태표, p.19 | 중 |
| **③ 차입 약정 위반** — 레버리지 약정(순차입금/EBITDA ≤ 3.0배) 위반, 은행이 면제(waiver) | "The Company did not meet the leverage covenant (net debt to EBITDA of not more than 3.0 times) at the 31 March 2026 test date." | [H8] Note 15, p.30 | 상 |
| ③ 면제 조건으로 한도 축소 · 금리 인상 · 새 EBITDA 약정 부과 | "(i) the facility limit was reduced from £15.0 million to £11.0 million; (ii) the margin increased from 2.25% to 3.75% over SONIA; (iii) until the facility is refinanced, the leverage covenant is replaced by a minimum EBITDA covenant of £2.5 million for the twelve months to 31 December 2026" | [H8] Note 15, p.30 | 상 |
| **④ 차입 만기** — 회전신용한도(RCF, 한도 안에서 빌리고 갚기를 반복하는 대출) 2027-03-31 만기, 연장 미합의 → 전액 유동부채로 분류 | "The facility expires on 31 March 2027. Discussions on a renewal have commenced, but no terms had been agreed at the date of approval of these financial statements." | [H8] Note 15, p.30 | 상 |
| ④ 은행 담보가 전 자산에 설정 — 무담보 외상채권자(우리)는 후순위 | "is secured by a fixed and floating charge over all of the Company's assets." | [H8] Note 15, p.30 | 중 |
| **⑤ 매출 감소 · 영업손실** | "Revenue was £86.4 million (2025: £93.0 million), a decrease of 7.0%" / "we reported an operating loss of £0.9 million (2025: operating profit of £3.5 million)." | [H1] CEO 리뷰, p.3 | 중 |
| ⑤ EBITDA 급감 £5.5m → £1.1m (−80%) — 새 약정 £2.5m과 £1.4m 격차 | "EBITDA (£m) \| 1.1 \| 5.5" | [H2] KPI, p.4 | 상 |
| **⑥ 자본잠식** | **명시되지 않음** — 순자산 £21,110k, 이익잉여금 £19,110k로 양(+)이며 자본금(£2,000k)을 웃돎. 다만 당기순손실로 자본 £1,770k 감소 | [H7] p.19 | — |
| **⑦ 결제조건 변경 (공급사 쪽)** — 아시아 공급사 결제기간 60 → 90일 연장, 매입의 약 35%는 신용장(L/C, 은행이 대금 지급을 보증하는 서류)에서 O/A로 전환 | "extending standard payment terms from 60 to 90 days from the bill of lading date and replacing documentary letters of credit with open account terms for suppliers representing approximately 35% of our purchases." | [H3] 재무 리뷰, p.5 | 상 |
| ⑦ 결제기간 연장이 공급망금융(현재 축소됨)을 전제로 합의됨 | "Certain suppliers agreed to extended payment terms on the basis that early payment would be available under the programme." | [H8] Note 16, p.31 | 상 |
| ⑦ 매출채권 장기화 · 연체 증가 — 60일 초과 연체 £0.9m → £2.6m (2.9배) | "Trade receivables more than 60 days past due were £2.6 million (2025: £0.9 million)." | [H8] Note 13, p.28 | 중 |
| **⑧ 구조조정** | **명시되지 않음** — "We have taken decisive action on costs and working capital" ([H1] p.3) 문구는 있으나 인력 감축 · 사업 매각 등 구조조정 내용은 없음. 관리비는 오히려 £11,870k → £12,310k 증가 | [H1] p.3, [H6] p.18 | — |
| (추가) 고객 집중 — 최대 고객 31%, 상위 3개 52% | "Our largest customer accounted for 31% of revenue (2025: 24%) and our three largest customers for 52% (2025: 44%)." | [H4] 주요 위험, p.7 | 중 |

## 3. 안심 요소 표

| 안심 요소 | 원문 인용 | 위치 | 유의점 |
|---|---|---|---|
| 모회사 £4.0m 현금 증자 완료 (2026-09-05) | "Altmoor Holdings Ltd, the Company's parent company, subscribed £4.0 million in cash for 4,000,000 new ordinary shares of £1 each." | [H8] Note 24, p.34 | 모회사 지원 의지는 확인. 다만 경영진 전망(Note 2)에 이미 반영된 상태에서도 불확실성이 남음 |
| 은행이 약정 위반을 면제 — 거래 관계 유지 | "On 12 May 2026 the bank agreed to waive the covenant breach for the March and June 2026 test dates" | [H3] p.5 | 면제 대가로 조건이 크게 불리해짐 |
| 감사의견은 적정(수정되지 않음) | "Our opinion is not modified in respect of this matter." | [H5] p.14 | 강조사항(계속기업)은 별도로 존재 |
| 자본잠식 없음 · 순자산 양(+) | "Net assets \| 21,110 \| 22,880" | [H7] p.19 | 영업권·무형자산 제외 유형순자산 £17,150k |
| 영업현금흐름 플러스 | "Net cash generated from operating activities was £1.9 million (2025: £4.6 million), of which working capital initiatives contributed £4.4 million." | [H3] p.5 | 운전자본 효과(£4.4m)를 빼면 사실상 마이너스 — 공급사 결제 지연에 기댄 현금 |
| 자사 매출채권 91%를 신용보험으로 보호 | "91% of gross trade receivables (2025: 89%) were covered by trade credit insurance with Arcbridge Credit Insurance Ltd." | [H8] Note 13, p.28 | Halden의 자산 질에 대한 안심이지, **우리 채권**을 보호하는 것은 아님 |
| 배당 금지 — 현금 사외유출 차단 | "(iv) no dividends may be paid until the facility is refinanced." | [H8] Note 15, p.30 | 채권자 입장에서 긍정적 |
| 최대 고객과의 거래 확대 | "whose purchases from us grew by 20% during the year." | [H1] p.3 | 동시에 고객 집중 · 90일 결제조건 전환의 원인 |

## 4. 핵심 재무 비율 (계산식 · 코드: `scripts/d1_halden_ratios.py`)

| 지표 | 계산식 | FY2026 | FY2025 | 방향 |
|---|---|---:|---:|:---:|
| 매출 증감률 | (86,420 − 92,950) / 92,950 | −7.0% | — | ▼ |
| 매출총이익률 | 매출총이익 / 매출 | 20.4% | 23.0% | ▼ |
| 영업이익률 | 영업손익 / 매출 | −1.1% | 3.8% | ▼ |
| 유동비율 | 유동자산 / 유동부채 | 1.40배 | 2.37배 | ▼ |
| 당좌비율 | (유동자산 − 재고) / 유동부채 | 0.73배 | 1.16배 | ▼ |
| 부채비율 | 총부채 / 자본 | 161.4% | 138.9% | ▼ |
| 순차입금/EBITDA | (은행차입 − 현금) / EBITDA | 6.57배 | 1.12배 | ▼ (약정 3.0배) |
| 이자보상(EBITDA 기준) | EBITDA / 금융비용 | 0.89배 | 5.61배 | ▼ |
| 매출채권회전일수 | 매출채권 / 매출 × 365 | 79.0일 | 58.7일 | ▼ |
| 매입채무회전일수 | 매입채무 / 매출원가 × 365 | 88.0일 | 62.0일 | ▼ (지급 지연) |
| 60일 초과 연체 비중 | 2.6 / 18.7 (순채권 기준) | 13.9% | — | ▼ |

> 참고: EBITDA 약정(£2.5m)은 **2026년 1~12월** 12개월 기준이고, 보고서의 EBITDA £1.1m은 **2025-07 ~ 2026-06** 회계연도 기준이므로 기간이 다릅니다. 격차 £1.4m은 방향을 보여 주는 참고치이며, 실제 달성 가능성은 **확인 필요**입니다.

## 5. 우리(60일 O/A 수출자) 관점의 시사점 — 판단 참고용

| 시점 | 이벤트 | 우리에게 의미 |
|---|---|---|
| 2026-08-01 | 공급망금융 한도 £10m → £3m | 조기결제를 믿고 90일에 동의한 공급사가 조건 단축을 요구할 가능성 → Halden 현금 압박 |
| **2026-11 (현재)** | 기본 시나리오 최소 여유자금 £0.9m | 지금이 자금 사정이 가장 빠듯한 구간 |
| 2026-12-31 | 최소 EBITDA £2.5m 약정 시험 | 미달 시 추가 면제 필요 — 은행 판단에 생존 의존 |
| 2027-03-31 | RCF £8.4m 만기 | 연장 실패 시 지급불능 위험 급증 |

- 주요 공급사 결제가 90일로 늘어난 상황에서 우리 60일 조건 유지가 어렵거나, 90일 연장 요청이 올 가능성이 있습니다(추정).
- 검토 가능한 대안(결정은 담당자): 신용한도 축소 · 선적 분할, 단기수출보험(수출대금 미회수를 보상하는 보험) 인수 가능 여부 확인, 일부 선급금 또는 L/C 전환 요청, 연체 발생 시 즉시 선적 중단 기준 설정. 각 대안의 실행 가능성은 **확인 필요**입니다.

## 6. 세 줄 요약

1. 감사인과 경영진이 모두 **계속기업 불확실성**을 명시했고, 레버리지 약정 위반 → 면제(한도 축소 · 금리 인상) → **2026-12 EBITDA 약정**과 **2027-03 RCF 만기**가 연이어 기다립니다.
2. 현금은 60% 줄었고(£1.1m), 당좌비율 0.73배, 기본 시나리오 최소 여유자금 £0.9m(2026-11)에 공급망금융 한도까지 £3m으로 축소되어 **유동성이 매우 빠듯**하며, Halden은 공급사 결제를 60→90일로 늘려 버텨 왔습니다.
3. 모회사 £4.0m 증자 · 자본잠식 없음 · 적정의견은 안심 요소이나, 은행이 전 자산 담보를 갖고 있어 **무담보 60일 O/A 채권자의 회수 위험은 '상'** 으로 판단되며, 외상 조건 지속 여부는 보험 · 한도 조정과 함께 담당자가 결정해야 합니다.

---

**검토 범위:** 원문 [H1]~[H8] 전 구간을 대조했습니다. 인용은 원문 문자열을 그대로 옮겼고(표 셀 인용은 `항목 | 2026 | 2025` 형식), 비율 11종은 스크립트로 재계산하여 보고서 KPI(매출채권일수 79 · 매입채무일수 88 · 순차입금 £7.2m/£6.1m · 매출총이익률 20.4%/23.0%)와 일치함을 확인했습니다. 심각도(상/중/하)와 시사점은 분석자의 판단이며, 강사 기준값(14:40 공개)과의 대조는 아직 하지 않았습니다.
