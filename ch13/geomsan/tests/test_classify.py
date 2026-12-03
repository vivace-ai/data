"""분류기의 검산. 모델을 부르지 않고 확인할 수 있는 것만 본다."""

import pandas as pd

from classify import LABELS, UNREAD, parse


def test_약속한_꼴의_줄을_읽는다():
    assert parse("12: 건설\n13: 모름", {12, 13}) == {12: "건설", 13: "모름"}


def test_범주_이름이_다르면_읽지_않는다():
    assert (
        parse("12: 건설업\n13: **제조**\n14: 교육 (추정)", {12, 13, 14}) == {}
    )


def test_덧붙인_말과_묻지_않은_번호는_버린다():
    assert parse("요청하신 결과입니다.\n12: 건설\n99: 제조", {12}) == {
        12: "건설"
    }


def test_표본의_모든_곳에_답이_하나씩_있다():
    labels = pd.read_csv("data/llm/labels.csv")
    assert labels["번호"].tolist() == list(range(1, 601))
    assert set(labels["답"]) <= {*LABELS, UNREAD}
