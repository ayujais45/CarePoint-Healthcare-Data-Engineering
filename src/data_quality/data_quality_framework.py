
from pathlib import Path
import json
import re
import pandas as pd
from datetime import datetime

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "processed" / "mission_f_corrected"
PROCESSED = ROOT / "data" / "processed"
REPORTS = ROOT / "reports" / "mission_f"
QUARANTINE = ROOT / "data" / "quarantine" / "mission_f"

REPORTS.mkdir(parents=True, exist_ok=True)
QUARANTINE.mkdir(parents=True, exist_ok=True)

FILES = {
    "patient_master": "patient_master.csv",
    "appointments": "appointments.csv",
    "visits": "visits.csv",
    "lab_orders": "lab_orders.csv",
    "prescriptions": "prescriptions.csv",
    "pharmacy_dispensing": "pharmacy_dispensing.csv",
    "bills": "bills.csv",
    "payments": "payments.csv",
    "admissions_discharge": "admissions_discharge.csv",
    "department_master": "department_master.csv",
    "doctor_master": "doctor_master.csv",
}

PK = {
    "patient_master": "patient_id",
    "appointments": "appointment_id",
    "visits": "visit_id",
    "lab_orders": "lab_order_id",
    "prescriptions": "prescription_id",
    "pharmacy_dispensing": "dispense_id",
    "bills": "bill_id",
    "payments": "payment_id",
    "admissions_discharge": "admission_id",
    "department_master": "department_id",
    "doctor_master": "doctor_id",
}

TIMESTAMP_FIELDS = {
    "appointments": ["appointment_datetime"],
    "bills": ["bill_date"],
    "visits": ["checkin_time", "consultation_start", "consultation_end"],
    "lab_orders": ["ordered_at", "sample_collected_at", "result_ready_at"],
    "prescriptions": ["prescribed_at"],
    "pharmacy_dispensing": ["dispensed_at"],
    "payments": ["payment_datetime"],
    "admissions_discharge": ["admitted_at", "discharged_at"],
}


def load_csv(filename):
    return pd.read_csv(RAW / filename, dtype=str).fillna("")


def clean(value):
    return str(value).strip()


def normalize_datetime(value):
    value = clean(value)

    if not value:
        return pd.NaT

    if re.match(r"^\d{4}-\d{2}-\d{2}", value):
        return pd.to_datetime(value, errors="coerce", yearfirst=True)

    return pd.to_datetime(value, errors="coerce", dayfirst=True)


def canonical_datetime(value):
    parsed = normalize_datetime(value)

    if pd.isna(parsed):
        return clean(value)

    return parsed.strftime("%Y-%m-%d %H:%M:%S")


def parse_series(series):
    return series.apply(normalize_datetime)


def normalized_row(row):
    return tuple(clean(v).upper() for v in row.tolist())


def normalize_gender(value):
    value = clean(value).upper()

    if value == "MALE":
        return "M"
    if value == "FEMALE":
        return "F"

    return value


def patient_identity_signature(row):
    dob = normalize_datetime(row.get("dob", ""))
    dob_value = dob.strftime("%Y-%m-%d") if pd.notna(dob) else ""

    return {
        "name_token": clean(row.get("name_token", "")).upper(),
        "dob": dob_value,
        "gender_code": normalize_gender(row.get("gender_code", "")),
    }


def has_patient_identity_conflict(group):
    for column in ["name_token", "dob", "gender_code"]:
        values = set()

        for _, row in group.iterrows():
            value = patient_identity_signature(row)[column]
            if value:
                values.add(value)

        if len(values) > 1:
            return True

    return False


issues = []


def add_issue(source, index, rule, severity, description):
    if source in data and index >= 0:
        df = data[source]
        record_id = clean(df.iloc[index][PK[source]])

        if not record_id:
            record_id = f"ROW_{index + 1}"
    else:
        record_id = ""

    issues.append({
        "source": source,
        "record_id": record_id,
        "row_index": int(index),
        "rule": rule,
        "severity": severity,
        "description": description
    })


print("=" * 65)
print("CAREPOINT - MISSION F: DATA QUALITY FRAMEWORK")
print("=" * 65)

