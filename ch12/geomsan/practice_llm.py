"""언어 모델 API를 흉내 내는 연습용 서버.

    uv run practice_llm.py                 받아 둔 답을 그대로 돌려준다
    uv run practice_llm.py --messy 0.08    열두 줄에 한 줄꼴로 답의 모양을 일부러 흩뜨린다

practice/claude_answers.csv에는 이 책을 쓰면서 언어 모델 Claude에게 600곳의
이름을 주고 받아 둔 답이 들어 있다. 이 서버는 물음에 든 번호를 읽어 그 답을
찾아 돌려줄 뿐, 스스로 생각하지 않는다. 내 컴퓨터 안에서만 돈다.
"""

import argparse
import csv
import json
import random
import re
from http.server import BaseHTTPRequestHandler, HTTPServer

KEY = "geomsan-practice-key"

parser = argparse.ArgumentParser()
parser.add_argument("--messy", type=float, default=0.0)
parser.add_argument("--seed", type=int, default=0)
parser.add_argument("--port", type=int, default=8090)
args = parser.parse_args()
dice = random.Random(args.seed)

with open("practice/claude_answers.csv", encoding="utf-8") as file:
    ANSWERS = {int(row["번호"]): row["답"] for row in csv.DictReader(file)}


def untidy(number: int, label: str) -> str | None:
    """모델이 실제로 저지르곤 하는 모양의 어긋남을 일부러 만든다."""
    kind = dice.choice(["업", "굵게", "덧말", "빠짐"])
    if kind == "업":
        return f"{number}: {label}업"
    if kind == "굵게":
        return f"{number}: **{label}**"
    if kind == "덧말":
        return f"{number}: {label} (이름만으로는 확실하지 않음)"
    return None


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def answer(self, status: int, body: dict) -> None:
        data = json.dumps(body, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self) -> None:
        length = int(self.headers.get("Content-Length", 0))
        request = json.loads(self.rfile.read(length) or b"{}")
        if self.headers.get("x-api-key") != KEY:
            error = {
                "type": "authentication_error",
                "message": "invalid x-api-key",
            }
            return self.answer(401, {"type": "error", "error": error})
        if self.path != "/v1/messages" or not request.get("messages"):
            error = {
                "type": "invalid_request_error",
                "message": "messages: Field required",
            }
            return self.answer(400, {"type": "error", "error": error})
        asked = request["messages"][-1]["content"]
        numbers = [
            int(n) for n in re.findall(r"^(\d+)\. ", asked, re.MULTILINE)
        ]
        lines = []
        for number in numbers:
            label = ANSWERS.get(number, "모름")
            line = f"{number}: {label}"
            if dice.random() < args.messy:
                line = untidy(number, label)
            if line:
                lines.append(line)
        if args.messy and dice.random() < 0.3:
            lines.insert(0, "요청하신 분류 결과입니다.")
        body = {
            "id": f"msg_practice_{numbers[0] if numbers else 0:04d}",
            "type": "message",
            "role": "assistant",
            "model": request.get("model", "practice"),
            "content": [{"type": "text", "text": "\n".join(lines)}],
            "stop_reason": "end_turn",
        }
        self.answer(200, body)


print(
    f"연습용 모델 서버가 http://127.0.0.1:{args.port} 에서 기다린다. 끄려면 Ctrl+C"
)
print(f"받아 둔 답 {len(ANSWERS)}개, 키 {KEY}, 흩뜨림 {args.messy}", flush=True)
HTTPServer(("127.0.0.1", args.port), Handler).serve_forever()
