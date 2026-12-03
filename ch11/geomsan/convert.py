"""data/raw의 원본을 읽어 data/clean의 Parquet으로 바꾼다."""

import json
import sys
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


SIDO = {"서울": "서울", "경기": "경기", "인천": "인천", "충남": "충남", "충청": "충남", "강원": "강원"}  # fmt: skip
HOURS = {"출근": range(6, 10), "낮": range(10, 17), "저녁": range(17, 24)}
KEY = ["사용월", "호선명", "지하철역"]
# 이름이 바뀌었거나 역사 정보에 다르게 적힌 역
RENAMED = {
    "당고개": "서울", "뚝섬유원지": "서울", "화전": "경기", "지제": "경기",
    "초성리": "경기", "신길온천": "경기", "동두천 중앙": "경기",
    "인천국제공항": "인천", "쌍용동": "충남",
}  # fmt: skip
# 이름은 같고 위치는 다른 역
SAME_NAME = {("중앙선", "양평"): "경기"}


def short(name: pd.Series) -> pd.Series:
    """'잠실(송파구청)'을 '잠실'로. 두 파일의 역 이름을 맞출 때 쓴다."""
    return name.str.replace(r"\(.*", "", regex=True).str.strip()


def stations() -> pd.DataFrame:
    """전국 도시철도 역사 정보에서 역 이름과 시도만 남긴다."""
    df = pd.read_excel(RAW / "stations_20260630.xlsx")
    df["역"] = short(df["역사명"])
    # 한국철도공사는 '수원역'처럼 적는다. 승하차 파일은 '수원'이다
    korail = df["운영기관명"].eq("한국철도공사") & df["역"].str.endswith("역")
    df.loc[korail, "역"] = df.loc[korail, "역"].str[:-1]
    df["시도"] = df["역사도로명주소"].str.split().str[0].str[:2].map(SIDO)
    return df.dropna(subset="시도").drop_duplicates("역")[["역", "시도"]]


API_NAMES = {"USE_MM": "사용월", "SBWY_ROUT_LN_NM": "호선명", "STTN": "지하철역", "JOB_YMD": "작업일자"}  # fmt: skip


def korean(name: str) -> str:
    """'HR_4_GET_ON_NOPE'를 '04시-05시 승차인원'으로."""
    hour = int(name.split("_")[1])
    way = "승차" if "_ON_" in name else "하차"
    return f"{hour:02d}시-{hour + 1:02d}시 {way}인원"


def from_api() -> pd.DataFrame:
    """수집기가 쌓아 둔 JSON을 1장의 CSV와 같은 열 이름의 표로 만든다."""
    rows = []
    for path in sorted((RAW / "api").glob("*.json")):
        rows += json.loads(path.read_text(encoding="utf-8"))["rows"]
    df = pd.DataFrame(rows).rename(columns=API_NAMES)
    hourly = [c for c in df.columns if c.startswith("HR_")]
    df[hourly] = df[hourly].astype(int)
    df = df.rename(columns={c: korean(c) for c in hourly})
    return df.astype({"사용월": int, "작업일자": int})


def subway() -> pd.DataFrame:
    """API로 받은 지하철 승하차에 역이 놓인 시도를 붙인다."""
    df = from_api()
    # 2장의 규칙: 똑같은 줄은 지우고, 사용월·호선명·역만 같은 줄은 더한다
    df = df.drop(columns="작업일자").drop_duplicates()
    df = df.groupby(KEY, as_index=False).sum()
    out = df[KEY].copy()
    out["역"] = short(out["지하철역"])
    for name, hours in HOURS.items():
        columns = [f"{h:02d}시-{h + 1:02d}시 승차인원" for h in hours]
        out[name] = df[columns].sum(axis=1)
    out["승차"] = df.filter(like="승차인원").sum(axis=1)
    out = out.merge(stations(), on="역", how="left")
    out["시도"] = out["시도"].fillna(out["역"].map(RENAMED))
    for (line, name), sido in SAME_NAME.items():
        out.loc[out["호선명"].eq(line) & out["역"].eq(name), "시도"] = sido
    return out


BUILDS = {"chinese": chinese, "pension": pension, "subway": subway}


def main() -> None:
    CLEAN.mkdir(parents=True, exist_ok=True)
    for name in sys.argv[1:] or BUILDS:
        df = BUILDS[name]()
        out = CLEAN / f"{name}.parquet"
        df.to_parquet(out, index=False)
        print(
            f"{name}: {len(df):,}줄 → {out} ({out.stat().st_size / 1e6:.1f}MB)"
        )


if __name__ == "__main__":
    main()