data = {
    name: load_csv(filename)
    for name, filename in FILES.items()
}

# ---------------------------------------------------------
# NORMALIZE TIMESTAMPS AND STATUS VALUES BEFORE COMPARISON
# ---------------------------------------------------------

for source, columns in TIMESTAMP_FIELDS.items():
    for column in columns:
        data[source][column] = data[source][column].apply(
            canonical_datetime
        )

data["bills"]["bill_status"] = (
    data["bills"]["bill_status"].str.strip().str.upper()
)

# ---------------------------------------------------------
# REFERENCE SETS
# ---------------------------------------------------------

patient_ids = set(data["patient_master"]["patient_id"].str.strip()) - {""}
appointment_ids = set(data["appointments"]["appointment_id"].str.strip()) - {""}
visit_ids = set(data["visits"]["visit_id"].str.strip()) - {""}
prescription_ids = set(data["prescriptions"]["prescription_id"].str.strip()) - {""}
bill_ids = set(data["bills"]["bill_id"].str.strip()) - {""}
department_ids = set(data["department_master"]["department_id"].str.strip()) - {""}
doctor_ids = set(data["doctor_master"]["doctor_id"].str.strip()) - {""}

active_departments = set(
    data["department_master"].loc[
        data["department_master"]["active_flag"].str.strip().str.upper() == "Y",
        "department_id"
    ].str.strip()
)

# ---------------------------------------------------------
# 1. PRIMARY KEY AND DUPLICATE VALIDATION
# ---------------------------------------------------------

print("\n[1/6] Primary key and duplicate validation...")

duplicate_extra_rows = 0

for source, df in data.items():
    pk = PK[source]

    for index in df.index:
        if not clean(df.loc[index, pk]):
            add_issue(
                source, index, "NULL_PRIMARY_KEY", "CRITICAL",
                f"Missing {pk}"
            )

    valid = df[df[pk].str.strip() != ""]

    for record_id, group in valid.groupby(pk):
        if len(group) <= 1:
            continue

        indices = list(group.index)
        duplicate_extra_rows += len(indices) - 1

        signatures = {
            normalized_row(df.loc[index])
            for index in indices
        }

        if source == "patient_master":
            if has_patient_identity_conflict(group):
                for index in indices:
                    add_issue(
                        source, index, "PATIENT_ID_COLLISION", "CRITICAL",
                        "Same patient ID contains conflicting stable identity details"
                    )

            elif len(signatures) == 1:
                for index in indices[1:]:
                    add_issue(
                        source, index, "EXACT_DUPLICATE_ROW", "WARNING",
                        "Exact duplicate patient record; retain one copy"
                    )

            else:
                for index in indices:
                    add_issue(
                        source, index, "PATIENT_RECORD_VERSION", "WARNING",
                        "Multiple versions of the same patient record; retain latest"
                    )

        elif source == "bills":
            statuses = {
                clean(df.loc[i, "bill_status"]).upper()
                for i in indices
            }

            if len(signatures) == 1:
                for index in indices[1:]:
                    add_issue(
                        source, index, "EXACT_DUPLICATE_ROW", "WARNING",
                        "Exact duplicate bill row"
                    )

            elif "CORRECTED" in statuses:
                for index in indices:
                    add_issue(
                        source, index, "CORRECTED_BILL_VERSION", "WARNING",
                        "Bill has multiple versions; use corrected version"
                    )

            else:
                for index in indices:
                    add_issue(
                        source, index, "CONFLICTING_BILL_DUPLICATE", "CRITICAL",
                        "Conflicting bill records share the same primary key"
                    )

        elif len(signatures) == 1:
            for index in indices[1:]:
                add_issue(
                    source, index, "EXACT_DUPLICATE_ROW", "WARNING",
                    "Exact duplicate row; retain one copy"
                )

        else:
            for index in indices:
                add_issue(
                    source, index, "CONFLICTING_DUPLICATE_KEY", "CRITICAL",
                    f"Conflicting records share {pk}"
                )

# ---------------------------------------------------------
# 2. FOREIGN KEY VALIDATION
# ---------------------------------------------------------

print("[2/6] Foreign key validation...")

