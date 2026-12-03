import os

from dotenv import load_dotenv

load_dotenv()  # 같은 폴더의 .env를 읽어 환경 변수로 올린다
key = os.environ["DATA_GO_KR_KEY"]
print(len(key), key[:3] + "…")
