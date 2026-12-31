# CarePoint – Healthcare Operations & Patient Journey Intelligence Platform

## Overall Project Report

**Project Name:** CarePoint  
**Project Domain:** Healthcare Data Engineering and Analytics  
**Project Type:** End-to-End Healthcare Data Engineering Platform  
**Repository:** [CarePoint – Healthcare Data Engineering](https://github.com/ayujais45/CarePoint-Healthcare-Data-Engineering)

---

## 1. Executive Summary

CarePoint is an end-to-end healthcare data engineering and analytics platform designed to transform fragmented healthcare operational data into structured, reliable, and actionable information.

Healthcare organizations generate large volumes of data across patient registration, appointments, visits, laboratory investigations, prescriptions, pharmacy dispensing, billing, payments, and admissions. When these datasets are maintained independently, organizations may face challenges involving duplicate patient identities, inconsistent records, incomplete transactions, reconciliation errors, and delayed reporting.

CarePoint addresses these challenges through a modular data engineering architecture that combines data discovery, data cleaning, patient identity resolution, ETL processing, centralized data warehousing, patient journey analysis, data quality validation, business intelligence, and management dashboards.

The platform aims to establish a trusted data foundation that supports operational monitoring, healthcare analytics, and informed management decisions.

## 2. Project Objectives

The major objectives of CarePoint are:

- Analyze and understand multiple healthcare source datasets.
- Identify missing values, duplicates, inconsistencies, and data integrity issues.
- Clean healthcare records and resolve patient identity conflicts.
- Build a centralized MySQL healthcare data warehouse.
- Develop a modular and repeatable Python ETL pipeline.
- Analyze patient journeys across different healthcare services.
- Reconcile laboratory, prescription, pharmacy, billing, and payment records.
- Establish automated data quality checks and trusted publication controls.
- Generate SQL-based business intelligence.
- Develop a management dashboard for healthcare operational insights.
- Demonstrate incident handling, failure recovery, and engineering reliability.

## 3. Overall Project Architecture

The CarePoint architecture follows a modular data processing workflow.

### High-Level Data Flow

```text
             HEALTHCARE SOURCE DATA
                       |
                       v
          MISSION A - SOURCE DISCOVERY
          Profiling and Data Exploration
                       |
                       v
          MISSION B - DATA CLEANING
          Patient Identity Resolution
                       |
                       v
          MISSION D - PYTHON ETL PIPELINE
          Extraction, Transformation, Loading
                       |
                       v
          MISSION C - MYSQL DATA WAREHOUSE
          Centralized Healthcare Data Storage
                       |
                       v
          +-----------------------------+
          |                             |
          v                             v
  MISSION E - PATIENT             MISSION F - DATA
  JOURNEY & RECONCILIATION        QUALITY FRAMEWORK
          |                             |
          +-------------+---------------+
                        |
                        v
              TRUSTED DATA OUTPUTS
                        |
                        v
             MISSION G - SQL BUSINESS
                  INTELLIGENCE
                        |
                        v
             MISSION H - MANAGEMENT
                    DASHBOARD
                        |
                        v
             HEALTHCARE DECISION
                   SUPPORT
```

**Cross-cutting engineering activities:** Incident handling, failure injection, recovery validation, testing, auditability, and engineering extensions support the overall platform.

## 4. Technology Stack

The project uses the following technologies and tools across its engineering workflow:

| Technology | Purpose |
|---|---|
| Python | Data processing, cleaning, and ETL development |
| Pandas | Data manipulation and transformation |
| MySQL | Healthcare data warehouse |
| SQL | Data validation and business intelligence |
| Streamlit | Interactive management dashboard |
| Plotly / Matplotlib / Seaborn | Data visualization |
| Git | Version control |
| GitHub | Source code management and collaboration |
| VS Code | Development environment |

*The final technology list should be aligned with the tools actually used across all integrated missions.*

## 5. Mission-Wise Implementation

### Mission A – Source Profiling and Data Discovery

**Objective:** Understand the structure, quality, and characteristics of the healthcare source datasets.

Major activities:

- Load and inspect the available source files.
- Examine dataset dimensions and column structures.
- Identify data types and missing values.
- Analyze unique values and duplicate records.
- Identify potential primary and foreign key relationships.
- Document source-level data quality observations.

**Expected outcome:** A clear understanding of the source data and its readiness for downstream processing.

### Mission B – Data Cleaning and Patient Identity Resolution

**Objective:** Improve source data reliability and establish consistent patient identities.

Major activities:

- Identify duplicate and inconsistent records.
- Standardize data formats and values.
- Resolve patient identity conflicts.
- Apply patient identity matching and resolution rules.
- Validate record relationships.
- Preserve traceability of corrected records.

**Expected outcome:** Cleaned healthcare datasets with more consistent patient identities and reliable relationships.

### Mission C – MySQL Healthcare Data Warehouse

**Objective:** Develop a centralized relational data warehouse for healthcare operational information.

Major activities:

- Design the healthcare database structure.
- Create the required tables and relationships.
- Define primary and foreign key constraints.
- Load the processed healthcare datasets.
- Validate data integrity and referential relationships.
- Verify successful data loading.

**Expected outcome:** A centralized MySQL database that supports integrated healthcare data storage and analysis.

### Mission D – Modular Python ETL Pipeline

**Objective:** Build a repeatable and maintainable pipeline for healthcare data integration.

Major activities:

- Extract data from the available sources.
- Transform and standardize healthcare records.
- Apply validation and transformation rules.
- Load processed records into the warehouse.
- Organize ETL functionality into reusable modules.
- Support repeatable pipeline execution and monitoring.

**Expected outcome:** A modular ETL workflow that reduces manual processing and supports consistent data integration.

### Mission E – Patient Journey Analysis and Reconciliation

**Objective:** Connect healthcare activities to understand patient journeys and identify transaction-level inconsistencies.

The analysis covers:

- Patient master records.
- Appointments.
- Visits.
- Laboratory orders.
- Prescriptions.
- Pharmacy dispensing.
- Bills.
- Payments.
- Admissions and discharge records.

Major activities:

- Link appointments with patient visits.
- Identify appointments without corresponding visits.
- Identify visits without valid appointments.
- Reconcile laboratory orders with visit records.
- Match prescriptions with pharmacy dispensing records.
- Identify unmatched, partially dispensed, and excess dispensing records.
- Reconcile bills and payments.
- Identify unpaid, partially paid, and overpaid bills.
- Validate admission and discharge chronology.
- Generate patient journey and reconciliation outputs.

**Implementation outputs:**

- Patient journey analysis.
- Laboratory reconciliation.
- Prescription and pharmacy reconciliation.
- Billing and payment reconciliation.
- Patient journey summary and supporting reports.

**Expected outcome:** A connected view of patient service utilization and healthcare transaction consistency.

### Mission F – Data Quality Framework

**Objective:** Establish systematic data quality validation and trusted publication controls.

Major activities:

- Validate primary keys and duplicate records.
- Check foreign key relationships.
- Validate numeric and transaction values.
- Check timestamps and chronological consistency.
- Perform reconciliation checks.
- Identify critical issues and warnings.
- Generate data quality scorecards.
- Quarantine invalid and cascading records.
- Apply remediation procedures.
- Determine whether processed data is approved for trusted publication.

**Implementation outputs:**

- Data quality issue report.
- Batch quality scorecard.
- Mission summary JSON.
- Trusted publication approval report.

**Recorded implementation result for the current Mission F execution:**

| Metric | Result |
|---|---:|
| Total sources | 11 |
| Total records | 46,456 |
| Accepted records | 46,456 |
| Rejected records | 0 |
| Duplicate records | 0 |
| Unresolved records | 0 |
| Critical issues | 0 |
| Warning issues | 2,589 |
| Quality score | 100% |
| Publication status | APPROVED |

*These figures represent the corrected Mission F execution, not the original raw datasets. Warnings remain documented in the quality issue report.*

### Mission G – SQL-Based Business Intelligence

**Objective:** Generate business insights from the integrated healthcare data warehouse.

Planned analytical areas include:

- Patient activity and service utilization.
- Appointment and visit trends.
- Department-level performance.
- Doctor and service utilization.
- Laboratory activity.
- Prescription and pharmacy trends.
- Billing and payment performance.
- Admission and discharge analysis.

**Expected outcome:** SQL-based analytical outputs that support healthcare operational reporting.

*Insert the final implemented query groups and verified results after Mission G integration.*

### Mission H – Management Dashboard

**Objective:** Present healthcare operational insights through an interactive management dashboard.

Planned dashboard areas include:

- Healthcare operational KPIs.
- Patient and appointment trends.
- Department-level insights.
- Clinical service utilization.
- Laboratory and pharmacy analytics.
- Billing and payment monitoring.
- Management-level visual summaries.

**Expected outcome:** An accessible visual interface that helps management understand healthcare operations and identify areas requiring attention.

*Insert the final dashboard screenshots, implemented features, and verified KPIs after Mission H integration.*

## 6. Engineering Extensions and Reliability

In addition to the core missions, the project includes engineering activities intended to demonstrate reliability and operational readiness.

These activities cover:

- Real-world incident scenarios.
- Failure injection and controlled error simulation.
- Recovery and remediation workflows.
- Data validation and integrity checks.
- Evidence collection and testing.
- Additional technical enhancements.

**Expected outcome:** Improved confidence in the platform's ability to identify, handle, and recover from data processing issues.

*Document the final incident scenarios, recovery results, and extension details from the integrated engineering work.*

## 7. Data Quality and Validation Strategy

Data quality is a central component of CarePoint.

The platform considers the following validation dimensions:

| Validation Area | Purpose |
|---|---|
| Completeness | Identify missing required information |
| Uniqueness | Detect duplicate records |
| Referential Integrity | Validate relationships between datasets |
| Accuracy | Identify invalid or inconsistent values |
| Consistency | Standardize formats and business rules |
| Timeliness | Identify late or pending data |
| Reconciliation | Verify related healthcare transactions |
| Chronology | Validate timestamps and event sequences |

The quality framework helps distinguish between critical issues that prevent trusted publication and warnings that should remain visible for monitoring.

## 8. Project Deliverables

The overall project deliverables include:

1. Source profiling and discovery outputs.
2. Cleaned healthcare datasets.
3. Patient identity resolution outputs.
4. MySQL healthcare data warehouse.
5. Modular Python ETL pipeline.
6. Patient journey analysis reports.
7. Laboratory, prescription, pharmacy, billing, and payment reconciliation reports.
8. Data quality issue reports and scorecards.
9. Trusted publication approval outputs.
10. SQL-based business intelligence queries.
11. Interactive management dashboard.
12. Engineering incident and recovery evidence.
13. Testing reports, screenshots, and technical documentation.

## 9. Team Contributions

The project is divided into mission-based responsibilities to support parallel development and collaboration.

| Team Member | Assigned Responsibilities |
|---|---|
| Nivas | Missions A and B |
| Pallavi | Missions C and D |
| Ayushi | Missions E and F |
| Koushik | Missions G and H |
| Navadeep | Mandatory incident cards and engineering extensions |

Each contribution forms part of the overall integrated CarePoint platform.

## 10. Testing and Verification

Testing and verification are performed across the project to validate individual components and the overall data workflow.

The overall verification strategy includes:

- Source data validation.
- Data cleaning verification.
- Patient identity resolution checks.
- Database schema and loading verification.
- ETL execution and output validation.
- Patient journey and reconciliation checks.
- Data quality scorecard verification.
- SQL query result validation.
- Dashboard functionality verification.
- Incident simulation and recovery testing.

Final test cases, execution results, and evidence should be referenced from the individual mission reports and project screenshots.

## 11. Business Value

CarePoint aims to provide the following operational benefits:

- A more consistent view of patient information.
- Reduced data duplication and inconsistency.
- Better visibility into patient service journeys.
- Improved reconciliation across healthcare transactions.
- Centralized access to healthcare operational information.
- Automated data quality monitoring.
- More reliable reporting and analytics.
- Improved visibility for healthcare management.
- Better support for data-driven operational decisions.

## 12. Limitations and Future Enhancements

Potential future enhancements include:

- Real-time healthcare data ingestion.
- Cloud-based deployment.
- Role-based access control.
- Stronger patient data privacy and security controls.
- Advanced patient journey analytics.
- Automated data quality alerts.
- Scalable processing for larger datasets.
- Integration with additional healthcare systems.
- Enhanced monitoring and observability.

Healthcare data privacy, access control, and secure handling should remain important considerations in future deployment.

## 13. Conclusion

CarePoint demonstrates an end-to-end approach to healthcare data engineering by bringing together source discovery, data cleaning, patient identity resolution, ETL processing, centralized data storage, patient journey analysis, reconciliation, data quality management, business intelligence, and dashboard development.

By organizing these activities into modular missions, the project establishes a structured foundation for transforming fragmented healthcare operational data into more reliable and meaningful information.

The platform demonstrates how data engineering practices can improve healthcare data consistency, operational visibility, and management reporting.

---

## 14. Project Repository and References

**GitHub Repository:**  
https://github.com/ayujais45/CarePoint-Healthcare-Data-Engineering

**Project Documentation:**  
`documentation/`

**Mission Evidence:**  
`screenshots/`

**Quality Reports:**  
`reports/`

**Source Code:**  
`src/`

---

**Project:** CarePoint – Healthcare Operations & Patient Journey Intelligence Platform  
**Project Scope:** Missions A–H and Engineering Extensions  
**Report Type:** Consolidated Overall Project Report