# app/streamlit_app.py
# Interactive dashboard: reads cleaned data, sidebar filters update the 4 KPI tiles and 3 charts.
import os
import pandas as pd
import streamlit as st
import matplotlib.pyplot as plt

st.set_page_config(page_title="Employee Attrition Dashboard", layout="wide")

CLEAN = os.path.join(os.path.dirname(__file__), "..", "data", "clean")

@st.cache_data
def load():
    fact = pd.read_csv(os.path.join(CLEAN, "fact_employment.csv"))
    dept = pd.read_csv(os.path.join(CLEAN, "departments.csv"))
    emp = pd.read_csv(os.path.join(CLEAN, "dim_employee.csv"))
    return fact.merge(dept, on="DepartmentID").merge(emp, on="EmployeeID")

df = load()

# Assumption: attrition rate = employees who left / total employees x 100 (for the filtered rows).
st.title("Employee Attrition Dashboard")

# ---------- sidebar filters ----------
st.sidebar.header("Filters")
depts = st.sidebar.multiselect("Department", sorted(df["DepartmentName"].unique()),
                               default=sorted(df["DepartmentName"].unique()))
genders = st.sidebar.multiselect("Gender", sorted(df["Gender"].unique()),
                                 default=sorted(df["Gender"].unique()))
overtime = st.sidebar.multiselect("Overtime", ["Yes", "No"], default=["Yes", "No"])

f = df[df["DepartmentName"].isin(depts) & df["Gender"].isin(genders) & df["OverTime"].isin(overtime)]

if f.empty:
    st.warning("No employees match these filters. Please select at least one value in each filter.")
    st.stop()

# ---------- 4 KPI tiles ----------
total = len(f)
left = int(f["AttritionFlag"].sum())
rate = left / total * 100
c1, c2, c3, c4 = st.columns(4)
c1.metric("Total employees", f"{total:,}")
c2.metric("Employees left", f"{left:,}")
c3.metric("Attrition rate", f"{rate:.2f}%")
c4.metric("Average monthly salary (INR)", f"{f['MonthlySalary'].mean():,.0f}")

st.divider()

def rate_by(col, order=None):
    s = f.groupby(col)["AttritionFlag"].mean().mul(100).round(2)
    if order:
        s = s.reindex([o for o in order if o in s.index])
    return s

def bar(series, title, xlabel, color):
    fig, ax = plt.subplots(figsize=(6, 3.8))
    bars = ax.bar(series.index.astype(str), series.values, color=color)
    ax.bar_label(bars, fmt="%.2f%%")
    ax.axhline(rate, color="red", linestyle="--", label=f"Selected overall {rate:.2f}%")
    ax.set_title(title)
    ax.set_xlabel(xlabel)
    ax.set_ylabel("Attrition rate (%)")
    ax.legend()
    fig.tight_layout()
    return fig

# ---------- 3 charts ----------
left_col, mid_col, right_col = st.columns(3)
with left_col:
    st.pyplot(bar(rate_by("DepartmentName").sort_values(ascending=False),
                  "Attrition Rate by Department", "Department", "#2ca02c"))
with mid_col:
    st.pyplot(bar(rate_by("TenureBand", ["0-2 yrs", "2-5 yrs", "5-10 yrs", "10+ yrs"]),
                  "Attrition Rate by Tenure Band", "Tenure band", "#ff7f0e"))
with right_col:
    st.pyplot(bar(rate_by("SalaryBand", ["Low", "Medium", "High"]),
                  "Attrition Rate by Salary Band", "Salary band", "#1f77b4"))

st.caption("Data source: synthetic HR dataset (Python script, fixed seed 42), cleaned files in data/clean "
           "(fact_employment, departments, dim_employee). Snapshot date: 2026-11-01.")