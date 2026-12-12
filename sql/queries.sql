-- queries.sql (SQLite): 7 queries for the 5 business questions
-- Oracle differences are marked with ORACLE: in the comments

-- Q1: Overall attrition rate
SELECT COUNT(*) AS total_employees,
       SUM(AttritionFlag) AS employees_left,
       ROUND(100.0 * SUM(AttritionFlag) / COUNT(*), 2) AS attrition_rate_pct
FROM fact_employment;

-- Q2: Attrition rate by department (JOIN + GROUP BY)
SELECT d.DepartmentName,
       COUNT(*) AS employees,
       SUM(f.AttritionFlag) AS employees_left,
       ROUND(100.0 * SUM(f.AttritionFlag) / COUNT(*), 2) AS attrition_rate_pct
FROM fact_employment f
JOIN departments d ON d.DepartmentID = f.DepartmentID
GROUP BY d.DepartmentName
ORDER BY attrition_rate_pct DESC;

-- Q3: Attrition rate by tenure band (CASE used to sort the bands)
SELECT TenureBand,
       COUNT(*) AS employees,
       SUM(AttritionFlag) AS employees_left,
       ROUND(100.0 * SUM(AttritionFlag) / COUNT(*), 2) AS attrition_rate_pct
FROM fact_employment
GROUP BY TenureBand
ORDER BY CASE TenureBand
           WHEN '0-2 yrs' THEN 1
           WHEN '2-5 yrs' THEN 2
           WHEN '5-10 yrs' THEN 3
           ELSE 4 END;

-- Q4: Attrition rate for overtime vs no overtime
SELECT OverTime,
       COUNT(*) AS employees,
       SUM(AttritionFlag) AS employees_left,
       ROUND(100.0 * SUM(AttritionFlag) / COUNT(*), 2) AS attrition_rate_pct
FROM fact_employment
GROUP BY OverTime
ORDER BY attrition_rate_pct DESC;

-- Q5: Attrition rate by salary band (CASE used to sort the bands)
SELECT SalaryBand,
       COUNT(*) AS employees,
       SUM(AttritionFlag) AS employees_left,
       ROUND(100.0 * SUM(AttritionFlag) / COUNT(*), 2) AS attrition_rate_pct
FROM fact_employment
GROUP BY SalaryBand
ORDER BY CASE SalaryBand WHEN 'Low' THEN 1 WHEN 'Medium' THEN 2 ELSE 3 END;

-- Q6: Employees who left each quarter, with change from previous quarter (LAG window function)
-- ORACLE: no change needed for WITH and LAG. Only the date column names change (Date must be renamed because DATE is reserved)
WITH quarterly AS (
    SELECT dt.Year AS exit_year,
           dt.Quarter AS exit_quarter,
           COUNT(*) AS employees_left
    FROM fact_employment f
    JOIN dim_date dt ON dt.DateID = f.ExitDateID
    GROUP BY dt.Year, dt.Quarter
)
SELECT exit_year,
       exit_quarter,
       employees_left,
       LAG(employees_left) OVER (ORDER BY exit_year, exit_quarter) AS previous_quarter_left,
       employees_left - LAG(employees_left) OVER (ORDER BY exit_year, exit_quarter) AS change_vs_previous
FROM quarterly
ORDER BY exit_year, exit_quarter;

-- Q7: Attrition rate by job satisfaction group (CASE to make groups)
-- ORACLE: GROUP BY cannot use the alias, so repeat the full CASE expression in GROUP BY
SELECT CASE WHEN JobSatisfaction <= 2 THEN 'Low (1-2)' ELSE 'High (3-4)' END AS satisfaction_group,
       COUNT(*) AS employees,
       SUM(AttritionFlag) AS employees_left,
       ROUND(100.0 * SUM(AttritionFlag) / COUNT(*), 2) AS attrition_rate_pct
FROM fact_employment
GROUP BY satisfaction_group
ORDER BY attrition_rate_pct DESC;