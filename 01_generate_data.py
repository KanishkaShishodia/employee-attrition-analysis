# 01_generate_data.py
# Generates synthetic HR data (fixed seed) into data/raw with deliberate data-quality problems.
import os, json
import numpy as np
import pandas as pd

SEED = 42
rng = np.random.default_rng(SEED)
N = 1500
SNAPSHOT = pd.Timestamp("2026-11-01")   # assumption: data is as of this date

os.makedirs("data/raw", exist_ok=True)
os.makedirs("reports", exist_ok=True)

# ---------- departments ----------
departments = pd.DataFrame({
    "DepartmentID": [1, 2, 3, 4, 5, 6],
    "DepartmentName": ["Sales", "R&D", "HR", "Finance", "IT", "Marketing"],
    "Location": ["Delhi", "Pune", "Delhi", "Mumbai", "Bengaluru", "Mumbai"],
})
dept_id = rng.choice(departments["DepartmentID"], N, p=[.25, .30, .08, .10, .15, .12])

# ---------- employee attributes ----------
emp_id = np.arange(1001, 1001 + N)
gender = rng.choice(["Male", "Female"], N, p=[.58, .42])
age = rng.integers(21, 60, N)
education = rng.choice(["Diploma", "Bachelors", "Masters", "PhD"], N, p=[.10, .50, .32, .08])
tenure = np.clip((age - 21) * rng.random(N) * 0.6 + rng.random(N), 0.1, 30).round(1)
salary = (rng.normal(45000, 14000, N) + tenure * 700).clip(18000, 250000).round(-2)
overtime = rng.choice(["Yes", "No"], N, p=[.28, .72])
satisfaction = rng.integers(1, 5, N)                       # 1 (low) to 4 (high)
years_since_promo = np.minimum(rng.integers(0, 8, N), np.floor(tenure)).astype(int)

# ---------- attrition: driven by known factors (so insights are real) ----------
p = (0.06
     + 0.12 * (tenure < 2)
     + 0.10 * (overtime == "Yes")
     + 0.08 * (salary < 35000)
     + 0.05 * (dept_id == 1)          # Sales
     + 0.04 * (satisfaction == 1))
attrition = rng.random(N) < p

# ---------- dates ----------
leave_days = rng.integers(0, 731, N)
exit_all = pd.Series(SNAPSHOT - pd.to_timedelta(leave_days, unit="D").values)
end_date = exit_all.where(attrition, SNAPSHOT)             # leavers: exit date, stayers: snapshot
hire_date = end_date - pd.to_timedelta((tenure * 365).round().astype(int), unit="D").values
exit_date = exit_all.where(attrition, pd.NaT)              # active employees have no exit date

emp = pd.DataFrame({"EmployeeID": emp_id, "Gender": gender, "Age": age, "Education": education})
fact = pd.DataFrame({
    "EmployeeID": emp_id, "DepartmentID": dept_id,
    "HireDate": hire_date.dt.strftime("%Y-%m-%d"),
    "ExitDate": exit_date.dt.strftime("%Y-%m-%d"),
    "TenureYears": tenure, "MonthlySalary": salary, "OverTime": overtime,
    "JobSatisfaction": satisfaction.astype(float), "YearsSincePromotion": years_since_promo,
    "Attrition": np.where(attrition, "Yes", "No"),
})

# ---------- ground truth (before errors) for reconciliation later ----------
truth = {
    "total_employees": int(N),
    "attrition_count": int(attrition.sum()),
    "attrition_rate_pct": round(float(attrition.mean() * 100), 2),
    "attrition_rate_by_department_pct": {
        str(departments.loc[departments.DepartmentID == k, "DepartmentName"].iloc[0]): round(float(v), 2)
        for k, v in fact.groupby("DepartmentID")["Attrition"].apply(lambda s: (s == "Yes").mean() * 100).items()
    },
}
with open("reports/ground_truth.json", "w") as f:
    json.dump(truth, f, indent=2)

# ---------- inject data-quality problems (disjoint rows for each issue) ----------
perm = rng.permutation(N)
def take(start, k): return perm[start:start + k]

# 1) missing values
fact.loc[take(0, 30), "TenureYears"] = np.nan
emp.loc[take(30, 15), "Gender"] = np.nan
fact.loc[take(45, 25), "JobSatisfaction"] = np.nan

# 2) invalid values
emp.loc[take(70, 10), "Age"] = rng.choice([-5, 0, 150, 200], 10)
fact.loc[take(80, 8), "MonthlySalary"] = rng.choice([0, -45000], 8)
fact.loc[take(88, 6), "MonthlySalary"] = 900000                       # outliers
leaver_idx = np.where(attrition)[0]
for i in rng.choice(leaver_idx, 8, replace=False):                    # exit before hire
    fact.at[i, "ExitDate"] = (hire_date.iloc[i] - pd.Timedelta(days=30)).strftime("%Y-%m-%d")

# 3) inconsistent text (same meaning, different spelling)
g_var = {"Male": ["male", "MALE", "M", "Male "], "Female": ["female", "FEMALE", "F", "Female "]}
for i in take(94, 40):
    emp.at[i, "Gender"] = rng.choice(g_var[emp.at[i, "Gender"]])
yn_var = {"Yes": ["yes", "Y", "YES "], "No": ["no", "N", "NO "]}
for i in take(134, 40):
    fact.at[i, "OverTime"] = rng.choice(yn_var[fact.at[i, "OverTime"]])
for i in take(174, 30):
    fact.at[i, "Attrition"] = rng.choice(yn_var[fact.at[i, "Attrition"]])

# 4) duplicates (20 employees appear twice in both tables)
dup_idx = rng.choice(N, 20, replace=False)
emp = pd.concat([emp, emp.iloc[dup_idx]]).sample(frac=1, random_state=SEED).reset_index(drop=True)
fact = pd.concat([fact, fact.iloc[dup_idx]]).sample(frac=1, random_state=SEED).reset_index(drop=True)

# ---------- calendar table ----------
dates = pd.date_range("2000-01-01", "2026-12-31", freq="D")
dim_date = pd.DataFrame({
    "DateID": dates.strftime("%Y%m%d").astype(int),
    "Date": dates.strftime("%Y-%m-%d"),
    "Year": dates.year, "Quarter": dates.quarter,
    "Month": dates.month, "MonthName": dates.strftime("%B"),
})

# ---------- save ----------
departments.to_csv("data/raw/departments.csv", index=False)
emp.to_csv("data/raw/dim_employee.csv", index=False)
fact.to_csv("data/raw/fact_employment.csv", index=False)
dim_date.to_csv("data/raw/dim_date.csv", index=False)

print("Rows -> departments:", len(departments), "| dim_employee:", len(emp),
      "| fact_employment:", len(fact), "| dim_date:", len(dim_date))
print("Ground truth:", truth)