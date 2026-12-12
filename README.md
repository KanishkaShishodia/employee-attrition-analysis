**Demo video:** https://drive.google.com/file/d/1dGsZY161IB9Vz4obs3HV0Z0i4wm2w4EE/view?usp=drivesdk

# Employee Attrition Analysis

A data analytics project that finds **who leaves a company and why**. It uses a synthetic HR dataset (1,500 employees), cleans it with Python, stores it in a SQLite star schema, and shows the results in a Jupyter notebook, a Streamlit app, an Excel workbook and a Power BI dashboard.

## Problem
Employees leave without warning, which raises hiring and training cost. HR cannot easily see which department, tenure group or salary group has the most attrition. This project answers 5 business questions:
1. What is the overall attrition rate?
2. Which department has the highest attrition?
3. Do employees leave more in the first 2 years?
4. Do employees who work overtime leave more?
5. Do low-salary employees leave more?

## Tools
Python (pandas, numpy, matplotlib), SQLite, Streamlit, Jupyter, Excel (PivotTables), Power BI Desktop (DAX).

## Folder structure
```
attrition_project/
├── 01_generate_data.py      # creates raw CSVs with deliberate data problems (seed 42)
├── 02_clean_data.py         # cleans data, writes data_quality_log.csv
├── 03_load_sql.py           # builds SQLite DB, runs 7 SQL queries
├── 04_analysis_charts.py    # KPIs (kpis.json) and 4 charts
├── app/streamlit_app.py     # interactive dashboard
├── notebooks/Analysis.ipynb # analysis with insights
├── sql/schema.sql, queries.sql
├── data/raw, data/clean, data/attrition.db
├── reports/                 # data_quality_log.csv, kpis.json, charts, sql_results
├── excel/Attrition_Analysis.xlsx
├── powerbi/Attrition_Dashboard.pbix
├── tests/test_pipeline.py
└── docs/                    # problem statement, synopsis, SRS, data dictionary, ER diagram
```

## How to run
Install the libraries once:
```
pip install pandas numpy matplotlib streamlit ipykernel
```
Then run the steps in order from the project folder:
```
python 01_generate_data.py
python 02_clean_data.py
python 03_load_sql.py
python 04_analysis_charts.py
python tests/test_pipeline.py
python -m streamlit run app/streamlit_app.py
```
Open `notebooks/Analysis.ipynb` in VS Code or Jupyter and choose **Run All**. Open `powerbi/Attrition_Dashboard.pbix` in Power BI Desktop.

## Data
Synthetic data made with a fixed seed (42), so every run gives the same files. Tables: `departments`, `dim_employee`, `fact_employment`, `dim_date` (star schema, see `docs/ER_Diagram.png`). The generator adds duplicates, missing values, invalid values and inconsistent text on purpose. See `docs/Data_Dictionary.xlsx`.

## Data cleaning
Every fix is counted in `reports/data_quality_log.csv`. No rows are silently dropped; removed duplicates are saved in `reports/`. After cleaning: 1,500 employees, 230 leavers, which matches the ground truth saved before errors were added.

## Main results
| Question | Result |
|---|---|
| Overall attrition | **15.33%** (230 of 1,500) |
| Highest department | Sales **17.99%**; lowest R&D 13.36% |
| Tenure | 0-2 years **26.87%** vs 10+ years 10.48% |
| Overtime | Yes **20.66%** vs No 13.22% |
| Salary band | Low **26.21%** vs High 11.37% |

**Insights:** the first 2 years, low pay and overtime are the 3 strongest drivers. The 108 employees who left within 2 years are about 47% of all leavers.

## Verification
The same numbers (1,500 / 230 / 15.33%, and the rate for every department) match across Python, SQL, Excel pivot tables and Power BI. `tests/test_pipeline.py` checks the Python and SQL side automatically.

## Assumptions and limits
- Attrition rate = employees who left / total employees x 100.
- Snapshot date is 2026-11-01.
- 8 leavers had an exit date before the hire date. The invalid exit date was blanked (they still count as leavers), so month-wise trends show 222 leavers, not 230.
- The data is synthetic. The patterns show the method, not facts about a real company, and they show association, not cause.

## Dashboards
- **Power BI:** 3 pages (Overview, Department & Tenure with drill-through, Drivers), slicers for department and gender.
- **Streamlit:** sidebar filters (department, gender, overtime), 4 KPI tiles and 3 charts.
