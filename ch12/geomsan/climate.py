"""10장. 기후동행카드는 지하철 승객을 늘렸는가."""

# %% 준비
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib import font_manager

have = {f.name for f in font_manager.fontManager.ttflist}
for name in ["AppleGothic", "Malgun Gothic", "NanumGothic", "Noto Sans CJK KR"]:
    if name in have:
        plt.rcParams["font.family"] = name
        break
plt.rcParams["axes.unicode_minus"] = False
NAVY, BRICK, TEAL, GRAY = "#16324f", "#b5532a", "#2a7f73", "#9aa1ab"

df = pd.read_parquet("data/clean/subway.parquet")
df["서울"] = df["시도"].eq("서울")
print(f"{len(df):,}줄, {df['사용월'].min()}~{df['사용월'].max()}")
print(df[df["사용월"] == 202402].groupby("시도")["역"].nunique().to_string())


# %% 전과 후
def window(year, months=range(2, 11)):
    """그해 2월부터 10월까지의 사용월."""
    return [year * 100 + m for m in months]


seoul = df[df["서울"]]
before = seoul.loc[seoul["사용월"].isin(window(2023)), "승차"].sum()
after = seoul.loc[seoul["사용월"].isin(window(2024)), "승차"].sum()
print(f"2023년 2~10월 {before / 1e8:.2f}억 명")
print(
    f"2024년 2~10월 {after / 1e8:.2f}억 명  ({(after / before - 1) * 100:+.2f}%)"
)

# %% 해마다의 증감
for year in [2017, 2018, 2019, 2023, 2024]:
    now = seoul.loc[seoul["사용월"].isin(window(year)), "승차"].sum()
    old = seoul.loc[seoul["사용월"].isin(window(year - 1)), "승차"].sum()
    print(year, f"{(now / old - 1) * 100:+6.2f}%")

# %% 하루 평균
month = df.groupby(["사용월", "서울"])["승차"].sum().unstack()
month.index = pd.to_datetime(month.index.astype(str), format="%Y%m")
daily = month.div(month.index.days_in_month, axis=0) / 1e4  # 만 명
daily.columns = ["서울 밖", "서울"]
show = pd.to_datetime(["2019-10-01", "2020-03-01", "2024-03-01"])
print(daily[daily.index.isin(show)].round(0).to_string())


# %% 그림 10-1
def frame(ax, title=None, color=NAVY, grid="y"):
    """그래프마다 반복하는 꾸밈: 제목, 보조선, 테두리 정리."""
    if title:
        ax.set_title(title, fontsize=9, loc="left", color=color, weight="bold")
    ax.grid(axis=grid, color="#e3e7ec", lw=0.6)
    ax.set_axisbelow(True)
    ax.tick_params(labelsize=8)
    ax.spines[["top", "right"]].set_visible(False)


START = pd.Timestamp("2024-01-27")
fig, ax = plt.subplots(figsize=(7, 4.0))
ax.axvspan(
    pd.Timestamp("2020-02"),
    pd.Timestamp("2022-12"),
    color=GRAY,
    alpha=0.13,
    lw=0,
)
ax.fill_between(daily.index, daily["서울"], 250, color=NAVY, alpha=0.13, lw=0)
ax.plot(daily.index, daily["서울"], color=NAVY, lw=1.3)
ax.axvline(START, color=BRICK, lw=1.4, ls="--")
ax.text(
    pd.Timestamp("2024-03-10"),
    272,
    "기후동행카드 시행\n2024. 1. 27.",
    color=BRICK,
    fontsize=8,
    weight="bold",
    linespacing=1.5,
)
ax.text(
    pd.Timestamp("2021-07"),
    612,
    "코로나19 (2020. 2.~2022. 12.)",
    color=GRAY,
    fontsize=8,
    ha="center",
    weight="bold",
)
low_point = daily.loc["2020-03-01", "서울"]
ax.annotate(
    f"2020년 3월 {low_point:.0f}만 명",
    (pd.Timestamp("2020-03-01"), low_point),
    (pd.Timestamp("2017-01"), 300),
    fontsize=8,
    color=NAVY,
    arrowprops={"arrowstyle": "-", "color": NAVY, "lw": 0.7},
)
ax.set_ylabel("서울 안 역의 하루 평균 승차(만 명)", fontsize=9)
ax.set_ylim(250, 640)
frame(ax)
fig.tight_layout()
fig.savefig("figures/fig_10_1.png", dpi=300)
plt.show()


