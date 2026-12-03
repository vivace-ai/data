"""서울 열린데이터광장 OpenAPI에서 지하철 시간대별 승하차를 달 단위로 받아 쌓는다.

    uv run collect.py 202601 202609          아홉 달을 받는다
    uv run collect.py 201501 209912          처음부터 지금 있는 달까지 받는다
    uv run collect.py 202609 202609 --force  이미 받은 달도 다시 받는다

받은 것은 손대지 않고 data/raw/api/사용월.json에 그대로 둔다.
"""

import json
import logging
import os
import re
import sys
import time
from datetime import datetime
from pathlib import Path

import requests
from dotenv import load_dotenv

SERVICE = "CardSubwayTime"
PAGE = 1000  # 한 번에 요청할 수 있는 줄 수의 상한
OUT = Path("data/raw/api")
NO_DATA = "INFO-200"

log = logging.getLogger("collect")


class ApiError(Exception):
    """서버가 돌려준 오류. 코드와 메시지를 함께 든다."""

    def __init__(self, code: str, message: str):
        super().__init__(f"{code} {message}")
        self.code = code


def months(first: int, last: int) -> list[int]:
    """202511, 202602 → [202511, 202512, 202601, 202602]"""
    out, month = [], first
    while month <= last:
        out.append(month)
        month = month + 89 if month % 100 == 12 else month + 1
    return out


def hide(text: str, key: str) -> str:
    """오류 문구에는 주소가 들어 있고, 주소에는 키가 들어 있다. 가린다."""
    return text.replace(key, "***")


def read_error(text: str) -> ApiError:
    """이 서버는 JSON으로 요청해도 어떤 오류는 XML로 답한다."""
    code = re.search(r"<CODE>(.*?)</CODE>", text, re.DOTALL)
    message = re.search(r"<!\[CDATA\[(.*?)\]\]>", text, re.DOTALL)
    if not code:
        return ApiError("?", " ".join(text.split())[:80])
    words = " ".join(message.group(1).split()) if message else ""
    return ApiError(code.group(1).strip(), words)


def fetch(base: str, key: str, month: int, start: int, end: int) -> dict:
    """한 쪽을 받아 온다. 통신이 실패하면 세 번까지 요청한다."""
    url = f"{base}/{key}/json/{SERVICE}/{start}/{end}/{month}/"
    for attempt in range(1, 4):
        try:
            response = requests.get(url, timeout=30)
            response.raise_for_status()
            break
        except requests.RequestException as error:
            reason = hide(str(error), key)
            if attempt == 3:
                raise ApiError("NETWORK", reason) from None
            log.warning("%s 다시 요청한다(%d/3): %s", month, attempt, reason)
            time.sleep(2**attempt)
    try:
        body = response.json()
    except ValueError:
        raise read_error(response.text) from None
    if SERVICE not in body:
        result = body.get("RESULT", {})
        raise ApiError(result.get("CODE", "?"), result.get("MESSAGE", ""))
    return body[SERVICE]


def collect(base: str, key: str, month: int) -> tuple[int, int]:
    """한 달치를 모두 받아 파일 하나로 적는다. (줄 수, 호출 수)를 돌려준다."""
    rows, total, start, calls = [], None, 1, 0
    while total is None or len(rows) < total:
        page = fetch(base, key, month, start, start + PAGE - 1)
        total = page["list_total_count"]
        rows += page["row"]
        start += PAGE
        calls += 1
        time.sleep(0.2)
    if len(rows) != total:
        raise ApiError("COUNT", f"{total}줄이라더니 {len(rows)}줄을 받았다")
    record = {
        "month": month,
        "fetched_at": datetime.now().isoformat(timespec="seconds"),
        "total": total,
        "rows": rows,
    }
    # 쓰다가 끊겨도 반쪽짜리 파일이 남지 않게, 다 쓴 뒤에 이름을 바꾼다
    part = OUT / f"{month}.json.part"
    part.write_text(json.dumps(record, ensure_ascii=False), encoding="utf-8")
    part.replace(OUT / f"{month}.json")
    return total, calls


def main() -> int:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)-7s %(message)s",
        datefmt="%H:%M:%S",
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler("collect.log", encoding="utf-8"),
        ],
    )
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    force = "--force" in sys.argv
    if len(args) != 2:
        print(__doc__)
        return 2
    load_dotenv()
    base = os.environ.get("SEOUL_API_BASE", "http://openapi.seoul.go.kr:8088")
    key = os.environ.get("SEOUL_API_KEY", "")
    if not key:
        log.error(".env에 SEOUL_API_KEY가 없다")
        return 2
    OUT.mkdir(parents=True, exist_ok=True)

    got = skipped = 0
    for month in months(int(args[0]), int(args[1])):
        if (OUT / f"{month}.json").exists() and not force:
            skipped += 1
            continue
        try:
            n, calls = collect(base, key, month)
        except ApiError as error:
            if error.code == NO_DATA:
                # 이 달이 없으면 그 뒤의 달도 없다
                log.info("%s 아직 없다. 여기서 멈춘다", month)
                break
            log.error("%s 받지 못했다: %s", month, error)
            return 1
        log.info("%s %5d줄, 호출 %d번", month, n, calls)
        got += 1
    log.info("받음 %d달, 건너뜀 %d달", got, skipped)
    return 0


if __name__ == "__main__":
    sys.exit(main())
