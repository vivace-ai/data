"""6장에서 손으로 하던 검산을 코드로 옮긴 것. data/clean/chinese.parquet을 검사한다."""

import pandas as pd
import pytest

KEY = ["시군명", "사업장명", "인허가일자"]


@pytest.fixture(scope="module")
def shops() -> pd.DataFrame:
    return pd.read_parquet("data/clean/chinese.parquet")


def test_시군은_서른한_곳이다(shops):
    n = shops["시군명"].nunique()
    assert n == 31, f"시군명이 {n}가지다"


def test_한_가게는_한_줄이다(shops):
    n = int(shops.duplicated(KEY).sum())
    assert n == 0, f"겹친 줄이 {n}줄 있다"


def test_영업_상태는_둘뿐이다(shops):
    assert set(shops["영업상태명"]) == {"영업", "폐업"}


def test_폐업한_가게에만_폐업일이_있다(shops):
    closed = shops["영업상태명"] == "폐업"
    assert shops.loc[closed, "폐업일자"].notna().all()
    assert shops.loc[~closed, "폐업일자"].isna().all()


def test_폐업일은_개업일보다_빠르지_않다(shops):
    closed = shops.dropna(subset=["폐업일자"])
    assert (closed["폐업일자"] >= closed["인허가일자"]).all()
