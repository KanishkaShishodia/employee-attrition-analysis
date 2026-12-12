-- schema.sql (SQLite) : Employee Attrition star schema
PRAGMA foreign_keys = ON;

DROP TABLE IF EXISTS fact_employment;
DROP TABLE IF EXISTS dim_employee;
DROP TABLE IF EXISTS departments;
DROP TABLE IF EXISTS dim_date;

CREATE TABLE departments (
    DepartmentID    INTEGER PRIMARY KEY,
    DepartmentName  TEXT NOT NULL UNIQUE,
    Location        TEXT NOT NULL
);

CREATE TABLE dim_employee (
    EmployeeID  INTEGER PRIMARY KEY,
    Gender      TEXT NOT NULL CHECK (Gender IN ('Male', 'Female', 'Unknown')),
    Age         INTEGER NOT NULL CHECK (Age BETWEEN 18 AND 65),
    Education   TEXT NOT NULL CHECK (Education IN ('Diploma', 'Bachelors', 'Masters', 'PhD'))
);

CREATE TABLE dim_date (
    DateID     INTEGER PRIMARY KEY,          -- 20261101
    Date       TEXT NOT NULL,                -- 2026-11-01
    Year       INTEGER NOT NULL,
    Quarter    INTEGER NOT NULL CHECK (Quarter BETWEEN 1 AND 4),
    Month      INTEGER NOT NULL CHECK (Month BETWEEN 1 AND 12),
    MonthName  TEXT NOT NULL
);

CREATE TABLE fact_employment (
    EmployeeID           INTEGER PRIMARY KEY,   -- one row per employee
    DepartmentID         INTEGER NOT NULL,
    HireDate             TEXT NOT NULL,
    ExitDate             TEXT,                  -- NULL for active employees
    HireDateID           INTEGER NOT NULL,      -- link to dim_date
    ExitDateID           INTEGER,               -- link to dim_date (NULL if active)
    TenureYears          REAL NOT NULL CHECK (TenureYears >= 0),
    MonthlySalary        INTEGER NOT NULL CHECK (MonthlySalary > 0),
    OverTime             TEXT NOT NULL CHECK (OverTime IN ('Yes', 'No')),
    JobSatisfaction      INTEGER NOT NULL CHECK (JobSatisfaction BETWEEN 1 AND 4),
    YearsSincePromotion  INTEGER NOT NULL CHECK (YearsSincePromotion >= 0),
    Attrition            TEXT NOT NULL CHECK (Attrition IN ('Yes', 'No')),
    TenureBand           TEXT NOT NULL,
    SalaryBand           TEXT NOT NULL,
    AttritionFlag        INTEGER NOT NULL CHECK (AttritionFlag IN (0, 1)),
    FOREIGN KEY (EmployeeID)   REFERENCES dim_employee (EmployeeID),
    FOREIGN KEY (DepartmentID) REFERENCES departments (DepartmentID),
    FOREIGN KEY (HireDateID)   REFERENCES dim_date (DateID),
    FOREIGN KEY (ExitDateID)   REFERENCES dim_date (DateID)
);

CREATE INDEX idx_fact_dept ON fact_employment (DepartmentID);