foreign_keys = [
    ("appointments", "patient_id", patient_ids),
    ("appointments", "department_id", department_ids),
    ("appointments", "doctor_id", doctor_ids),
    ("visits", "patient_id", patient_ids),
    ("visits", "appointment_id", appointment_ids),
    ("visits", "department_id", department_ids),
    ("lab_orders", "visit_id", visit_ids),
    ("prescriptions", "visit_id", visit_ids),
    ("pharmacy_dispensing", "prescription_id", prescription_ids),
    ("bills", "visit_id", visit_ids),
    ("payments", "bill_id", bill_ids),
    ("admissions_discharge", "visit_id", visit_ids),
    ("doctor_master", "department_id", department_ids),
]

for source, column, valid_ids in foreign_keys:
    for index, value in data[source][column].items():
        value = clean(value)

        if source == "visits" and column == "appointment_id" and not value:
            continue

        if not value:
            add_issue(
                source, index, "MISSING_FOREIGN_KEY", "WARNING",
                f"Missing {column}"
            )
        elif value not in valid_ids:
            add_issue(
                source, index, "INVALID_FOREIGN_KEY", "CRITICAL",
                f"{column} references unknown ID {value}"
            )

for index, row in data["appointments"].iterrows():
    department = clean(row["department_id"])

    if department in department_ids and department not in active_departments:
        add_issue(
            "appointments", index, "INACTIVE_DEPARTMENT", "WARNING",
            f"Appointment references inactive department {department}"
        )

# Duplicate bookings.
appointments = data["appointments"].copy()

booking_columns = [
    "patient_id", "department_id", "doctor_id", "appointment_datetime"
]

for _, group in appointments.groupby(booking_columns, dropna=False):
    if len(group) > 1:
        seen = set()

        for index, row in group.iterrows():
            appointment_id = clean(row["appointment_id"])

            if appointment_id in seen:
                continue

            if seen:
                add_issue(
                    "appointments", index, "DUPLICATE_BOOKING", "WARNING",
                    "Potential duplicate booking for the same patient and time"
                )

            seen.add(appointment_id)

# ---------------------------------------------------------
# 3. NUMERIC AND TRANSACTION VALIDATION
# ---------------------------------------------------------

print("[3/6] Numeric and transaction validation...")

for index, row in data["payments"].iterrows():
    amount = pd.to_numeric(row["amount"], errors="coerce")

    if pd.isna(amount):
        add_issue(
            "payments", index, "INVALID_PAYMENT_AMOUNT", "CRITICAL",
            "Payment amount is not numeric"
        )
    elif amount < 0:
        add_issue(
            "payments", index, "NEGATIVE_PAYMENT", "CRITICAL",
            "Payment amount cannot be negative"
        )

for index, row in data["prescriptions"].iterrows():
    quantity = pd.to_numeric(row["prescribed_quantity"], errors="coerce")

    if pd.isna(quantity) or quantity <= 0:
        add_issue(
            "prescriptions", index, "INVALID_PRESCRIBED_QUANTITY",
            "CRITICAL", "Prescribed quantity must be greater than zero"
        )

for index, row in data["pharmacy_dispensing"].iterrows():
    quantity = pd.to_numeric(row["dispensed_quantity"], errors="coerce")

    if pd.isna(quantity) or quantity < 0:
        add_issue(
            "pharmacy_dispensing", index, "INVALID_DISPENSED_QUANTITY",
            "CRITICAL",
            "Dispensed quantity must be a valid non-negative number"
        )

for index, row in data["bills"].iterrows():
    fields = [
        "consultation_charge", "lab_charge",
        "pharmacy_charge", "discount", "net_amount"
    ]

    values = {
        field: pd.to_numeric(row[field], errors="coerce")
        for field in fields
    }

    if any(pd.isna(value) for value in values.values()):
        add_issue(
            "bills", index, "INVALID_BILL_AMOUNT", "CRITICAL",
            "Bill contains a missing or non-numeric amount"
        )
        continue

    expected = (
        values["consultation_charge"]
        + values["lab_charge"]
        + values["pharmacy_charge"]
        - values["discount"]
    )

    if abs(expected - values["net_amount"]) > 0.01:
        add_issue(
            "bills", index, "BILL_AMOUNT_MISMATCH", "CRITICAL",
            f"Expected net amount {expected:.2f}, found {values['net_amount']:.2f}"
        )

