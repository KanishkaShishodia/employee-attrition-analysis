# 03_load_sql.py
# Creates SQLite DB from sql/schema.sql, loads cleaned CSVs, runs every query in sql/queries.sql,
# and saves each result as a CSV in reports/sql_results.
import os, re, sqlite3
import pandas as pd

DB, CLEAN, OUT = "data/attrition.db", "data/clean", "reports/sql_results"
os.makedirs(OUT, exist_ok=True)
if os.path.exists(DB):
    os.remove(DB)                      # start fresh every run

con = sqlite3.connect(DB)
con.execute("PRAGMA foreign_keys = ON")
con.executescript(open("sql/schema.sql", encoding="utf-8").read())

# ---------- load dimension tables ----------
for table in ["departments", "dim_employee", "dim_date"]:
    df = pd.read_csv(f"{CLEAN}/{table}.csv")
    df.to_sql(table, con, if_exists="append", index=False)
    print(f"Loaded {table:<16} {len(df):>5} rows")

# ---------- load fact table (add date keys for dim_date) ----------
fact = pd.read_csv(f"{CLEAN}/fact_employment.csv")
fact["HireDateID"] = pd.to_datetime(fact["HireDate"]).dt.strftime("%Y%m%d").astype(int)
exit_id = pd.to_numeric(pd.to_datetime(fact["ExitDate"]).dt.strftime("%Y%m%d")).astype("Int64")
fact["ExitDateID"] = exit_id.astype(object).where(exit_id.notna(), None)   # active employees -> NULL
fact.to_sql("fact_employment", con, if_exists="append", index=False)
print(f"Loaded {'fact_employment':<16} {len(fact):>5} rows")

bad_fk = con.execute("PRAGMA foreign_key_check").fetchall()
print("Foreign key problems:", len(bad_fk), "\n")

# ---------- run every query and save the result ----------
sql_text = open("sql/queries.sql", encoding="utf-8").read()
for block in [b.strip() for b in sql_text.split(";") if b.strip()]:
    m = re.search(r"--\s*(Q\d+)\s*:\s*(.+)", block)
    if not m:
        continue
    name = m.group(1) + "_" + re.sub(r"\W+", "_", m.group(2)).strip("_")[:40]
    result = pd.read_sql_query(block, con)
    result.to_csv(f"{OUT}/{name}.csv", index=False)
    print(f"=== {m.group(1)}: {m.group(2)}")
    print(result.to_string(index=False), "\n")

con.close()
print("Done. Database: data/attrition.db | Results: reports/sql_results/")