# %% 추세를 이어 그리기
def trend_line(fit_from, fit_to):
    """fit_from~fit_to에 맞춘 추세와 계절을 전체 기간으로 이어 그린 선."""
    when = daily.index
    y = np.log(daily["서울"].to_numpy())
    season = [when.month == m for m in range(2, 13)]
    X = np.column_stack([np.ones(len(y)), np.arange(len(y)), *season]).astype(
        float
    )
    fit = (when >= fit_from) & (when <= fit_to)
    beta = np.linalg.lstsq(X[fit], y[fit], rcond=None)[0]
    return beta[1] * 12 * 100, pd.Series(np.exp(X @ beta), index=when)


days = pd.Series(daily.index.days_in_month, index=daily.index)
for fit_from, fit_to in [("2022-01", "2023-12"), ("2016-01", "2019-12")]:
    slope, line = trend_line(fit_from, fit_to)
    actual = (daily["서울"] * days)["2024-02":"2024-10"].sum()
    hoped = (line * days)["2024-02":"2024-10"].sum()
    print(
        f"{fit_from}~{fit_to}의 추세: 한 해 {slope:+5.1f}%, 실제는 그 선보다 {(actual / hoped - 1) * 100:+5.1f}%"
    )

# %% 그림 10-2
view = daily.loc["2022-01":"2024-10", "서울"]
fig, ax = plt.subplots(figsize=(7, 4.3))
for (fit_from, fit_to), color, label in [
    (("2022-01", "2023-12"), BRICK, "2022~2023년의 추세를 이어 그린 선"),
    (("2016-01", "2019-12"), TEAL, "2016~2019년의 추세를 이어 그린 선"),
]:
    line = trend_line(fit_from, fit_to)[1].loc["2022-01":"2024-10"]
    ax.plot(line.index, line, color=color, lw=1.4, ls="--", label=label)
ax.plot(view.index, view, color=NAVY, lw=1.7, marker="o", ms=2.6, label="실제")
ax.axvspan(START, pd.Timestamp("2024-10-31"), color=GRAY, alpha=0.13, lw=0)
ax.text(
    pd.Timestamp("2024-06-15"),
    415,
    "시행 뒤\n아홉 달",
    fontsize=8,
    color=GRAY,
    ha="center",
    weight="bold",
    linespacing=1.4,
)
ax.set_ylabel("서울 안 역의 하루 평균 승차(만 명)", fontsize=9)
ax.set_ylim(380, 720)
ax.legend(frameon=False, fontsize=8, loc="upper left")
frame(ax)
fig.tight_layout()
fig.savefig("figures/fig_10_2.png", dpi=300)
plt.show()


# %% 이중차분
def change(year, col="승차", floor=10_000):
    """그해와 앞 해의 2~10월에 모두 있었던 역의 앞뒤 승차."""
    unit = ["호선명", "역"]
    now = df[df["사용월"].isin(window(year))].groupby(unit)
    old = df[df["사용월"].isin(window(year - 1))].groupby(unit)
    t = now.agg(
        뒤=(col, "sum"), 달=("사용월", "nunique"), 서울=("서울", "first")
    )
    t = t.join(
        old.agg(앞=(col, "sum"), 앞달=("사용월", "nunique")), how="inner"
    )
    full = (t["달"] == 9) & (t["앞달"] == 9) & (t["앞"] >= floor)
    return t.loc[full, ["서울", "앞", "뒤"]]


def growth(t):
    return (t["뒤"].sum() / t["앞"].sum() - 1) * 100


def did(t):
    return growth(t[t["서울"]]) - growth(t[~t["서울"]])


t24 = change(2024)
table = t24.groupby("서울").agg(
    역=("앞", "size"), 앞=("앞", "sum"), 뒤=("뒤", "sum")
)
table["증감(%)"] = (table["뒤"] / table["앞"] - 1) * 100
table.index = ["서울 밖", "서울"]
print(table.round(2).to_string())
print(f"차이의 차이 {did(t24):+.2f}%p")


# %% 역을 다시 뽑기
def redraw(t, n=2000, seed=10):
    """역을 복원 추출해 차이의 차이를 n번 다시 구한다."""
    rng = np.random.default_rng(seed)
    inside, outside = t[t["서울"]], t[~t["서울"]]
    draws = []
    for _ in range(n):
        a = inside.iloc[rng.integers(0, len(inside), len(inside))]
        b = outside.iloc[rng.integers(0, len(outside), len(outside))]
        draws.append(growth(a) - growth(b))
    return np.array(draws)


def interval(t):
    """다시 구한 값들의 가운데 95% 구간."""
    return np.percentile(redraw(t), [2.5, 97.5])


