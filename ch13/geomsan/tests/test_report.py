"""보고서의 검산. 글과 숫자가 서로 맞는지 확인한다."""

import json
import re
from pathlib import Path

REPORT = Path("report")


def numbers() -> dict:
    return json.loads((REPORT / "numbers.json").read_text(encoding="utf-8"))


def test_글의_틀에는_손으로_적은_숫자가_없다():
    template = (REPORT / "template.md").read_text(encoding="utf-8")
    outside = re.sub(r"\{[^}]*\}", "", template)
    assert re.findall(r"\d+", outside) == []


def test_틀이_찾는_이름이_모두_계산되어_있다():
    template = (REPORT / "template.md").read_text(encoding="utf-8")
    wanted = set(re.findall(r"\{([^}:]+)", template))
    assert wanted <= set(numbers())


def test_글에_적힌_차이가_계산한_차이와_같다():
    text = (REPORT / "report.md").read_text(encoding="utf-8")
    assert f"차이는 {numbers()['차이']:.2f}%p다" in text


def test_제목이_구간과_맞는다():
    n = numbers()
    title = (REPORT / "report.md").read_text(encoding="utf-8").splitlines()[0]
    covers_zero = n["하한"] <= 0 <= n["상한"]
    assert covers_zero == ("판단할 수 없다" in title), (
        "구간과 제목의 내용이 서로 맞지 않는다"
    )
