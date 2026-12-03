"""12장. 모델이 붙인 업종 범주를 채점한다."""

# %% 준비
import re

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib import font_manager
from matplotlib.colors import LinearSegmentedColormap

have = {f.name for f in font_manager.fontManager.ttflist}
for name in ["AppleGothic", "Malgun Gothic", "NanumGothic", "Noto Sans CJK KR"]:
    if name in have:
        plt.rcParams["font.family"] = name
        break
NAVY, BRICK, TEAL, GRAY = "#16324f", "#b5532a", "#2a7f73", "#9aa1ab"
ORDER = [
    "제조",
    "건설",
    "도소매",
    "음식숙박",
    "전문서비스",
    "의료복지",
    "교육",
    "기타",
]

truth = pd.read_csv("data/llm/truth.csv")
labels = pd.read_csv("data/llm/labels.csv")
df = truth.merge(labels[["번호", "답"]], on="번호")
known = df[df["정답"].notna()].copy()
blank = df[df["정답"].isna()].copy()
print(len(df), len(known), len(blank))
print(df["답"].value_counts().to_string())

# %% 얼마나 답했나
silent = known["답"].eq("모름")
print(
    f"업종을 아는 {len(known)}곳 가운데 모름 {silent.sum()}곳 ({silent.mean():.1%})"
)
said = known[~silent]
print(
    known.groupby("정답")["답"]
    .apply(lambda s: s.eq("모름").mean())
    .round(2)
    .to_string()
)


# %% 그림 12-4
def frame(ax, title=None, color=NAVY, grid="y"):
    """그래프마다 반복하는 꾸밈: 제목, 보조선, 테두리 정리."""
    if title:
        ax.set_title(title, fontsize=9, loc="left", color=color, weight="bold")
    ax.grid(axis=grid, color="#e3e7ec", lw=0.6)
    ax.set_axisbelow(True)
    ax.tick_params(labelsize=8)
    ax.spines[["top", "right"]].set_visible(False)


unknown = (
    known.groupby("정답")["답"]
    .agg(모름=lambda s: s.eq("모름").mean() * 100, 곳="size")
    .sort_values("모름")
)
fig, ax = plt.subplots(figsize=(7, 3.9))
bars = ax.barh(
    unknown.index,
    unknown["모름"],
    color=NAVY,
    alpha=0.22,
    edgecolor=NAVY,
    lw=0.6,
    height=0.6,
)
for bar, (name, row) in zip(bars, unknown.iterrows()):
    if row["모름"] >= 40:
        bar.set(color=BRICK, alpha=0.6)
    ax.text(
        row["모름"] + 0.8,
        bar.get_y() + 0.3,
        f"{row['모름']:.0f}%  ({row['곳']:.0f}곳 가운데)",
        va="center",
        fontsize=8,
        color=NAVY,
    )
ax.axvline(silent.mean() * 100, color=TEAL, lw=1.1, ls="--")
ax.text(
    silent.mean() * 100 + 0.6,
    -0.42,
    f"전체 {silent.mean():.1%}",
    fontsize=8,
    color=TEAL,
    weight="bold",
    va="center",
)
ax.set_xlim(0, 66)
ax.set_xlabel("모델이 ‘모름’이라고 답한 비율(%)", fontsize=9)
ax.set_ylabel("자료에 적힌 업종", fontsize=9)
frame(ax, grid="x")
fig.tight_layout()
fig.savefig("figures/fig_12_4.png", dpi=300)
plt.show()

# %% 얼마나 맞았나
hit = said["답"].eq(said["정답"])
print(f"답한 {len(said)}곳 가운데 맞은 것 {hit.sum()}곳 ({hit.mean():.1%})")
print(f"400곳 전체로 보면 {hit.sum() / len(known):.1%}")

