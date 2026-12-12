# 02_clean_data.py
# Reads data/raw, fixes data-quality problems, writes data/clean and reports/data_quality_log.csv.
# Assumption: snapshot date is 2026-11-01 (same as the generator).
import os, json
import numpy as np
import pandas as pd

RAW, CLEAN, REPORTS = "data/raw", "data/clean", "reports"
SNAPSHOT = pd.Timestamp("2026-11-01")
os.makedirs(CLEAN, exist_ok=True)
os.makedirs(REPORTS, exist_ok=True)

log = []
def add(issue, rule, n):
    log.append({"issue": issue, "rule_applied": rule, "rows_affected": int(n)})
    print(f"{issue:<45} {int(n):>5}")

def yes_no(s):
    return s.str.strip().str.upper().map({"YES": "Yes", "Y": "Yes", "NO": "No", "N": "No"})

# ---------- read ----------
dept = pd.read_csv(f"{RAW}/departments.csv")
emp = pd.read_csv(f"{RAW}/dim_employee.csv")
fact = pd.read_csv(f"{RAW}/fact_employment.csv")
dim_date = pd.read_csv(f"{RAW}/dim_date.csv")
print("Rows read -> dim_employee:", len(emp), "| fact_employment:", len(fact), "\n")

# ================= dim_employee =================
# 1) duplicates (removed rows are saved, not lost)
dup = emp.duplicated(subset="EmployeeID")
emp[dup].to_csv(f"{REPORTS}/removed_duplicates_dim_employee.csv", index=False)
add("Duplicate employees (dim_employee)", "Keep first row per EmployeeID; removed copies saved to reports/", dup.sum())
emp = emp.drop_duplicates(subset="EmployeeID", keep="first").reset_index(drop=True)

# 2) inconsistent Gender text
old = emp["Gender"]
new = old.str.strip().str.lower().map({"m": "Male", "male": "Male", "f": "Female", "female": "Female"})
add("Inconsistent text (Gender)", "Trim spaces, ignore case, map M/F to Male/Female", (old.notna() & (old != new)).sum())
emp["Gender"] = new

# 3) missing Gender
add("Missing values (Gender)", "Fill blank Gender with 'Unknown' (row kept)", emp["Gender"].isna().sum())
emp["Gender"] = emp["Gender"].fillna("Unknown")

# 4) invalid Age
bad_age = (emp["Age"] < 18) | (emp["Age"] > 65)
median_age = emp.loc[~bad_age, "Age"].median()
add("Invalid values (Age outside 18-65)", "Replace with median of valid ages", bad_age.sum())
emp.loc[bad_age, "Age"] = median_age
emp["Age"] = emp["Age"].round().astype(int)

# ================= fact_employment =================
# 5) duplicates
dup = fact.duplicated(subset="EmployeeID")
fact[dup].to_csv(f"{REPORTS}/removed_duplicates_fact_employment.csv", index=False)
add("Duplicate employees (fact_employment)", "Keep first row per EmployeeID; removed copies saved to reports/", dup.sum())
fact = fact.drop_duplicates(subset="EmployeeID", keep="first").reset_index(drop=True)

# 6) inconsistent Yes/No text
for col in ["OverTime", "Attrition"]:
    old = fact[col]
    new = yes_no(old)
    add(f"Inconsistent text ({col})", "Trim spaces, ignore case, map Y/N/yes/no to Yes/No", (old.notna() & (old != new)).sum())
    fact[col] = new

# 7) exit date before hire date
hire = pd.to_datetime(fact["HireDate"])
exit_ = pd.to_datetime(fact["ExitDate"])
bad_exit = exit_.notna() & (exit_ < hire)
add("Invalid values (ExitDate before HireDate)", "Set ExitDate blank (unknown); Attrition stays Yes", bad_exit.sum())
exit_ = exit_.mask(bad_exit)

