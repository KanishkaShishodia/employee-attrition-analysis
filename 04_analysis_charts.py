# 04_analysis_charts.py
# Computes KPIs from cleaned data -> reports/kpis.json, and saves 4 charts as PNG in reports/charts.
import os, json
import pandas as pd
import matplotlib
matplotlib.use("Agg")                     # save files without opening windows
import matplotlib.pyplot as plt

CLEAN, REPORTS = "data/clean", "reports"
CHARTS = f"{REPORTS}/charts"
os.makedirs(CHARTS, exist_ok=True)

fact = pd.read_csv(f"{CLEAN}/fact_employment.csv")
dept = pd.read_csv(f"{CLEAN}/departments.csv")
df = fact.merge(dept, on="DepartmentID")

# ---------- KPIs ----------
# Assumption: attrition rate = employees who left / total employees * 100 (all employees ever in the dataset).
def rate(s):
    return round(float(s.mean() * 100), 2)

by_dept = df.groupby("DepartmentName")["AttritionFlag"].apply(rate)
by_tenure = df.groupby("TenureBand")["AttritionFlag"].apply(rate)
by_salary = df.groupby("SalaryBand")["AttritionFlag"].apply(rate)
by_ot = df.groupby("OverTime")["AttritionFlag"].apply(rate)

kpis = {
    "total_employees": int(len(df)),
    "employees_left": int(df["AttritionFlag"].sum()),
    "attrition_rate_pct": rate(df["AttritionFlag"]),
    "avg_tenure_years": round(float(df["TenureYears"].mean()), 2),
    "avg_monthly_salary_inr": round(float(df["MonthlySalary"].mean()), 0),
    "avg_salary_leavers_inr": round(float(df.loc[df.AttritionFlag == 1, "MonthlySalary"].mean()), 0),
    "avg_salary_stayers_inr": round(float(df.loc[df.AttritionFlag == 0, "MonthlySalary"].mean()), 0),
    "highest_attrition_department": by_dept.idxmax(),
    "attrition_rate_by_department_pct": by_dept.to_dict(),
    "attrition_rate_by_tenure_band_pct": by_tenure.to_dict(),
    "attrition_rate_by_salary_band_pct": by_salary.to_dict(),
    "attrition_rate_by_overtime_pct": by_ot.to_dict(),
}
with open(f"{REPORTS}/kpis.json", "w") as f:
    json.dump(kpis, f, indent=2)
print(json.dumps(kpis, indent=2))

def save(fig, name):
    fig.tight_layout()
    fig.savefig(f"{CHARTS}/{name}", dpi=150)
    plt.close(fig)

# ---------- Chart 1: monthly trend of employees leaving ----------
# Assumption: only leavers with a valid ExitDate are counted (8 leavers had an invalid ExitDate that was blanked in cleaning).
exits = pd.to_datetime(df["ExitDate"]).dropna().dt.to_period("M")
monthly = exits.value_counts().sort_index()
monthly = monthly.reindex(pd.period_range(monthly.index.min(), monthly.index.max(), freq="M"), fill_value=0)
fig, ax = plt.subplots(figsize=(10, 4.5))
ax.plot(monthly.index.astype(str), monthly.values, marker="o", color="#1f77b4")
ax.set_title("Employees Leaving per Month")
ax.set_xlabel("Month")
ax.set_ylabel("Number of employees who left")
ax.set_xticks(range(0, len(monthly), 3))
ax.set_xticklabels(monthly.index.astype(str)[::3], rotation=45)
ax.grid(alpha=0.3)
save(fig, "1_monthly_trend.png")

# ---------- Chart 2: attrition rate by department (the 'region' chart) ----------
d = by_dept.sort_values(ascending=False)
fig, ax = plt.subplots(figsize=(8, 4.5))
bars = ax.bar(d.index, d.values, color="#2ca02c")
ax.bar_label(bars, fmt="%.2f%%")
ax.axhline(kpis["attrition_rate_pct"], color="red", linestyle="--", label=f"Overall {kpis['attrition_rate_pct']}%")
ax.set_title("Attrition Rate by Department")
ax.set_xlabel("Department")
ax.set_ylabel("Attrition rate (%)")
ax.legend()
save(fig, "2_by_department.png")

# ---------- Chart 3: attrition rate by tenure band (the 'category' chart) ----------
order = ["0-2 yrs", "2-5 yrs", "5-10 yrs", "10+ yrs"]
t = by_tenure.reindex(order)
fig, ax = plt.subplots(figsize=(8, 4.5))
bars = ax.bar(t.index, t.values, color="#ff7f0e")
ax.bar_label(bars, fmt="%.2f%%")
ax.set_title("Attrition Rate by Tenure Band")
ax.set_xlabel("Tenure band")
ax.set_ylabel("Attrition rate (%)")
save(fig, "3_by_tenure_band.png")

# ---------- Chart 4: problem area = low salary + overtime ----------
pivot = df.pivot_table(index="SalaryBand", columns="OverTime", values="AttritionFlag", aggfunc="mean") * 100
pivot = pivot.reindex(["Low", "Medium", "High"])
fig, ax = plt.subplots(figsize=(8, 4.5))
pivot.plot(kind="bar", ax=ax, color={"No": "#7f7f7f", "Yes": "#d62728"}, rot=0)
for c in ax.containers:
    ax.bar_label(c, fmt="%.1f%%")
ax.set_title("Problem Area: Attrition Rate by Salary Band and Overtime")
ax.set_xlabel("Salary band")
ax.set_ylabel("Attrition rate (%)")
ax.legend(title="Overtime")
save(fig, "4_problem_area_salary_overtime.png")

print("\nSaved reports/kpis.json and 4 charts in reports/charts/")