rng = np.random.default_rng(12)
draws = [
    hit.sample(len(hit), replace=True, random_state=rng).mean()
    for _ in range(2000)
]
low, high = np.percentile(draws, [2.5, 97.5])
print(f"95% 구간 [{low:.1%}, {high:.1%}]")

# %% 어디서 틀렸나
cross = pd.crosstab(said["정답"], said["답"]).reindex(
    index=ORDER, columns=ORDER, fill_value=0
)
print(cross.to_string())

# %% 그림 12-6
share = cross.div(cross.sum(axis=1), axis=0)
shade = LinearSegmentedColormap.from_list("navy", ["#ffffff", NAVY])
fig, ax = plt.subplots(figsize=(6.4, 5.2))
ax.imshow(share, cmap=shade, vmin=0, vmax=1.15)
for i in range(len(ORDER)):
    for j in range(len(ORDER)):
        n = cross.iat[i, j]
        if n:
            wrong_and_big = i != j and n >= 6
            ax.text(
                j,
                i,
                n,
                ha="center",
                va="center",
                fontsize=9.5,
                weight="bold" if i == j or wrong_and_big else "normal",
                color="white"
                if share.iat[i, j] > 0.5
                else BRICK
                if wrong_and_big
                else NAVY,
            )
    ax.add_patch(
        plt.Rectangle((i - 0.5, i - 0.5), 1, 1, fill=False, ec=TEAL, lw=1.6)
    )
ax.set_xticks(range(len(ORDER)), ORDER, rotation=35, ha="right", fontsize=8.5)
ax.set_yticks(
    range(len(ORDER)),
    [f"{name} ({cross.loc[name].sum()})" for name in ORDER],
    fontsize=8.5,
)
ax.set_xlabel("모델의 답", fontsize=9)
ax.set_ylabel("자료에 적힌 업종 (괄호 안은 모델이 답한 곳의 수)", fontsize=9)
ax.set_xticks(np.arange(-0.5, len(ORDER)), minor=True)
ax.set_yticks(np.arange(-0.5, len(ORDER)), minor=True)
ax.grid(which="minor", color="#e3e7ec", lw=0.6)
ax.tick_params(which="minor", length=0)
fig.tight_layout()
fig.savefig("figures/fig_12_6.png", dpi=300)
plt.show()

# %% 범주마다
rows = []
for name in ORDER:
    answered = said["답"].eq(name)
    actual = said["정답"].eq(name)
    both = (answered & actual).sum()
    rows.append({
        "범주": name, "이렇게 답한 곳": answered.sum(), "그중 맞은 비율": both / max(answered.sum(), 1),
        "실제 이 범주": actual.sum(), "그중 찾아낸 비율": both / max(actual.sum(), 1),
    })  # fmt: skip
each = pd.DataFrame(rows).set_index("범주")
print(each.round(2).to_string())

# %% 그림 12-7
spot = np.arange(len(each))
fig, ax = plt.subplots(figsize=(7, 4.2))
ax.bar(
    spot - 0.2,
    each["그중 맞은 비율"] * 100,
    width=0.4,
    color=NAVY,
    alpha=0.25,
    edgecolor=NAVY,
    lw=0.6,
    label="정밀도: 이 범주라고 답한 것 가운데 맞은 비율",
)
ax.bar(
    spot + 0.2,
    each["그중 찾아낸 비율"] * 100,
    width=0.4,
    color=TEAL,
    alpha=0.5,
    edgecolor=TEAL,
    lw=0.6,
    label="재현율: 실제 이 범주인 곳 가운데 찾아낸 비율",
)
for i, (_, row) in enumerate(each.iterrows()):
    ax.text(
        i - 0.2,
        row["그중 맞은 비율"] * 100 + 1.5,
        f"{row['그중 맞은 비율'] * 100:.0f}\n({row['이렇게 답한 곳']:.0f}곳)",
        ha="center",
        fontsize=7.2,
        color=NAVY,
        linespacing=1.3,
    )
    ax.text(
        i + 0.2,
        row["그중 찾아낸 비율"] * 100 + 1.5,
        f"{row['그중 찾아낸 비율'] * 100:.0f}\n({row['실제 이 범주']:.0f}곳)",
        ha="center",
        fontsize=7.2,
        color=TEAL,
        linespacing=1.3,
    )
