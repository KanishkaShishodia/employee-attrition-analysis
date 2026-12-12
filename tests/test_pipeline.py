# tests/test_pipeline.py
# Simple checks: cleaned data is valid and totals match the ground truth made before errors were injected.
# Run from the project folder:  python tests/test_pipeline.py
import json, os, sqlite3
import pandas as pd

fact = pd.read_csv("data/clean/fact_employment.csv")
emp = pd.read_csv("data/clean/dim_employee.csv")
dept = pd.read_csv("data/clean/departments.csv")
truth = json.load(open("reports/ground_truth.json"))

def check(name, condition):
    print(("PASS  " if condition else "FAIL  ") + name)
    return bool(condition)

results = []
results.append(check("no duplicate EmployeeID in fact_employment", fact["EmployeeID"].is_unique))
results.append(check("no duplicate EmployeeID in dim_employee", emp["EmployeeID"].is_unique))
results.append(check("every fact row has an employee", fact["EmployeeID"].isin(emp["EmployeeID"]).all()))
results.append(check("every fact row has a department", fact["DepartmentID"].isin(dept["DepartmentID"]).all()))
results.append(check("Attrition is only Yes/No", set(fact["Attrition"]) <= {"Yes", "No"}))
results.append(check("OverTime is only Yes/No", set(fact["OverTime"]) <= {"Yes", "No"}))
results.append(check("Gender is Male/Female/Unknown", set(emp["Gender"]) <= {"Male", "Female", "Unknown"}))
results.append(check("Age is between 18 and 65", emp["Age"].between(18, 65).all()))
results.append(check("MonthlySalary is above 0", (fact["MonthlySalary"] > 0).all()))
results.append(check("no missing TenureYears", fact["TenureYears"].notna().all()))
results.append(check("total employees equals ground truth", len(fact) == truth["total_employees"]))
results.append(check("leavers equal ground truth", int(fact["AttritionFlag"].sum()) == truth["attrition_count"]))

rate = round(fact["AttritionFlag"].mean() * 100, 2)
results.append(check(f"attrition rate {rate}% equals ground truth", rate == truth["attrition_rate_pct"]))

df = fact.merge(dept, on="DepartmentID")
by_dept = df.groupby("DepartmentName")["AttritionFlag"].mean().mul(100).round(2).to_dict()
results.append(check("department rates equal ground truth", by_dept == truth["attrition_rate_by_department_pct"]))

if os.path.exists("data/attrition.db"):
    con = sqlite3.connect("data/attrition.db")
    total, left = con.execute("SELECT COUNT(*), SUM(AttritionFlag) FROM fact_employment").fetchone()
    results.append(check("SQL total and leavers equal Python", total == len(fact) and left == int(fact["AttritionFlag"].sum())))
    con.close()

print(f"\n{sum(results)} of {len(results)} checks passed")
raise SystemExit(0 if all(results) else 1)
