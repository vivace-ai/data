"""지하철 승차 자료의 검산. data/clean/subway.parquet을 검사한다."""

import pandas as pd
import pytest

KEY = ["사용월", "호선명", "지하철역"]


@pytest.fixture(scope="module")
def rides() -> pd.DataFrame:
    return pd.read_parquet("data/clean/subway.parquet")


def test_빠진_달이_없다(rides):
    first, last = rides["사용월"].min(), rides["사용월"].max()
    expected = (last // 100 - first // 100) * 12 + last % 100 - first % 100 + 1
    assert rides["사용월"].nunique() == expected


def test_한_달에_한_역은_한_줄이다(rides):
    n = int(rides.duplicated(KEY).sum())
    assert n == 0, f"겹친 줄이 {n:,}줄 있다"


def test_모든_역에_시도가_붙어_있다(rides):
    n = rides.loc[rides["시도"].isna(), "역"].nunique()
    assert n == 0, f"시도를 모르는 역이 {n}곳이다"


def test_이름이_같은_두_역을_가른다(rides):
    found = rides[rides["역"] == "양평"].groupby("호선명")["시도"].first()
    assert found.to_dict() == {"5호선": "서울", "중앙선": "경기"}