prescription_map = (
    data["prescriptions"].drop_duplicates("prescription_id")
    .set_index("prescription_id")["medicine_code"].to_dict()
)

for index, row in data["pharmacy_dispensing"].iterrows():
    prescription_id = clean(row["prescription_id"])

    if prescription_id in prescription_map:
        expected_code = clean(prescription_map[prescription_id])
        actual_code = clean(row["medicine_code"])

        if expected_code and actual_code and expected_code != actual_code:
            add_issue(
                "pharmacy_dispensing", index, "MEDICINE_CODE_MISMATCH",
                "WARNING",
                "Dispensed medicine code differs from prescription"
            )

# ---------------------------------------------------------
# 4. TIMESTAMP AND CHRONOLOGY VALIDATION
# ---------------------------------------------------------

print("[4/6] Timestamp and chronology validation...")

parsed = {}

for source, columns in TIMESTAMP_FIELDS.items():
    parsed[source] = {}

    for column in columns:
        parsed[source][column] = parse_series(data[source][column])

        for index, value in data[source][column].items():
            if clean(value) and pd.isna(parsed[source][column].loc[index]):
                add_issue(
                    source, index, "INVALID_TIMESTAMP", "CRITICAL",
                    f"Invalid timestamp in {column}"
                )

for index in data["visits"].index:
    start = parsed["visits"]["consultation_start"].loc[index]
    end = parsed["visits"]["consultation_end"].loc[index]
    checkin = parsed["visits"]["checkin_time"].loc[index]

    if pd.notna(start) and pd.notna(end) and end < start:
        add_issue(
            "visits", index, "IMPOSSIBLE_CONSULTATION_CHRONOLOGY",
            "CRITICAL",
            "Consultation end is earlier than consultation start"
        )

    if pd.notna(checkin) and pd.notna(start) and start < checkin:
        add_issue(
            "visits", index, "INVALID_CHECKIN_CHRONOLOGY",
            "CRITICAL",
            "Consultation starts before patient check-in"
        )

for index in data["lab_orders"].index:
    ordered = parsed["lab_orders"]["ordered_at"].loc[index]
    sample = parsed["lab_orders"]["sample_collected_at"].loc[index]
    result = parsed["lab_orders"]["result_ready_at"].loc[index]
    status = clean(data["lab_orders"].loc[index, "lab_status"]).upper()

    if pd.notna(ordered) and pd.notna(sample) and sample < ordered:
        add_issue(
            "lab_orders", index, "INVALID_SAMPLE_CHRONOLOGY",
            "CRITICAL", "Sample collection is earlier than lab order"
        )

    if pd.notna(sample) and pd.notna(result) and result < sample:
        add_issue(
            "lab_orders", index, "IMPOSSIBLE_LAB_CHRONOLOGY",
            "CRITICAL", "Lab result is earlier than sample collection"
        )

    if status in ["COMPLETED", "RESULT_READY"] and pd.isna(result):
        add_issue(
            "lab_orders", index, "MISSING_COMPLETED_LAB_RESULT",
            "WARNING", "Completed lab order has no result-ready timestamp"
        )

    if pd.notna(sample) and pd.notna(result):
        hours = (result - sample).total_seconds() / 3600

        if hours > 24:
            add_issue(
                "lab_orders", index, "LATE_LAB_RESULT", "WARNING",
                f"Lab turnaround exceeded 24 hours ({hours:.1f} hours)"
            )

    if status == "PENDING" and pd.isna(result):
        add_issue(
            "lab_orders", index, "PENDING_LAB_RESULT", "WARNING",
            "Lab result is pending"
        )

for index in data["admissions_discharge"].index:
    admitted = parsed["admissions_discharge"]["admitted_at"].loc[index]
    discharged = parsed["admissions_discharge"]["discharged_at"].loc[index]

    if pd.isna(discharged):
        add_issue(
            "admissions_discharge", index, "MISSING_DISCHARGE_TIME",
            "WARNING", "Discharge timestamp is missing"
        )
    elif pd.notna(admitted) and discharged < admitted:
        add_issue(
            "admissions_discharge", index,
            "IMPOSSIBLE_ADMISSION_CHRONOLOGY", "CRITICAL",
            "Discharge is earlier than admission"
        )

