"""국민연금 사업장에서 검수용 표본 600곳을 뽑는다.

업종이 적힌 곳 400곳(채점용)과 업종이 비어 있는 곳 200곳(쓰임새)을 뽑아 섞는다.
이름만 담은 표와 정답을 담은 표를 따로 적는다. 모델에게는 앞의 것만 보인다.
"""

from pathlib import Path

import pandas as pd

RAW = Path("data/raw/nps_202609.csv")
OUT = Path("data/llm")
SEED = 12
COLUMNS = {
    1: "이름",
    3: "상태",
    12: "형태",
    13: "코드",
    14: "업종명",
    18: "가입자",
}


def sector(prefix: int) -> str | None:
    """업종코드 앞 두 자리로 여덟 범주를 정한다. 0과 99는 업종이 없는 곳이다."""
    if prefix in (0, 99):
        return None
    if 15 <= prefix <= 38:
        return "제조"
    if prefix == 45:
        return "건설"
    if 50 <= prefix <= 52:
        return "도소매"
    if prefix == 55:
        return "음식숙박"
    if prefix in (64, 72, 73, 74):
        return "전문서비스"
    if 85 <= prefix <= 87:
        return "의료복지"
    if prefix == 80:
        return "교육"
    return "기타"


def main() -> None:
    df = pd.read_csv(RAW, encoding="cp949", dtype=str, usecols=list(COLUMNS))
    df.columns = list(COLUMNS.values())
    df = df[df["상태"] == "1"].reset_index(drop=True)
    df["정답"] = df["코드"].str[:2].astype(int).map(sector)
    print("가입 중인 사업장", f"{len(df):,}곳")
    print(df["정답"].fillna("(업종 없음)").value_counts().to_string())

    known = df[df["정답"].notna()].sample(400, random_state=SEED)
    blank = df[df["코드"] == "999999"].sample(200, random_state=SEED)
    both = pd.concat([known, blank]).sample(frac=1, random_state=SEED)
    both = both.reset_index(drop=True)
    both.insert(0, "번호", range(1, len(both) + 1))

    OUT.mkdir(parents=True, exist_ok=True)
    both[["번호", "이름"]].to_csv(OUT / "names.csv", index=False)
    both[["번호", "이름", "업종명", "정답"]].to_csv(
        OUT / "truth.csv", index=False
    )
    print(f"표본 {len(both)}곳 → {OUT}/names.csv, {OUT}/truth.csv")


if __name__ == "__main__":
    main()
