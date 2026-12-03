"""기후동행카드 보고서를 만든다.

    uv run report.py           2월부터 10월까지를 비교한 보고서
    uv run report.py 3 10      3월부터 10월까지로 바꾼 보고서
    uv run report.py 2 10 2025 비교하는 해를 2025년으로 바꾼 보고서

계산한 숫자는 report/numbers.json에, 글은 report/report.md와 report.html에 저장한다.
글에 들어가는 숫자는 모두 이 파일에서 계산한다. 손으로 적는 숫자는 없다.
"""

import json
import sys
from datetime import date
from pathlib import Path

import markdown
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib import font_manager
from matplotlib.colors import to_rgba

OUT = Path("report")
QUIET_YEARS = [
    2016,
    2017,
    2018,
    2019,
    2023,
]  # 정책이 없던 해. 2020~2022년은 제외한다
FLOOR = 10_000
# 계산으로 나오지 않는 사실. 출처를 확인한 것만 적는다
FACTS = {
    "시행일": "2024년 1월 27일",
    "확대일": "2024년 11월 30일",
    "자료이름": "서울시 지하철 호선별 역별 시간대별 승하차 인원 정보",
    "역사자료": "전국도시철도역사정보표준데이터(2026년 6월 30일 기준)",
    "신뢰수준": 95,
}
NAVY, BRICK, GRAY = "#16324f", "#b5532a", "#9aa1ab"


def change(df: pd.DataFrame, year: int, months: range) -> pd.DataFrame:
    """그해와 앞 해의 같은 달에 모두 기록이 있는 역의 앞뒤 승차."""
    unit = ["호선명", "역"]
    now = df[df["사용월"].isin([year * 100 + m for m in months])].groupby(unit)
    old = df[df["사용월"].isin([(year - 1) * 100 + m for m in months])].groupby(
        unit
    )
    t = now.agg(
        뒤=("승차", "sum"), 달=("사용월", "nunique"), 서울=("서울", "first")
    )
    t = t.join(
        old.agg(앞=("승차", "sum"), 앞달=("사용월", "nunique")), how="inner"
    )
    full = (
        (t["달"] == len(months))
        & (t["앞달"] == len(months))
        & (t["앞"] >= FLOOR)
    )
    return t.loc[full, ["서울", "앞", "뒤"]]


def growth(t: pd.DataFrame) -> float:
    return (t["뒤"].sum() / t["앞"].sum() - 1) * 100


def did(t: pd.DataFrame) -> float:
    return growth(t[t["서울"]]) - growth(t[~t["서울"]])


def interval(
    t: pd.DataFrame, n: int = 2000, seed: int = 10
) -> tuple[float, float]:
    """역을 복원 추출해서 차이의 차이를 다시 구한 95% 구간."""
    rng = np.random.default_rng(seed)
    inside, outside = t[t["서울"]], t[~t["서울"]]
    draws = []
    for _ in range(n):
        a = inside.iloc[rng.integers(0, len(inside), len(inside))]
        b = outside.iloc[rng.integers(0, len(outside), len(outside))]
        draws.append(growth(a) - growth(b))
    low, high = np.percentile(draws, [2.5, 97.5])
    return float(low), float(high)


def windows(df: pd.DataFrame, year: int) -> list[dict]:
    """비교하는 달을 다르게 정했을 때의 차이와 구간. 석 달 이상인 모든 경우."""
    found = []
    for first in range(2, 9):
        for last in range(first + 2, 11):
            t = change(df, year, range(first, last + 1))
            low, high = interval(t, n=1000)
            found.append(
                {
                    "첫달": first,
                    "끝달": last,
                    "차이": did(t),
                    "하한": low,
                    "상한": high,
                }
            )
    return found


def compute(first: int, last: int, year: int) -> dict:
    """보고서에 들어갈 숫자를 모두 계산한다."""
    df = pd.read_parquet("data/clean/subway.parquet")
    df["서울"] = df["시도"].eq("서울")
    months = range(first, last + 1)
    t = change(df, year, months)
    inside, outside = t[t["서울"]], t[~t["서울"]]
    low, high = interval(t)
    quiet = {year: did(change(df, year, months)) for year in QUIET_YEARS}
    days = sum(pd.Period(f"{year}-{m:02d}").days_in_month for m in months)
    other = windows(df, year)
    one_percent = inside["뒤"].sum() / days / 100 / 1e4
    return {
        **FACTS,
        "첫달": first,
        "끝달": last,
        "달수": len(months),
        "해": year,
        "앞해": year - 1,
        "서울_역": len(inside),
        "밖_역": len(outside),
        "서울_앞": inside["앞"].sum() / 1e8,
        "서울_뒤": inside["뒤"].sum() / 1e8,
        "밖_앞": outside["앞"].sum() / 1e8,
        "밖_뒤": outside["뒤"].sum() / 1e8,
        "서울_증감": growth(inside),
        "밖_증감": growth(outside),
        "차이": did(t),
        "하한": low,
        "상한": high,
        "배수": growth(inside) / growth(outside),
        "조용한해_최소": min(quiet.values()),
        "조용한해_최대": max(quiet.values()),
        "조용한해_수": len(quiet),
        "조용한해": {str(year): value for year, value in quiet.items()},
        "창_수": len(other),
        "창_최소": min(w["차이"] for w in other),
        "창_최대": max(w["차이"] for w in other),
        "창_영포함": sum(w["하한"] <= 0 <= w["상한"] for w in other),
        "하루_승차": one_percent * 100,
        "차이_하루": did(t) * one_percent,
        "자료_끝": f"{df['사용월'].max() // 100}년 {df['사용월'].max() % 100}월",
        "만든날": f"{date.today():%Y년 %-m월 %-d일}",
        "창_목록": other,
    }