low, high = interval(t24)
print(f"{did(t24):+.2f}%p  [{low:+.2f}, {high:+.2f}]")

# %% 그림 10-5
draws = redraw(t24)
edges = np.arange(-1.6, 3.01, 0.1)
tally, _ = np.histogram(draws, bins=edges)
fig, ax = plt.subplots(figsize=(7, 3.8))
ax.bar(edges[:-1], tally, width=0.1, align="edge", color=NAVY, alpha=0.2, lw=0)
ax.stairs(tally, edges, color=NAVY, lw=0.9)
ax.axvline(0, color=BRICK, lw=1.6)
ax.text(
    -0.4,
    tally.max() * 1.06,
    "차이 없음 (0)",
    fontsize=8,
    color=BRICK,
    ha="right",
    weight="bold",
)
for value in (low, high):
    ax.axvline(value, color=TEAL, lw=1.2, ls="--")
ax.text(
    high + 0.05,
    tally.max() * 0.8,
    f"95% 구간\n{low:+.2f} ~ {high:+.2f}%p",
    fontsize=8,
    color=TEAL,
    weight="bold",
    linespacing=1.5,
)
ax.axvline(did(t24), color=NAVY, lw=1.2)
ax.text(
    did(t24) + 0.04,
    tally.max() * 1.06,
    f"실제 {did(t24):+.2f}%p",
    fontsize=8,
    color=NAVY,
    weight="bold",
)
ax.set_ylim(0, tally.max() * 1.16)
ax.set_xlabel("차이의 차이(%p)", fontsize=9)
ax.set_ylabel("2,000번 가운데 횟수", fontsize=9)
frame(ax)
fig.tight_layout()
fig.savefig("figures/fig_10_5.png", dpi=300)
plt.show()

# %% 정책이 없던 해
rows = []
for year in [2016, 2017, 2018, 2019, 2023, 2024]:
    t = change(year)
    low, high = interval(t)
    rows.append({
        "해": year, "서울": growth(t[t["서울"]]), "서울 밖": growth(t[~t["서울"]]),
        "차이": did(t), "하한": low, "상한": high,
    })  # fmt: skip
placebo = pd.DataFrame(rows).set_index("해")
print(placebo.round(2).to_string())

# %% 그림 10-6
fig, ax = plt.subplots(figsize=(7, 3.8))
x = np.arange(len(placebo))
color = [BRICK if y == 2024 else NAVY for y in placebo.index]
ax.axhspan(
    placebo.loc[:2023, "차이"].min(),
    placebo.loc[:2023, "차이"].max(),
    color=GRAY,
    alpha=0.13,
    lw=0,
)
ax.vlines(x, placebo["하한"], placebo["상한"], color=color, lw=1.8)
ax.scatter(x, placebo["차이"], color=color, s=34, zorder=3)
for i, value in enumerate(placebo["차이"]):
    ax.text(
        i + 0.12,
        value,
        f"{value:+.2f}",
        fontsize=8,
        color=color[i],
        va="center",
        weight="bold",
    )
ax.axhline(0, color=NAVY, lw=0.8)
ax.text(
    -0.42,
    placebo.loc[:2023, "차이"].max() + 0.12,
    "정책이 없던 해들의 범위",
    fontsize=7.8,
    color=GRAY,
    weight="bold",
)
ax.set_xticks(x, [f"{y}년" for y in placebo.index])
ax.set_xlim(-0.5, len(placebo) - 0.3)
ax.set_ylabel("서울 증감 − 서울 밖 증감(%p)", fontsize=9)
frame(ax)
fig.tight_layout()
fig.savefig("figures/fig_10_6.png", dpi=300)
plt.show()

# %% 달마다의 차이
yoy = np.log(daily).diff(12) * 100
gap = (yoy["서울"] - yoy["서울 밖"]).dropna()
calm = gap[(gap.index < "2020-02") | (gap.index >= "2023-01")]
print("2016년~2020년 1월 평균", round(float(calm[:"2020-01"].mean()), 2))
print(
    "2023년 2월~2024년 1월 평균",
    round(float(calm["2023-02":"2024-01"].mean()), 2),
)
print("2024년 2월~10월 평균", round(float(calm["2024-02":"2024-10"].mean()), 2))
print(
    "달마다의 표준편차(2016년~2020년 1월)",
    round(float(calm[:"2020-01"].std()), 2),
)

# %% 그림 10-7
fig, ax = plt.subplots(figsize=(7, 4.2))
for part in [gap[:"2020-01"], gap["2023-01":]]:
    shade = [
        NAVY
        if d < pd.Timestamp("2024-02")
        else BRICK
        if d < pd.Timestamp("2024-11")
        else TEAL
        for d in part.index
    ]
    ax.bar(part.index, part, width=22, color=shade, alpha=0.55, lw=0)
