"""2일차: 정제 결과(d2_buyers_clean.csv) 검증 테스트.

실행(저장소 맨 위 폴더에서):
    uv run python scripts/clean_buyers.py
    uv run pytest workbench/day2/tests -q
"""
from pathlib import Path

import pandas as pd
import pytest

CLEAN = Path(__file__).resolve().parents[1] / "outputs" / "d2_buyers_clean.csv"


@pytest.fixture(scope="module")
def df():
    assert CLEAN.exists(), f"{CLEAN}가 없습니다. scripts/clean_buyers.py를 먼저 실행하세요."
    return pd.read_csv(CLEAN)


def test_row_count(df):
    assert len(df) == 150


def test_buyer_id_unique(df):
    assert df["buyer_id"].notna().all()
    assert df["buyer_id"].is_unique


def test_currency_four_kinds(df):
    assert set(df["ccy_clean"]) == {"USD", "EUR", "JPY", "CNY"}


@pytest.mark.parametrize("col", ["amt_num", "ar_balance_usd"])
def test_amount_non_negative(df, col):
    assert df[col].notna().all(), f"{col}에 빈칸이 있습니다"
    assert (df[col] >= 0).all(), f"{col}에 음수가 있습니다: {df.loc[df[col] < 0, 'buyer_id'].tolist()}"


def test_b072_unit_flag(df):
    row = df.loc[df["buyer_id"] == "B072"].iloc[0]
    assert row["unit_flag"] == 1
    assert row["amt_num"] == pytest.approx(8320)  # 8,320,000 ÷ 1,000 = 연령별 잔액 합계와 같음