# 8) invalid salary
sal = fact["MonthlySalary"]
bad_low = sal <= 0
bad_high = sal > 250000
add("Invalid values (Salary zero or negative)", "Replace with median salary of the same department", bad_low.sum())
add("Outliers (Salary above 250000)", "Replace with median salary of the same department", bad_high.sum())
fact["MonthlySalary"] = sal.mask(bad_low | bad_high)
dept_median = fact.groupby("DepartmentID")["MonthlySalary"].transform("median")
fact["MonthlySalary"] = fact["MonthlySalary"].fillna(dept_median).round(-2).astype(int)

# 9) missing tenure
miss = fact["TenureYears"].isna()
end = exit_.fillna(SNAPSHOT)
calc = ((end - hire).dt.days / 365).round(1)
can_calc = miss & ~((fact["Attrition"] == "Yes") & exit_.isna())
add("Missing values (TenureYears)", "Recalculate from HireDate and ExitDate (or snapshot date)", can_calc.sum())
fact.loc[can_calc, "TenureYears"] = calc[can_calc]
rest = fact["TenureYears"].isna()
add("Missing TenureYears that could not be calculated", "Fill with department median tenure", rest.sum())
fact["TenureYears"] = fact["TenureYears"].fillna(fact.groupby("DepartmentID")["TenureYears"].transform("median"))

# 10) missing JobSatisfaction
miss = fact["JobSatisfaction"].isna()
add("Missing values (JobSatisfaction)", "Fill with median score", miss.sum())
fact["JobSatisfaction"] = fact["JobSatisfaction"].fillna(fact["JobSatisfaction"].median()).round().astype(int)

# 11) promotion years cannot exceed tenure
too_long = fact["YearsSincePromotion"] > fact["TenureYears"]
add("Invalid values (YearsSincePromotion > tenure)", "Cap at whole years of tenure", too_long.sum())
fact["YearsSincePromotion"] = np.minimum(fact["YearsSincePromotion"], np.floor(fact["TenureYears"])).astype(int)

# 12) orphan checks (reported, never dropped)
add("Orphan rows (EmployeeID not in dim_employee)", "Check only; no rows dropped", (~fact["EmployeeID"].isin(emp["EmployeeID"])).sum())
add("Orphan rows (DepartmentID not in departments)", "Check only; no rows dropped", (~fact["DepartmentID"].isin(dept["DepartmentID"])).sum())

# ---------- derived columns ----------
fact["TenureBand"] = pd.cut(fact["TenureYears"], bins=[-0.01, 2, 5, 10, 100],
                            labels=["0-2 yrs", "2-5 yrs", "5-10 yrs", "10+ yrs"]).astype(str)
fact["SalaryBand"] = pd.cut(fact["MonthlySalary"], bins=[0, 35000, 60000, np.inf], right=False,
                            labels=["Low", "Medium", "High"]).astype(str)
fact["AttritionFlag"] = (fact["Attrition"] == "Yes").astype(int)
fact["HireDate"] = hire.dt.strftime("%Y-%m-%d")
fact["ExitDate"] = exit_.dt.strftime("%Y-%m-%d")

# ---------- save ----------
dept.to_csv(f"{CLEAN}/departments.csv", index=False)
emp.to_csv(f"{CLEAN}/dim_employee.csv", index=False)
fact.to_csv(f"{CLEAN}/fact_employment.csv", index=False)
dim_date.to_csv(f"{CLEAN}/dim_date.csv", index=False)
pd.DataFrame(log).to_csv(f"{REPORTS}/data_quality_log.csv", index=False)

# ---------- reconcile with ground truth ----------
truth = json.load(open(f"{REPORTS}/ground_truth.json"))
total, left = len(fact), int(fact["AttritionFlag"].sum())
rate = round(left / total * 100, 2)
print("\nRows after cleaning -> dim_employee:", len(emp), "| fact_employment:", total)
print(f"Total employees : {total} (truth {truth['total_employees']})")
print(f"Attrition count : {left} (truth {truth['attrition_count']})")
print(f"Attrition rate  : {rate}% (truth {truth['attrition_rate_pct']}%)")
ok = total == truth["total_employees"] and left == truth["attrition_count"]
print("RECONCILIATION:", "PASS" if ok else "FAIL - check the cleaning rules")