for index, row in data["patient_master"].iterrows():
    missing = [
        column for column in ["city", "phone_token", "dob"]
        if not clean(row[column])
    ]

    if missing:
        add_issue(
            "patient_master", index,
            "MISSING_OPTIONAL_PATIENT_ATTRIBUTES", "WARNING",
            "Missing optional attributes: " + ", ".join(missing)
        )

# ---------------------------------------------------------
# 5. RECONCILIATION VALIDATION
# ---------------------------------------------------------

print("[5/6] Reconciliation validation...")

journey_path = PROCESSED / "patient_journey_corrected" / "patient_journey.csv"
prescription_path = (
    PROCESSED / "patient_journey_corrected" /
    "prescription_dispensing_reconciliation.csv"
)
bill_path = (
    PROCESSED / "patient_journey_corrected" /
    "bill_payment_reconciliation.csv"
)

if journey_path.exists():
    journey = pd.read_csv(journey_path, dtype=str).fillna("")

    for _, row in journey.iterrows():
        if row.get("patient_reference_status") == "MISSING_OR_CONFLICTED_PATIENT":
            add_issue(
                "patient_journey_corrected", -1,
                "UNRESOLVED_PATIENT_REFERENCE", "WARNING",
                "Visit patient is unresolved or conflicted"
            )
            issues[-1]["record_id"] = clean(row.get("visit_id", ""))

if prescription_path.exists():
    prescription_recon = pd.read_csv(
        prescription_path, dtype=str
    ).fillna("")

    for _, row in prescription_recon.iterrows():
        status = clean(row.get("dispensing_status", "")).upper()

        if status == "UNMATCHED":
            add_issue(
                "prescription_reconciliation", -1,
                "PRESCRIPTION_WITHOUT_DISPENSING", "WARNING",
                "Prescription has no successful dispensing"
            )
            issues[-1]["record_id"] = clean(row.get("prescription_id", ""))

        elif status in ["PARTIALLY_DISPENSED", "EXCESS_DISPENSED"]:
            add_issue(
                "prescription_reconciliation", -1,
                "DISPENSING_QUANTITY_MISMATCH", "WARNING",
                f"Dispensing status: {status}"
            )
            issues[-1]["record_id"] = clean(row.get("prescription_id", ""))

if bill_path.exists():
    bill_recon = pd.read_csv(bill_path, dtype=str).fillna("")

    for _, row in bill_recon.iterrows():
        status = clean(row.get("payment_status", "")).upper()

        if status in ["UNPAID", "PARTIALLY_PAID", "OVERPAID"]:
            add_issue(
                "bill_reconciliation", -1,
                "BILL_PAYMENT_MISMATCH", "WARNING",
                f"Bill payment status: {status}"
            )
            issues[-1]["record_id"] = clean(row.get("bill_id", ""))

# ---------------------------------------------------------
# 6. SCORECARD, QUARANTINE AND PUBLICATION GATE
# ---------------------------------------------------------

print("[6/6] Generating quality scorecard and publication gate...")

issues_df = pd.DataFrame(issues)

issue_columns = [
    "source", "record_id", "row_index",
    "rule", "severity", "description"
]

if issues_df.empty:
    issues_df = pd.DataFrame(columns=issue_columns)

summary_rows = []
all_critical_rows = set()

for source, df in data.items():
    source_issues = issues_df[issues_df["source"] == source]

    critical = source_issues[
        source_issues["severity"] == "CRITICAL"
    ]

    warning = source_issues[
        source_issues["severity"] == "WARNING"
    ]

    critical_rows = set(
        critical.loc[
            critical["row_index"].between(0, len(df) - 1),
            "row_index"
        ].astype(int)
    )

    all_critical_rows.update(
        (source, index) for index in critical_rows
    )

    rejected = len(critical_rows)
    accepted = len(df) - rejected

    duplicate_count = int(
        source_issues["rule"].isin([
            "EXACT_DUPLICATE_ROW",
            "PATIENT_RECORD_VERSION",
            "CORRECTED_BILL_VERSION",
        ]).sum()
    )

    unresolved_count = int(
        source_issues["rule"].isin([
            "INVALID_FOREIGN_KEY",
            "UNRESOLVED_PATIENT_REFERENCE",
        ]).sum()
    )

    summary_rows.append({
        "source": source,
        "total_records": len(df),
        "accepted_records": accepted,
        "rejected_records": rejected,
        "duplicate_records": duplicate_count,
        "unresolved_records": unresolved_count,
        "warning_records": warning["record_id"].nunique(),
        "critical_issues": len(critical),
    })