def draw(numbers: dict) -> None:
    """정책이 없던 해들과 나란히 놓은 그림 한 장."""
    have = {f.name for f in font_manager.fontManager.ttflist}
    for name in [
        "AppleGothic",
        "Malgun Gothic",
        "NanumGothic",
        "Noto Sans CJK KR",
    ]:
        if name in have:
            plt.rcParams["font.family"] = name
            break
    plt.rcParams["axes.unicode_minus"] = False
    quiet = numbers["조용한해"]
    years = [*quiet, str(numbers["해"])]
    values = [*quiet.values(), numbers["차이"]]
    face = [to_rgba(NAVY, 0.22)] * len(quiet) + [to_rgba(BRICK, 0.55)]
    edge = [NAVY] * len(quiet) + [BRICK]
    low, high = numbers["조용한해_최소"], numbers["조용한해_최대"]
    fig, ax = plt.subplots(figsize=(7, 3.0))
    ax.axhspan(low, high, color=GRAY, alpha=0.13)
    ax.bar(years, values, color=face, edgecolor=edge, linewidth=0.9, width=0.55)
    ax.vlines(
        len(years) - 1, numbers["하한"], numbers["상한"], color=BRICK, lw=1.4
    )
    ax.axhline(0, color=GRAY, lw=0.8)
    for x, value in enumerate(values):
        # 구간을 그린 마지막 막대는 숫자를 왼쪽으로 옮겨 적는다
        shift = 0.2 if x == len(values) - 1 else 0
        y = value + (0.04 if value >= 0 else -0.04)
        va = "bottom" if value >= 0 else "top"
        ax.text(x - shift, y, f"{value:+.2f}", ha="center", va=va, fontsize=8)
    ax.set_xticks(range(len(years)), [f"{y}년" for y in years])
    ax.set_ylim(-0.8, 2.0)
    ax.set_ylabel("서울 안 증감률 - 서울 밖 증감률(%p)", fontsize=8)
    ax.grid(axis="y", color="#e3e7ec", lw=0.6)
    ax.set_axisbelow(True)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(OUT / "figure.png", dpi=200)
    plt.close(fig)


CSS = """body{max-width:720px;margin:40px auto;padding:0 20px;font-family:sans-serif;line-height:1.75;color:#222}
h1{font-size:1.5em;line-height:1.4}h2{font-size:1.1em;margin-top:2em;border-bottom:1px solid #ccc}
table{border-collapse:collapse;margin:1em 0}th,td{border-bottom:1px solid #ccc;padding:6px 14px;text-align:right}
th:first-child,td:first-child{text-align:left}img{max-width:100%}blockquote{margin:1em 0;padding:.6em 1em;background:#f3f5f8;border-left:4px solid #16324f}"""


def main() -> None:
    args = [int(a) for a in sys.argv[1:]]
    first, last, year = (args + [2, 10, 2024][len(args) :])[:3]
    OUT.mkdir(exist_ok=True)
    numbers = compute(first, last, year)
    (OUT / "numbers.json").write_text(
        json.dumps(numbers, ensure_ascii=False, indent=1), encoding="utf-8"
    )
    draw(numbers)
    template = (OUT / "template.md").read_text(encoding="utf-8")
    text = template.format(**numbers)
    (OUT / "report.md").write_text(text, encoding="utf-8")
    body = markdown.markdown(text, extensions=["tables"])
    page = f'<!doctype html><meta charset="utf-8"><style>{CSS}</style>{body}'
    (OUT / "report.html").write_text(page, encoding="utf-8")
    print(
        f"{year}년 {first}~{last}월 기준 보고서를 만들었다 → report/report.html"
    )
    print(
        f"차이의 차이 {numbers['차이']:+.2f}%p [{numbers['하한']:+.2f}, {numbers['상한']:+.2f}]"
    )


if __name__ == "__main__":
    main()
