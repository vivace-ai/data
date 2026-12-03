"""모델 서버에 이름 세 개를 보내 본다.  uv run hello_llm.py [다른 키]"""

import json
import os
import sys

import requests
from dotenv import load_dotenv

load_dotenv()
key = sys.argv[1] if len(sys.argv) > 1 else os.environ["LLM_API_KEY"]
question = "18. 대구봉무초등학교(직장)\n19. (주)아키션\n20. 현대약국"
response = requests.post(
    os.environ["LLM_API_BASE"] + "/v1/messages",
    headers={"x-api-key": key, "anthropic-version": "2023-06-01"},
    json={
        "model": os.environ["LLM_MODEL"],
        "max_tokens": 100,
        "messages": [{"role": "user", "content": question}],
    },
    timeout=60,
)
print(response.status_code)
print(json.dumps(response.json(), ensure_ascii=False, indent=1))