ax.axhline(0, color=NAVY, lw=0.8)
ax.axvspan(
    pd.Timestamp("2020-02"),
    pd.Timestamp("2022-12"),
    color=GRAY,
    alpha=0.13,
    lw=0,
)
ax.text(
    pd.Timestamp("2021-07"),
    4.6,
    "코로나19\n(계산에서 제외)",
    color=GRAY,
    fontsize=8,
    ha="center",
    weight="bold",
    linespacing=1.4,
)
for start, stop, label, color in [
    ("2016-01", "2020-01", "평균 +0.47", NAVY),
    ("2023-02", "2024-01", "+1.29", NAVY),
    ("2024-02", "2024-10", "+0.31", BRICK),
]:
    level = float(gap[start:stop].mean())
    ax.plot(
        [pd.Timestamp(start), pd.Timestamp(stop)],
        [level, level],
        color=color,
        lw=1.6,
    )
    ax.text(
        pd.Timestamp(start),
        level + 2.4 if color == BRICK else level + 3.2,
        label,
        fontsize=8,
        color=color,
        weight="bold",
    )
ax.text(
    pd.Timestamp("2024-02"),
    -2.6,
    "벽돌색: 시행 뒤 아홉 달    청록색: 이용 범위가 넓어진 뒤",
    fontsize=7.6,
    color=NAVY,
    ha="right",
)
ax.set_ylabel("서울 증감 − 서울 밖 증감(%p)", fontsize=9)
ax.set_ylim(-3.2, 5.8)
frame(ax)
fig.tight_layout()
fig.savefig("figures/fig_10_7.png", dpi=300)
plt.show()

# %% 비교군의 사정
big = t24[~t24["서울"] & (t24["앞"] >= 500_000)].copy()
big["증감(%)"] = (big["뒤"] / big["앞"] - 1) * 100
big = big.sort_values("증감(%)")[["앞", "뒤", "증감(%)"]].round(1)
print(pd.concat([big.head(4), big.tail(4)]).to_string())

# %% 그림 10-8
shown = pd.concat([big.head(4), big.tail(4)])
names = [f"{line} {name}" for line, name in shown.index]
change_pct = shown["증감(%)"].to_numpy()
fig, ax = plt.subplots(figsize=(7, 3.9))
bars = ax.barh(
    names,
    change_pct,
    color=[BRICK if v < 0 else TEAL for v in change_pct],
    alpha=0.55,
    height=0.6,
)
for bar, value in zip(bars, change_pct):
    ax.text(
        value + (1 if value > 0 else -1),
        bar.get_y() + 0.3,
        f"{value:+.1f}%",
        va="center",
        ha="left" if value > 0 else "right",
        fontsize=8,
        color=NAVY,
    )
notes = {
    "경원선 소요산": "2023. 12. 연천까지 연장",
    "중앙선 구리": "2024. 8. 별내선 개통",
    "경부선 화서": "2024. 1. 스타필드 수원 개점",
}
for i, name in enumerate(names):
    if name in notes:
        ax.text(
            3 if change_pct[i] < 0 else -3,
            i,
            notes[name],
            va="center",
            ha="left" if change_pct[i] < 0 else "right",
            fontsize=7.8,
            color=NAVY,
            weight="bold",
        )
ax.axvline(0, color=NAVY, lw=0.8)
ax.set_xlim(-48, 72)
ax.set_xlabel("2023년 2~10월 대비 2024년 2~10월 승차 증감(%)", fontsize=9)
frame(ax, grid="x")
fig.tight_layout()
fig.savefig("figures/fig_10_8.png", dpi=300)
plt.show()

# %% 세 역을 빼면
odd = [("경부선", "화서"), ("경원선", "소요산"), ("중앙선", "구리")]
rest = t24.drop(index=odd)
low, high = interval(rest)
print(f"세 역을 뺀 차이의 차이 {did(rest):+.2f}%p  [{low:+.2f}, {high:+.2f}]")
each = (t24["뒤"] / t24["앞"] - 1) * 100
middle = each.groupby(t24["서울"]).median()
print(
    f"역별 증감의 중앙값: 서울 {middle[True]:+.2f}%, 서울 밖 {middle[False]:+.2f}%"
)

