"""design.md의 색 토큰을 읽어 글자/바탕 대비(WCAG 2.x)를 계산한다.

실행: uv run python scripts/d3_contrast.py
출력: Markdown 대비 표(design.md 5절에 붙인다). 4.5 미만이 있으면 종료 코드 1.
"""
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
DESIGN = Path("workbench/day3/outputs/design.md")

# (글자 토큰, 바탕 토큰, 쓰는 곳)
PAIRS = [
    ("--color-text", "--color-surface", "본문 · 제목 · KPI 숫자 / 카드 면"),
    ("--color-text", "--color-bg", "제목 · 본문 / 페이지 배경"),
    ("--color-text-muted", "--color-surface", "보조 글자 · 표 머리 / 카드 면"),
    ("--color-text-muted", "--color-bg", "보조 글자 · 바닥글 / 페이지 배경"),
    ("--color-accent", "--color-surface", "지금 선 값 · 링크 / 카드 면"),
    ("--color-surface", "--grade-s", "S 라벨 칩(흰 글자 / S 색)"),
    ("--color-surface", "--grade-a", "A 라벨 칩(흰 글자 / A 색)"),
    ("--color-surface", "--grade-b", "B 라벨 칩(흰 글자 / B 색)"),
    ("--color-surface", "--grade-c", "C 라벨 칩(흰 글자 / C 색)"),
]


def read_tokens(text: str) -> dict[str, str]:
    rows = re.findall(r"^\|\s*`(--[\w-]+)`\s*\|\s*`(#[0-9A-Fa-f]{6})`", text, re.M)
    return {name: hexv.upper() for name, hexv in rows}


def luminance(hexv: str) -> float:
    def ch(c: int) -> float:
        s = c / 255
        return s / 12.92 if s <= 0.04045 else ((s + 0.055) / 1.055) ** 2.4

    r, g, b = (int(hexv[i : i + 2], 16) for i in (1, 3, 5))
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def ratio(fg: str, bg: str) -> float:
    a, b = sorted((luminance(fg), luminance(bg)), reverse=True)
    return (a + 0.05) / (b + 0.05)


def main() -> int:
    tokens = read_tokens(DESIGN.read_text(encoding="utf-8"))
    print("| 글자 | 바탕 | 쓰는 곳 | 대비 | 4.5 이상 |")
    print("|---|---|---|---:|---|")
    fails = 0
    for fg, bg, where in PAIRS:
        r = ratio(tokens[fg], tokens[bg])
        ok = r >= 4.5
        fails += not ok
        print(f"| `{fg}` {tokens[fg]} | `{bg}` {tokens[bg]} | {where} | {r:.2f} : 1 | {'예' if ok else '아니오'} |")
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