scorecard = pd.DataFrame(summary_rows)

total_records = int(scorecard["total_records"].sum())
accepted_records = int(scorecard["accepted_records"].sum())
rejected_records = int(scorecard["rejected_records"].sum())

critical_count = int(
    issues_df["severity"].eq("CRITICAL").sum()
)
warning_count = int(
    issues_df["severity"].eq("WARNING").sum()
)

quality_score = (
    round(accepted_records / total_records * 100, 2)
    if total_records else 0
)

publication_blocked = critical_count > 0

issues_df.to_csv(REPORTS / "data_quality_issues.csv", index=False)
scorecard.to_csv(REPORTS / "batch_quality_scorecard.csv", index=False)

for old_file in QUARANTINE.glob("*.csv"):
    old_file.unlink()

for source, df in data.items():
    rejected_indices = [
        index
        for item_source, index in all_critical_rows
        if item_source == source
    ]

    if rejected_indices:
        df.loc[sorted(set(rejected_indices))].to_csv(
            QUARANTINE / f"{source}_critical_records.csv",
            index=False
        )

approval_file = REPORTS / "trusted_publication_approval.json"

if approval_file.exists():
    approval_file.unlink()

publication_status = (
    "BLOCKED_CRITICAL_QUALITY_FAILURE"
    if publication_blocked else "APPROVED"
)

summary = {
    "project": "CarePoint",
    "mission": "Mission F - Data Quality Framework",
    "execution_time": datetime.now().isoformat(timespec="seconds"),
    "total_sources": len(data),
    "total_records": total_records,
    "accepted_records": accepted_records,
    "rejected_records": rejected_records,
    "duplicate_records": int(scorecard["duplicate_records"].sum()),
    "unresolved_records": int(scorecard["unresolved_records"].sum()),
    "critical_issues": critical_count,
    "warning_issues": warning_count,
    "quality_score_percent": quality_score,
    "publication_status": publication_status,
    "trusted_publication_allowed": not publication_blocked,
}

if not publication_blocked:
    with open(approval_file, "w", encoding="utf-8") as f:
        json.dump({
            "publication_status": "APPROVED",
            "trusted_publication_allowed": True,
            "approved_at": datetime.now().isoformat(timespec="seconds")
        }, f, indent=4)

with open(REPORTS / "mission_f_summary.json", "w", encoding="utf-8") as f:
    json.dump(summary, f, indent=4)

print("\n" + "=" * 65)
print("MISSION F DATA QUALITY SUMMARY")
print("=" * 65)
print(json.dumps(summary, indent=4))

print("\nBATCH SCORECARD")
print(scorecard.to_string(index=False))

print("\nCRITICAL ISSUES BY RULE")
if critical_count:
    print(
        issues_df[issues_df["severity"] == "CRITICAL"]
        .groupby("rule").size().sort_values(ascending=False).to_string()
    )
else:
    print("No critical issues.")

print("\nWARNING ISSUES BY RULE")
if warning_count:
    print(
        issues_df[issues_df["severity"] == "WARNING"]
        .groupby("rule").size().sort_values(ascending=False).to_string()
    )
else:
    print("No warnings.")

print("\nPublication status:", publication_status)
print(
    "Trusted publication approval:",
    approval_file if not publication_blocked else "NOT GENERATED"
)
print("Issues report:", REPORTS / "data_quality_issues.csv")
print("Scorecard:", REPORTS / "batch_quality_scorecard.csv")
print("Quarantine:", QUARANTINE)
print("\nMISSION F EXECUTION COMPLETED")