# %% 시간대별
rows = []
for col in ["출근", "낮", "저녁"]:
    t = change(2024, col)
    low, high = interval(t)
    rows.append({"시간대": col, "차이": did(t), "하한": low, "상한": high})
    print(
        f"{col}  서울 {growth(t[t['서울']]):+5.2f}%  서울 밖 {growth(t[~t['서울']]):+5.2f}%"
        f"  차이 {did(t):+5.2f}%p  [{low:+.2f}, {high:+.2f}]"
    )
by_hour = pd.DataFrame(rows).set_index("시간대")

# %% 그림 10-9
fig, ax = plt.subplots(figsize=(7, 3.2))
spot = np.arange(len(by_hour))
ax.vlines(spot, by_hour["하한"], by_hour["상한"], color=NAVY, lw=1.8)
ax.scatter(spot, by_hour["차이"], color=NAVY, s=34, zorder=3)
for i, value in enumerate(by_hour["차이"]):
    ax.text(
        i + 0.07,
        value,
        f"{value:+.2f}",
        fontsize=8.4,
        color=NAVY,
        va="center",
        weight="bold",
    )
ax.axhline(0, color=BRICK, lw=1.2)
ax.set_xticks(spot, ["출근 (6~10시)", "낮 (10~17시)", "저녁 (17~24시)"])
ax.set_xlim(-0.5, 2.6)
ax.set_ylabel("차이의 차이(%p)", fontsize=9)
frame(ax)
fig.tight_layout()
fig.savefig("figures/fig_10_9.png", dpi=300)
plt.show()

# %% 그 뒤의 두 해
rows = []
for year in [2025, 2026]:
    t = change(year)
    low, high = interval(t)
    rows.append({"해": year, "서울": growth(t[t["서울"]]), "서울 밖": growth(t[~t["서울"]]), "차이": did(t), "하한": low, "상한": high})  # fmt: skip
    print(
        f"{year}  서울 {growth(t[t['서울']]):+5.2f}%  서울 밖 {growth(t[~t['서울']]):+5.2f}%"
        f"  차이 {did(t):+5.2f}%p  [{low:+.2f}, {high:+.2f}]"
    )
every = pd.concat([placebo, pd.DataFrame(rows).set_index("해")])

# %% 그림 10-10
fig, axes = plt.subplots(2, 1, figsize=(7, 6.4))
spot = np.arange(len(every))
labels = [f"{y}년" for y in every.index]
shade = [
    NAVY if y < 2024 else BRICK if y == 2024 else TEAL for y in every.index
]
ax = axes[0]
ax.vlines(spot, every["하한"], every["상한"], color=shade, lw=1.8)
ax.scatter(spot, every["차이"], color=shade, s=34, zorder=3)
for i, value in enumerate(every["차이"]):
    ax.text(
        i + 0.12,
        value,
        f"{value:+.2f}",
        fontsize=8,
        color=shade[i],
        va="center",
        weight="bold",
    )
ax.axhline(0, color=NAVY, lw=0.8)
ax.set_xticks(spot, labels)
ax.set_xlim(-0.5, len(every) - 0.2)
ax.set_ylabel("차이의 차이(%p)", fontsize=9)
frame(ax, "해마다의 차이의 차이와 95% 구간")
ax = axes[1]
ax.bar(
    spot - 0.2,
    every["서울"],
    width=0.4,
    color=NAVY,
    alpha=0.25,
    edgecolor=NAVY,
    lw=0.6,
    label="서울",
)
ax.bar(
    spot + 0.2,
    every["서울 밖"],
    width=0.4,
    color=TEAL,
    alpha=0.5,
    edgecolor=TEAL,
    lw=0.6,
    label="서울 밖",
)
for i, (a, b) in enumerate(zip(every["서울"], every["서울 밖"])):
    ax.text(
        i - 0.2,
        a + (0.25 if a >= 0 else -0.25),
        f"{a:+.1f}",
        ha="center",
        va="bottom" if a >= 0 else "top",
        fontsize=7.4,
        color=NAVY,
    )
    ax.text(
        i + 0.2,
        b + (0.25 if b >= 0 else -0.25),
        f"{b:+.1f}",
        ha="center",
        va="bottom" if b >= 0 else "top",
        fontsize=7.4,
        color=TEAL,
    )
ax.axhline(0, color=NAVY, lw=0.8)
ax.set_xticks(spot, labels)
ax.set_ylim(-2.2, 12.8)
ax.set_ylabel("전년 2~10월 대비 증감(%)", fontsize=9)
ax.legend(frameon=False, fontsize=8, loc="upper left")
frame(ax, "두 집단 각각의 증감")
fig.tight_layout()
fig.savefig("figures/fig_10_10.png", dpi=300)
plt.show()
