import re, os, duckdb
HERE=os.path.dirname(os.path.abspath(__file__))
def queries(raw=None):
    raw=raw or os.path.join(HERE,"data_raw","order_lines.csv")
    sql=open(os.path.join(HERE,"queries.sql")).read().replace("{raw}",raw)
    return {m.group(1):m.group(2).strip().rstrip(";") for m in re.finditer(r"-- name: (\w+)\n(.*?)(?=\n-- name:|\Z)",sql,re.S)}
def connect(raw=None):
    Q=queries(raw); con=duckdb.connect(); con.execute("PRAGMA memory_limit='1.5GB'"); con.execute(Q["clean"]); return con,Q
