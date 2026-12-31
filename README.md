# CarePoint – Healthcare Operations & Patient Journey Intelligence Platform

**Day 10 | Healthcare Data Engineering Capstone**

CarePoint is a healthcare operations data engineering project focused on integrating hospital datasets, analysing patient journeys, reconciling operational transactions, and validating data quality before trusted publication.

The project uses synthetic healthcare data and focuses on data engineering and operational analytics. It is not intended for medical diagnosis or clinical decision-making.

## Project Objectives

- Integrate operational data from multiple hospital departments.
- Profile and validate healthcare source datasets.
- Resolve duplicate patient identities and conflicting records.
- Build integrated patient journey records.
- Reconcile laboratory, prescription, dispensing, billing, and payment data.
- Implement automated data quality validation.
- Quarantine invalid records and maintain audit evidence.
- Generate batch-level quality scorecards.
- Control trusted data publication using critical quality rules.
- Support collaborative development of a broader healthcare data platform.

## Technology Stack

- Python 3
- Pandas and NumPy
- MySQL and SQL
- SQLAlchemy and MySQL Connector
- Matplotlib and Seaborn
- Streamlit and Plotly
- PyYAML
- Pytest
- OpenPyXL
- Git and GitHub

## Source Datasets

The project includes 11 synthetic source datasets:

| Dataset | Description |
|---|---|
| `patient_master.csv` | Patient registration and identity records |
| `appointments.csv` | Appointment bookings |
| `visits.csv` | Hospital visits |
| `lab_orders.csv` | Laboratory orders and results |
| `prescriptions.csv` | Prescribed medicines |
| `pharmacy_dispensing.csv` | Pharmacy dispensing transactions |
| `bills.csv` | Billing records |
| `payments.csv` | Payment transactions |
| `admissions_discharge.csv` | Inpatient admission and discharge |
| `department_master.csv` | Department reference data |
| `doctor_master.csv` | Doctor reference data |

Additional files in `data/incremental/` and `data/answer_key/` support incremental processing and data quality exercises.

## Team Mission Allocation

| Team member | Assigned responsibilities |
|---|---|
| Chalamsetty Nivas Krishna | Mission A – Source Profiling and Data Discovery; Mission B – Cleaning and Patient Identity Resolution |
| Jangam Pallavi | Mission C – MySQL Healthcare Data Warehouse; Mission D – Modular Python ETL Pipeline |
| Ayushi Jaiswal | Mission E – Patient Journey and Reconciliation; Mission F – Data Quality Framework |
| Yerraguntla Koushik | Mission G – SQL Business Intelligence; Mission H – Management Dashboard |
| Duttala Navadeep Reddy | Mandatory Real-World Incident Cards and Engineering Extensions |

## Mission E – Patient Journey and Reconciliation

**Implementation:** `src/patient_journey/`

The patient journey analysis integrates:

- Patient registration
- Appointments and visits
- Laboratory orders
- Prescriptions and pharmacy dispensing
- Bills and payments
- Admissions and discharge

The analysis produces:

- Patient identity and duplicate audits
- Appointment and visit exception reports
- Laboratory reconciliation
- Laboratory turnaround metrics
- Prescription-to-dispensing reconciliation
- Bill-to-payment reconciliation
- Appointment waiting metrics
- Consultation duration metrics
- Admission chronology reports

### Verified Mission E Results

| Metric | Result |
|---|---:|
| Patients | 5,185 |
| Appointments | 8,244 |
| Visits | 6,587 |
| Laboratory orders | 4,860 |
| Prescriptions | 5,302 |
| Pharmacy dispensing records | 4,916 |
| Bills | 5,365 |
| Payments | 5,064 |
| Admissions | 860 |
| Appointments without visits | 2,006 |
| Visits without valid appointments | 349 |
| Laboratory orders without valid visits | 50 |
| Unmatched prescriptions | 386 |
| Unmatched dispensing records | 0 |
| Orphan payments | 0 |
| Admission chronology/reference issues | 109 |

The remaining exceptions are retained in the reconciliation outputs for investigation and audit.

## Mission F – Data Quality Framework

**Implementation:** `src/data_quality/`

The framework implements validation for:

- Primary key uniqueness
- Foreign key integrity
- Duplicate records
- Numeric and financial constraints
- Timestamp validity and chronology
- Patient identity consistency
- Billing and payment reconciliation
- Prescription and dispensing consistency
- Missing optional patient attributes
- Late and pending laboratory results

The framework also provides:

- Critical record remediation
- Cascading foreign-key quarantine
- Data quality issue reports
- Batch quality scorecards
- Trusted publication approval or blocking

