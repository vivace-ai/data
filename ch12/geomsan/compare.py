"""파일로 받은 것과 API로 받은 것이 같은 표가 되는지 본다."""

import pandas as pd

old = pd.read_parquet("data/clean/subway_file.parquet")
new = pd.read_parquet("data/clean/subway.parquet")
print(f"파일에서 {len(old):,}줄, API에서 {len(new):,}줄")
print(f"승차 합계 {old['승차'].sum():,} / {new['승차'].sum():,}")
print("두 표는 같다" if old.equals(new) else "두 표는 다르다")
