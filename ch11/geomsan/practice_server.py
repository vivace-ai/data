"""서울 열린데이터광장 OpenAPI를 흉내 내는 연습용 서버.

    uv run practice_server.py                  받아 둔 파일의 모든 달을 내준다
    uv run practice_server.py --until 202609   2026년 9월까지만 있는 척한다
    uv run practice_server.py --flaky 0.2      다섯 번에 한 번꼴로 일부러 실패한다

1장에서 내려받은 data/raw/seoul_subway_hourly.csv를 읽어, 진짜 서버와
같은 주소 규칙과 같은 모양의 응답으로 돌려준다. 내 컴퓨터 안에서만 돈다.
"""

import argparse
import json
import random
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import unquote

import pandas as pd

KEY = "geomsan-practice-key"
SERVICE = "CardSubwayTime"
HOURS = [*range(4, 24), 0, 1, 2, 3]
FIELDS = (
    ["USE_MM", "SBWY_ROUT_LN_NM", "STTN"]
    + [f"HR_{h}_GET_{way}_NOPE" for h in HOURS for way in ("ON", "OFF")]
    + ["JOB_YMD"]
)
XML = "<RESULT><CODE>{}</CODE><MESSAGE><![CDATA[{}]]></MESSAGE></RESULT>"

parser = argparse.ArgumentParser()
parser.add_argument("--until", type=int, default=999999)
parser.add_argument("--flaky", type=float, default=0.0)
parser.add_argument("--seed", type=int, default=0)
parser.add_argument("--port", type=int, default=8088)
args = parser.parse_args()
dice = random.Random(args.seed)

table = pd.read_csv("data/raw/seoul_subway_hourly.csv", encoding="cp949")
table.columns = FIELDS
table = table[table["USE_MM"] <= args.until]
count = [c for c in FIELDS if c.startswith("HR_")]
table[count] = table[count].astype(float)
table[["USE_MM", "JOB_YMD"]] = table[["USE_MM", "JOB_YMD"]].astype(str)
by_month = {month: part for month, part in table.groupby("USE_MM")}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def answer(self, text: str, kind: str, status: int = 200) -> None:
        body = text.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", f"{kind};charset=UTF-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        if dice.random() < args.flaky:
            return self.answer(
                "잠시 후 다시 시도해 주십시오.", "text/plain", 503
            )
        parts = [unquote(p) for p in self.path.strip("/").split("/")]
        if len(parts) < 6 or parts[2] != SERVICE:
            message = "필수 값이 누락되어 있습니다.\n요청인자를 참고 하십시오."
            return self.answer(XML.format("ERROR-300", message), "text/xml")
        key, _, _, start, end, month = parts[:6]
        start, end = int(start), int(end)
        if key not in (KEY, "sample"):
            message = (
                "인증키가 유효하지 않습니다.\n인증키가 없는 경우, "
                "열린 데이터 광장 홈페이지에서 인증키를 신청하십시오."
            )
            return self.answer(XML.format("INFO-100", message), "text/xml")
        if key == "sample" and end > 5:
            message = (
                "샘플데이터(샘플키:sample) 는 한번에 최대 5건을 넘을 수 없습니다.\n"
                "요청시작위치와  요청종료위치 값은 1 ~ 5 사이만 가능합니다."
            )
            return self.answer(XML.format("ERROR-335", message), "text/xml")
        if end - start >= 1000:
            message = (
                "데이터요청은 한번에 최대 1000건을 넘을 수 없습니다.\n"
                "요청종료위치에서 요청시작위치를 뺀 값이 1000을 넘지 않도록 수정하세요."
            )
            return self.answer(XML.format("ERROR-336", message), "text/xml")
        if month not in by_month:
            result = {
                "CODE": "INFO-200",
                "MESSAGE": "해당하는 데이터가 없습니다.",
            }
            text = json.dumps({"RESULT": result}, ensure_ascii=False)
            return self.answer(text, "application/json")
        part = by_month[month]
        result = {"CODE": "INFO-000", "MESSAGE": "정상 처리되었습니다"}
        body = {
            "list_total_count": len(part),
            "RESULT": result,
            "row": part.iloc[start - 1 : end].to_dict("records"),
        }
        text = json.dumps({SERVICE: body}, ensure_ascii=False)
        self.answer(text, "application/json")


print(
    f"연습용 서버가 http://127.0.0.1:{args.port} 에서 기다린다. 끄려면 Ctrl+C"
)
print(
    f"자료 {min(by_month)}~{max(by_month)}, 키 {KEY}, 실패율 {args.flaky}",
    flush=True,
)
HTTPServer(("127.0.0.1", args.port), Handler).serve_forever()
