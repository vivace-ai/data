"""수집기의 검산. 서버를 부르지 않고 확인할 수 있는 것만 본다."""

import json
from pathlib import Path

import pytest

from collect import hide, months, read_error

FILES = sorted(Path("data/raw/api").glob("*.json"))


def test_해를_넘겨도_달이_이어진다():
    assert months(202511, 202602) == [202511, 202512, 202601, 202602]


def test_오류_문구에서_키를_가린다():
    text = "Max retries exceeded with url: /my-secret/json/CardSubwayTime/1/5/"
    assert "my-secret" not in hide(text, "my-secret")


def test_XML로_온_오류를_읽는다():
    xml = "<RESULT><CODE>INFO-100</CODE><MESSAGE><![CDATA[인증키가\n유효하지 않습니다.]]></MESSAGE></RESULT>"
    assert read_error(xml).code == "INFO-100"


def test_받은_달_사이에_빠진_달이_없다():
    have = [int(f.stem) for f in FILES]
    assert have == months(have[0], have[-1])


@pytest.mark.parametrize("path", FILES, ids=lambda f: f.stem)
def test_서버가_말한_줄_수만큼_받았다(path):
    record = json.loads(path.read_text(encoding="utf-8"))
    assert len(record["rows"]) == record["total"]
    assert {row["USE_MM"] for row in record["rows"]} == {path.stem}
