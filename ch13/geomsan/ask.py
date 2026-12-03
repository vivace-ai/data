import duckdb

PENSION = "data/clean/pension.parquet"


def by_size():
    sql = f"""
        SELECT
            CASE WHEN 가입자 < 10 THEN '1) 3~9명'
                 WHEN 가입자 < 100 THEN '2) 10~99명'
                 WHEN 가입자 < 1000 THEN '3) 100~999명'
                 ELSE '4) 1000명 이상' END AS 규모,
            count(*) AS 사업장,
            sum(가입자) AS 가입자,
            round(sum(신규) * 100.0 / sum(가입자), 2) AS 채용률
        FROM '{PENSION}'
        WHERE 상태 = '1' AND 가입자 > 0
        GROUP BY 규모
        ORDER BY 규모
    """
    result = duckdb.sql(sql)
    return result


if __name__ == "__main__":
    print(by_size())