ax.set_xticks(spot, each.index)
ax.set_ylim(0, 132)
ax.set_yticks(range(0, 101, 20))
ax.set_ylabel("비율(%)", fontsize=9)
ax.legend(frameon=False, fontsize=8, loc="upper left", ncol=1)
frame(ax)
fig.tight_layout()
fig.savefig("figures/fig_12_7.png", dpi=300)
plt.show()

# %% 낱말 규칙과 비교하기
RULES = {
    "기타": "교회|구청|시청|경찰서|소방서|입주자|관리사무소|금고|협회|재단|운수|교통|관광",
    "교육": "학교|유치원|어린이집|학원|아카데미",
    "의료복지": "의원|병원|치과|내과|외과|안과|요양|복지|돌봄|보호센터|아동센터|자활",
    "건설": "건설|토건|개발|조경|설비|전기|전력|소방|인테리어|이엔씨|이앤씨|공사",
    "음식숙박": "식당|푸드|에프앤비|호텔",
    "전문서비스": "엔지니어링|이엔지|이앤지|소프트|솔루션|컨설팅|디자인|법인|연구소|정보",
    "도소매": "상사|유통|마트|약국|약품|수산|교역|인터내셔널",
    "제조": "테크|산업|정밀|기계|제약|화학|케미칼|폴리머|금속|공업",
}


def by_rule(name):
    """위에서부터 차례로, 낱말이 처음 나오는 범주를 답한다."""
    for label, words in RULES.items():
        if re.search(words, name):
            return label
    return "모름"


known["규칙"] = known["이름"].map(by_rule)
rows = []
for who in ["답", "규칙"]:
    spoke = known[who].ne("모름")
    right = known[who].eq(known["정답"])
    rows.append({
        "방법": "모델" if who == "답" else "낱말 규칙", "답한 비율": spoke.mean(),
        "답한 것 중 맞은 비율": right[spoke].mean(), "전체 중 맞은 비율": right.mean(),
    })  # fmt: skip
versus = pd.DataFrame(rows).set_index("방법")
print(versus.round(3).to_string())
same = known["답"].eq(known["규칙"])
print(f"두 방법이 같은 답을 낸 곳 {same.sum()}곳 ({same.mean():.1%})")

# %% 그림 12-8
fig, ax = plt.subplots(figsize=(7, 3.6))
spot = np.arange(3)
for shift, (who, color, alpha) in zip(
    [-0.2, 0.2], [("모델", NAVY, 0.25), ("낱말 규칙", BRICK, 0.5)]
):
    values = versus.loc[who] * 100
    ax.bar(
        spot + shift,
        values,
        width=0.4,
        color=color,
        alpha=alpha,
        edgecolor=color,
        lw=0.6,
        label=who,
    )
    for i, value in enumerate(values):
        ax.text(
            i + shift,
            value + 1.5,
            f"{value:.1f}%",
            ha="center",
            fontsize=8.2,
            color=color,
            weight="bold",
        )
ax.set_xticks(
    spot,
    [
        "답한 비율\n(400곳 가운데)",
        "답한 것 가운데\n맞은 비율",
        "400곳 전체 가운데\n맞은 비율",
    ],
)
ax.set_ylim(0, 90)
ax.set_ylabel("비율(%)", fontsize=9)
ax.legend(frameon=False, fontsize=8)
frame(ax)
fig.tight_layout()
fig.savefig("figures/fig_12_8.png", dpi=300)
plt.show()

