"""data/raw의 CSV를 읽어 data/clean의 Parquet으로 바꾼다."""

from pathlib import Path

import pandas as pd

RAW = Path("data/raw")
CLEAN = Path("data/clean")

PENSION_COLUMNS = {
    0: "년월", 1: "이름", 3: "상태", 12: "형태", 14: "업종", 15: "적용일",
    18: "가입자", 19: "고지액", 20: "신규", 21: "상실",
}  # fmt: skip


def chinese() -> pd.DataFrame:
    """경기도 중국집 인허가 자료(6장).

    시군명의 빈칸을 떼고, 두 번 적힌 가게를 하나로 줄인다.
    """
    df = pd.read_csv(RAW / "gg_chinese.csv", encoding="cp949", dtype=str)
    # 빈칸이 없는 쪽이 2023년 이후에 손댄 기록이다
    df["새 기록"] = ~df["시군명"].str.endswith(" ")
    df["시군명"] = df["시군명"].str.strip()
    # 새 기록을 앞에, 폐업을 앞에 두고 겹친 것 가운데 첫 줄만 남긴다
    df = df.sort_values(["새 기록", "영업상태명"], ascending=[False, False])
    df = df.drop_duplicates(["시군명", "사업장명", "인허가일자"])
    return df.drop(columns="새 기록").reset_index(drop=True)


def pension() -> pd.DataFrame:
    """국민연금 가입 사업장 내역(7장)."""
    df = pd.read_csv(
        RAW / "nps_202609.csv",
        encoding="cp949",
        dtype=str,
        usecols=list(PENSION_COLUMNS),
    )
    df.columns = list(PENSION_COLUMNS.values())
    for column in ["가입자", "고지액", "신규", "상실"]:
        df[column] = pd.to_numeric(df[column])
    return df


def main() -> None:
    CLEAN.mkdir(parents=True, exist_ok=True)
    for name, build in {"chinese": chinese, "pension": pension}.items():
        df = build()
        out = CLEAN / f"{name}.parquet"
        df.to_parquet(out, index=False)
        print(
            f"{name}: {len(df):,}줄 → {out} ({out.stat().st_size / 1e6:.1f}MB)"
        )


if __name__ == "__main__":
    main()