### Verified Mission F Results

| Metric | Result |
|---|---:|
| Sources evaluated | 11 |
| Records evaluated | 46,456 |
| Accepted records | 46,456 |
| Rejected records in final corrected batch | 0 |
| Duplicate records in final corrected batch | 0 |
| Unresolved records | 0 |
| Critical issues | 0 |
| Warning issues | 2,589 |
| Quality score | 100% |
| Publication status | APPROVED |

The 100% score applies to the final corrected batch. It does not mean the original source data contained no errors. Original critical records were handled through remediation and quarantine, while remaining warnings are documented for audit.

## Repository Structure

```text
CarePoint-Healthcare-Data-Engineering/
│
├── data/
│   ├── raw/                  # Original source datasets
│   ├── incremental/          # Incremental input datasets
│   ├── answer_key/           # Validation reference datasets
│   ├── processed/            # Generated; excluded from Git
│   └── quarantine/           # Generated; excluded from Git
│
├── src/
│   ├── patient_journey/
│   │   ├── patient_journey_analysis.py
│   │   ├── patient_journey_analysis_backup.py
│   │   └── patient_journey_analysis_corrected.py
│   │
│   └── data_quality/
│       ├── data_quality_framework.py
│       ├── remediate_critical_records.py
│       └── quarantine_cascading_records.py
│
├── reports/
│   └── mission_f/
│       ├── batch_quality_scorecard.csv
│       ├── data_quality_issues.csv
│       ├── mission_f_summary.json
│       └── trusted_publication_approval.json
│
├── screenshots/
│   ├── Mission E/
│   └── Mission F/
│
├── generate_data.py
├── requirements.txt
├── .gitignore
└── README.md
```

Generated processed data and quarantine records are excluded from Git. They are created locally during the processing and remediation workflow.

## Installation

### Prerequisites

- Python 3
- Git
- Windows PowerShell or another terminal

### Clone the repository

```bash
git clone https://github.com/ayujais45/CarePoint-Healthcare-Data-Engineering.git
cd CarePoint-Healthcare-Data-Engineering
```

### Create a virtual environment

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

### Install dependencies

```powershell
pip install -r requirements.txt
```

## Mission E and F Execution Workflow

The final corrected scripts use generated input folders under `data/processed/`. These generated folders are intentionally excluded from Git.

The workflow below describes the processing sequence used during the project.

### 1. Prepare corrected source datasets

The initial Mission F validation report is used by the remediation script to identify critical records.

```powershell
python src/data_quality/remediate_critical_records.py
```

This creates corrected source copies under:

`data/processed/mission_f_corrected/`

Rejected records are saved under:

`data/quarantine/mission_f/remediation/`

### 2. Perform cascading foreign-key quarantine

```powershell
python src/data_quality/quarantine_cascading_records.py
```

This step removes dependent records whose references became invalid following parent-record quarantine.

The framework and quarantine process were iterated until no critical foreign-key issues remained.

### 3. Run corrected patient journey analysis

```powershell
python src/patient_journey/patient_journey_analysis_corrected.py
```

Input:

`data/processed/mission_f_corrected/`

Output:

`data/processed/patient_journey_corrected/`

### 4. Run final data quality validation

```powershell
python src/data_quality/data_quality_framework.py
```

The framework evaluates the corrected source datasets and the corrected Mission E reconciliation outputs.

### 5. Review final reports

Reports are generated under:

`reports/mission_f/`

Important files:

- `mission_f_summary.json`
- `data_quality_issues.csv`
- `batch_quality_scorecard.csv`
- `trusted_publication_approval.json`

**Execution note:** The remediation workflow uses an initial critical-issue report. Do not rerun remediation using the final approved report as its input. The final corrected dataset and approval report represent the completed processing state.

## Evidence and Screenshots

Execution evidence is maintained in:

- `screenshots/Mission E/`
- `screenshots/Mission F/`

The screenshots cover corrected patient journey execution, reconciliation outputs, final quality approval, trusted publication approval, and the quality scorecard.

## Data Privacy and Security

- All datasets contain synthetic information.
- No real patient records or medical reports are used.
- Database credentials must not be committed.
- Environment files and generated temporary files are excluded through `.gitignore`.
- Quarantined records are maintained for traceability.
- Analytical outputs are intended for operational data engineering.

## Project Outcome

The completed Mission E and Mission F implementation demonstrates patient journey integration, operational reconciliation, critical and warning-level data quality validation, quarantine-based remediation, batch scorecards, and trusted publication control.

The broader CarePoint capstone also includes assigned warehouse, ETL, SQL analytics, dashboard, and engineering extension responsibilities across the team.

---