# %% 정답표를 의심한다
miss = said[~hit]
pairs = miss.groupby(["정답", "답"]).size().sort_values(ascending=False)
print(pairs.head(6).to_string())
public = miss[miss["이름"].str.contains("학교|교육지원청")]
print(public[["이름", "업종명", "답"]].to_string(index=False))

# %% 현장 이름
site = known["이름"].str.contains("공사")
for flag, part in known.groupby(site):
    spoke = part["답"].ne("모름")
    right = part["답"].eq(part["정답"])
    print(
        f"이름에 '공사'가 {'있는' if flag else '없는'} {len(part)}곳: "
        f"답한 비율 {spoke.mean():.0%}, 답한 것 중 맞은 비율 {right[spoke].mean():.0%}"
    )
print(known.loc[site, "정답"].value_counts().to_string())

# %% 업종이 비어 있는 곳
both = pd.DataFrame({
    "업종을 아는 400곳": known["답"].value_counts(normalize=True),
    "업종이 빈 200곳": blank["답"].value_counts(normalize=True),
}).reindex([*ORDER, "모름"]).fillna(0)  # fmt: skip
print((both * 100).round(1).to_string())

# %% 그림 12-9
fig, ax = plt.subplots(figsize=(7, 4.0))
spot = np.arange(len(both))
ax.bar(
    spot - 0.2,
    both.iloc[:, 0] * 100,
    width=0.4,
    color=NAVY,
    alpha=0.25,
    edgecolor=NAVY,
    lw=0.6,
    label="업종을 아는 400곳 (채점한 곳)",
)
ax.bar(
    spot + 0.2,
    both.iloc[:, 1] * 100,
    width=0.4,
    color=BRICK,
    alpha=0.55,
    edgecolor=BRICK,
    lw=0.6,
    label="업종이 비어 있는 200곳 (쓰려는 곳)",
)
for i, (a, b) in enumerate(zip(both.iloc[:, 0] * 100, both.iloc[:, 1] * 100)):
    ax.text(i - 0.2, a + 0.6, f"{a:.1f}", ha="center", fontsize=7.4, color=NAVY)
    ax.text(
        i + 0.2, b + 0.6, f"{b:.1f}", ha="center", fontsize=7.4, color=BRICK
    )
ax.set_xticks(spot, both.index)
ax.set_ylim(0, 34)
ax.set_ylabel("모델이 이 범주로 답한 비율(%)", fontsize=9)
ax.legend(frameon=False, fontsize=8, loc="upper left")
frame(ax)
fig.tight_layout()
fig.savefig("figures/fig_12_9.png", dpi=300)
plt.show()

# %% 전체로 넓히면
TOTAL = 77_458  # 가입 중이면서 업종코드가 999999인 사업장
rng = np.random.default_rng(12)
for name in ["교육", "의료복지", "기타"]:
    is_it = blank["답"].eq(name)
    draws = [
        is_it.sample(len(is_it), replace=True, random_state=rng).mean()
        for _ in range(2000)
    ]
    low, high = np.percentile(draws, [2.5, 97.5])
    print(
        f"{name}: 표본의 {is_it.mean():.1%} [{low:.1%}, {high:.1%}]"
        f" → 전체로는 {is_it.mean() * TOTAL:,.0f}곳 [{low * TOTAL:,.0f}, {high * TOTAL:,.0f}]"
    )

# %% 사람이 채울 표
sheet = blank.sample(100, random_state=12).sort_values("번호")[["번호", "이름"]]
sheet["사람의 판단"] = ""
sheet["근거"] = ""
sheet.to_csv("data/llm/audit_sheet.csv", index=False, encoding="utf-8-sig")
print(
    len(sheet),
    "곳을 data/llm/audit_sheet.csv에 적었다. 모델의 답은 일부러 뺐다",
)
n = 1.96**2 * 0.5 * 0.5 / 0.05**2
print(f"±5%p로 알려면 {n:.0f}곳, ±10%p면 {n / 4:.0f}곳")
