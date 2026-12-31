# CarePoint – Healthcare Operations & Patient Journey Intelligence Platform

## Day 10 – Data Engineering Hackathon

### Project Overview

CarePoint is a Healthcare Operations and Patient Journey Intelligence Platform developed for a multi-specialty hospital network. The project aims to integrate operational data from different hospital departments into a centralised, reliable and auditable data warehouse.

The platform integrates patient registration, appointments, visits, laboratory orders, prescriptions, pharmacy dispensing, admissions, billing and payment records. It applies data profiling, cleaning, validation, reconciliation and analytics to provide reliable operational insights.

The project uses synthetic datasets and focuses on healthcare data engineering rather than medical diagnosis or clinical decision support.

## Project Objectives

- Integrate operational datasets from multiple hospital departments.
- Establish a unified patient reference and resolve duplicate identities.
- Build a centralised MySQL healthcare data warehouse.
- Develop modular and repeatable Python ETL pipelines.
- Implement full and incremental data loading.
- Track the patient journey across hospital departments.
- Reconcile prescriptions, pharmacy dispensing, bills and payments.
- Establish automated data quality validation and exception handling.
- Generate SQL-based operational analytics.
- Develop a management dashboard with hospital performance KPIs.
- Ensure traceability, auditability and safe pipeline reruns.

## Technology Stack

- Python 3
- Pandas and NumPy
- MySQL
- SQL
- SQLAlchemy
- Git and GitHub
- Streamlit and Plotly
- Matplotlib and Seaborn
- PyYAML
- Pytest
- Excel

## Team Contributions

| Team Member | Assigned Missions |
|---|---|
| Nivas | Mission A – Source Profiling and Data Discovery; Mission B – Cleaning and Patient Identity Resolution |
| Pallavi | Mission C – MySQL Healthcare Data Warehouse; Mission D – Modular Python ETL Pipeline |
| Ayushi | Mission E – Patient Journey and Reconciliation; Mission F – Data Quality Framework |
| Koushik | Mission G – SQL Business Intelligence; Mission H – Management Dashboard |
| Navadeep | Mandatory Real-World Incident Cards and Engineering Extensions |

## Project Missions

### Mission A – Source Profiling and Data Discovery
Profile source datasets, identify missing values, duplicates, invalid references and data inconsistencies, and prepare source-to-target mappings.

### Mission B – Cleaning and Patient Identity Resolution
Standardise source records, identify possible duplicate patients, create patient cross-reference mappings and maintain quarantine records.

### Mission C – MySQL Healthcare Data Warehouse
Design and implement the relational warehouse with appropriate primary keys, foreign keys, constraints, indexes, an ER diagram and data dictionary.

### Mission D – Modular Python ETL Pipeline
Develop reusable ETL modules with full and incremental loading, logging, exception handling and ETL run-control tracking.

### Mission E – Patient Journey and Reconciliation
Integrate patient journey records and reconcile appointments, visits, laboratory orders, prescriptions, pharmacy dispensing, billing and payments.

### Mission F – Data Quality Framework
Implement critical and warning-level validation rules, batch-level quality scorecards, exception handling and publication controls.

### Mission G – SQL Business Intelligence
Develop SQL queries to generate operational metrics covering appointments, visits, waiting time, laboratory turnaround, pharmacy, billing, payments and admissions.

### Mission H – Management Dashboard
Build a management dashboard or structured report with hospital KPIs, department comparisons, trend charts, data freshness and data quality information.

### Mandatory Engineering Activities

- Real-world incident simulations and recovery.
- Patient identity collision handling.
- Late-arriving laboratory result processing.
- Duplicate payment prevention.
- Prescription mismatch handling.
- Partial ETL failure recovery.
- Billing correction reconciliation.
- Invalid chronology detection.
- Engineering extensions and automated testing.

## Project Structure

```text
CarePoint-Healthcare-Data-Engineering/
│
├── data/
│   ├── raw/
│   ├── processed/
│   └── quarantine/
│
├── src/
│   ├── profiling/
│   ├── cleaning/
│   ├── warehouse/
│   ├── etl/
│   ├── reconciliation/
│   ├── data_quality/
│   ├── analytics/
│   └── dashboard/
│
├── sql/
│   ├── schema/
│   └── queries/
│
├── config/
├── tests/
│   ├── mission_e/
│   └── mission_f/
│
├── reports/
│   ├── mission_e/
│   └── mission_f/
│
├── docs/
├── logs/
├── scripts/
│
├── README.md
├── requirements.txt
└── .gitignore
```

## Installation and Setup

### 1. Clone the Repository

```bash
git clone https://github.com/ayujais45/CarePoint-Healthcare-Data-Engineering.git
cd CarePoint-Healthcare-Data-Engineering
```

### 2. Create a Virtual Environment

```bash
python -m venv venv
```

Activate it on Windows:

```bash
venv\Scripts\activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure MySQL

Ensure MySQL Server is installed and running. Configure the database connection using local environment variables. Do not commit database passwords or credentials.

### 5. Run Project Modules

Individual modules and execution instructions will be documented as the project implementation progresses.

## Data Privacy and Security

- All datasets must contain synthetic information only.
- No real patient records or medical reports must be used.
- Personal identifiers must be tokenised or represented using synthetic values.
- Database credentials and sensitive configuration must not be committed.
- Analytical outputs must minimise sensitive fields.

## Expected Outcome

The final solution will provide an integrated healthcare data engineering workflow that profiles, cleans, validates, loads, reconciles and analyses hospital operational datasets.

The platform aims to deliver reliable management analytics, traceable data quality results, repeatable ETL execution and a complete operational view of the patient journey.

---

**Project:** CarePoint – Healthcare Operations & Patient Journey Intelligence Platform  
**Hackathon:** Day 10 – Healthcare Data Engineering Capstone  
**Repository:** [CarePoint-Healthcare-Data-Engineering](https://github.com/ayujais45/CarePoint-Healthcare-Data-Engineering)