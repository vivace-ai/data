"""사업장 이름을 언어 모델에게 보내 업종 범주를 받아 온다.

    uv run classify.py            data/llm/names.csv의 이름을 스무 개씩 묻는다

모델이 한 말은 손대지 않고 data/raw/llm에 묶음마다 적어 두고,
그 말에서 읽어 낸 범주만 data/llm/labels.csv에 모은다.
"""

import json
import logging
import os
import re
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd
import requests
from dotenv import load_dotenv

LABELS = ["제조", "건설", "도소매", "음식숙박", "전문서비스", "의료복지", "교육", "기타", "모름"]  # fmt: skip
UNREAD = "형식오류"
BATCH = 20
TRIES = 3  # 처음 한 번, 다시 묻기 두 번
RAW = Path("data/raw/llm")
OUT = Path("data/llm")

PROMPT = """\
다음은 한국의 사업장 이름이다. 이름만 보고 업종을 아래 갈래 가운데 하나로 답하라.

제조: 물건을 만드는 곳
건설: 건물, 토목, 설비, 전기, 소방, 조경, 실내장식 공사를 하는 곳
도소매: 물건을 사서 파는 곳
음식숙박: 음식점, 카페, 호텔
전문서비스: 소프트웨어, 연구개발, 엔지니어링, 디자인, 광고, 법무, 세무, 컨설팅, 청소·경비·인력 같은 사업 지원
의료복지: 병원, 의원, 요양원, 복지시설
교육: 학교, 유치원, 어린이집, 학원
기타: 위에 들지 않는 곳. 운수, 부동산, 금융, 농림어업, 공공기관, 종교, 단체 등
모름: 이름만으로는 판단할 근거가 없을 때

짐작하지 말 것. 근거가 없으면 모름이라고 답한다.
한 줄에 하나씩 '번호: 갈래' 꼴로만 답하고 다른 말은 덧붙이지 않는다.

"""

log = logging.getLogger("classify")


def ask(names: pd.DataFrame) -> str:
    """이름 한 묶음을 보내고 모델이 한 말을 그대로 돌려받는다."""
    listing = "\n".join(
        f"{n}. {name}" for n, name in names.itertuples(index=False)
    )
    response = requests.post(
        os.environ["LLM_API_BASE"] + "/v1/messages",
        headers={
            "x-api-key": os.environ["LLM_API_KEY"],
            "anthropic-version": "2023-06-01",
        },
        json={
            "model": os.environ["LLM_MODEL"],
            "max_tokens": 1024,
            "temperature": 0,
            "messages": [{"role": "user", "content": PROMPT + listing}],
        },
        timeout=120,
    )
    if response.status_code != 200:
        problem = response.json().get("error", {})
        sys.exit(
            f"모델이 거절했다: {response.status_code} {problem.get('message')}"
        )
    return response.json()["content"][0]["text"]


def parse(text: str, wanted: set[int]) -> dict[int, str]:
    """'12: 건설' 꼴의 줄만 읽는다. 범주 이름이 한 글자라도 다르면 읽지 않는다."""
    found = {}
    for line in text.splitlines():
        match = re.fullmatch(r"\s*(\d+)\s*:\s*(\S+)\s*", line)
        if not match:
            continue
        number, label = int(match.group(1)), match.group(2)
        if number in wanted and label in LABELS:
            found[number] = label
    return found


def saved(name: str, names: pd.DataFrame) -> tuple[str, bool]:
    """이미 물어본 묶음이면 적어 둔 답을 읽고, 아니면 묻고 적어 둔다."""
    path = RAW / f"{name}.json"
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))["text"], False
    text = ask(names)
    record = {
        "asked": names["번호"].tolist(),
        "fetched_at": datetime.now().isoformat(timespec="seconds"),
        "text": text,
    }
    path.write_text(json.dumps(record, ensure_ascii=False), encoding="utf-8")
    return text, True


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    load_dotenv()
    RAW.mkdir(parents=True, exist_ok=True)
    names = pd.read_csv(OUT / "names.csv")
    labels, calls, again = {}, 0, 0
    for start in range(0, len(names), BATCH):
        batch = names.iloc[start : start + BATCH]
        name = f"batch_{start // BATCH + 1:03d}"
        missing = set(batch["번호"])
        for attempt in range(TRIES):
            # 읽지 못한 줄만 다시 묻는다. 고쳐서 읽지 않는다
            rest = batch[batch["번호"].isin(missing)]
            suffix = f"_retry{attempt}" if attempt else ""
            text, fresh = saved(name + suffix, rest)
            calls += fresh
            again += len(rest) if attempt else 0
            got = parse(text, missing)
            labels |= got
            missing -= set(got)
            if not missing:
                break
        for number in missing:
            labels[number] = UNREAD
    names["답"] = names["번호"].map(labels)
    names.to_csv(OUT / "labels.csv", index=False)
    unread = int((names["답"] == UNREAD).sum())
    log.info("%d곳, 이번에 모델을 부른 횟수 %d", len(names), calls)
    log.info("다시 물은 줄 %d, 끝내 읽지 못한 줄 %d", again, unread)


if __name__ == "__main__":
    main()
