import time

import duckdb
import pandas as pd

start = time.perf_counter()
raw = pd.read_csv("data/raw/nps_202609.csv", encoding="cp949", dtype=str)
print(
    f"CSV를 판다스로 읽기      {time.perf_counter() - start:5.2f}초  {len(raw):,}줄"
)

start = time.perf_counter()
clean = pd.read_parquet("data/clean/pension.parquet")
print(
    f"Parquet을 판다스로 읽기  {time.perf_counter() - start:5.2f}초  {len(clean):,}줄"
)

start = time.perf_counter()
sql = "SELECT count(*) FROM 'data/clean/pension.parquet' WHERE 신규 > 0"
n = duckdb.sql(sql).fetchall()[0][0]
print(f"Parquet에 DuckDB로 묻기  {time.perf_counter() - start:5.2f}초  {n:,}줄")
