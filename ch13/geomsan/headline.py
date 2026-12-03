"""13장. 같은 숫자를 적는 여러 가지 방법."""

# %% 같은 숫자로 쓴 세 문장
import json

import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.colors import to_rgba

have = {f.name for f in font_manager.fontManager.ttflist}
for name in ["AppleGothic", "Malgun Gothic", "NanumGothic", "Noto Sans CJK KR"]:
    if name in have:
        plt.rcParams["font.family"] = name
        break
plt.rcParams["axes.unicode_minus"] = False
NAVY, BRICK, TEAL, GRAY = "#16324f", "#b5532a", "#2a7f73", "#9aa1ab"

with open("report/numbers.json", encoding="utf-8") as file:
    n = json.load(file)

print(f"가: 기후동행카드 시행 뒤 서울 지하철 승차 {n['서울_증감']:.1f}% 증가")
print(f"나: 서울의 승차 증가율, 서울 밖의 {n['배수']:.1f}배")
print(
    f"다: 서울이 서울 밖보다 {n['차이']:.2f}%p 더 늘었으나, 정책이 없던 해와 구별되지 않아"
)

# %% 반올림
for digits in [0, 1, 2]:
    a, b = round(n["서울_증감"], digits), round(n["밖_증감"], digits)
    print(
        f"소수 {digits}자리: 서울 {a:.{digits}f}%, 서울 밖 {b:.{digits}f}%"
        f" → 뺀 값 {a - b:.{digits}f}%p, 빼고 나서 반올림하면 {n['차이']:.{digits}f}%p"
    )

# %% 세로축의 시작점
values = [n["서울_증감"], n["밖_증감"]]
for bottom in [1.4, 0]:
    heights = [value - bottom for value in values]
    print(
        f"세로축이 {bottom}%에서 시작: 막대의 높이 {heights[0]:.2f}, {heights[1]:.2f}"
        f" → 서울의 막대가 {heights[0] / heights[1]:.1f}배 높다"
    )

# %% 그림 13-3
fig, axes = plt.subplots(2, 1, figsize=(7, 5.2))
for ax, bottom, title in zip(
    axes, [1.4, 0], ["세로축을 1.4%에서 시작", "세로축을 0%에서 시작"]
):
    heights = [value - bottom for value in values]
    ax.bar(
        ["서울 안", "서울 밖"],
        heights,
        bottom=bottom,
        width=0.32,
        color=[to_rgba(BRICK, 0.55), to_rgba(NAVY, 0.22)],
        edgecolor=[BRICK, NAVY],
        linewidth=0.9,
    )
    for x, value in enumerate(values):
        ax.text(
            x,
            value + 0.03,
            f"{value:.2f}%",
            ha="center",
            va="bottom",
            fontsize=9,
        )
    ax.set_ylim(bottom, 2.6)
    ax.set_xlim(-0.8, 1.8)
    ax.set_title(
        f"{title}: 서울의 막대가 {heights[0] / heights[1]:.1f}배 높다",
        fontsize=9,
        loc="left",
        color=NAVY,
        weight="bold",
    )
    ax.set_ylabel("승차 증감률(%)", fontsize=8)
    ax.grid(axis="y", color="#e3e7ec", lw=0.6)
    ax.set_axisbelow(True)
    ax.tick_params(labelsize=8)
    ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
fig.savefig("figures/fig_13_3.png", dpi=300)
plt.show()

# %% 그림 13-6
found = sorted(n["창_목록"], key=lambda w: w["차이"])
fig, ax = plt.subplots(figsize=(7, 3.6))
for x, w in enumerate(found):
    chosen = (w["첫달"], w["끝달"]) == (n["첫달"], n["끝달"])
    color = BRICK if chosen else NAVY
    ax.vlines(
        x,
        w["하한"],
        w["상한"],
        color=color,
        lw=1.6 if chosen else 0.9,
        alpha=1 if chosen else 0.45,
    )
    ax.plot(x, w["차이"], "o", color=color, ms=5 if chosen else 3.5)
    if chosen:
        ax.annotate(
            f"보고서에 쓴 기간\n{w['첫달']}~{w['끝달']}월: {w['차이']:+.2f}%p",
            (x, w["상한"]),
            (x - 5.5, w["상한"] + 0.55),
            fontsize=8,
            color=BRICK,
            arrowprops={"arrowstyle": "-", "color": BRICK, "lw": 0.7},
        )
ax.axhline(0, color=TEAL, lw=1.0, ls="--")
ax.text(
    len(found) - 0.4,
    0.04,
    "0 (차이 없음)",
    color=TEAL,
    fontsize=8,
    ha="right",
    va="bottom",
)
ax.set_xticks(
    range(len(found)),
    [f"{w['첫달']}~{w['끝달']}" for w in found],
    rotation=90,
    fontsize=7,
)
ax.set_xlabel("비교한 달(첫 달~끝 달). 차이가 작은 순서", fontsize=8)
ax.set_ylabel("차이의 차이(%p)", fontsize=8)
ax.set_ylim(-1.2, 3.4)
ax.grid(axis="y", color="#e3e7ec", lw=0.6)
ax.set_axisbelow(True)
ax.tick_params(axis="y", labelsize=8)
ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
fig.savefig("figures/fig_13_6.png", dpi=300)
plt.show()
