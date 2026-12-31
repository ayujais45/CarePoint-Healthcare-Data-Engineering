
from pathlib import Path
import json
import pandas as pd
import numpy as np


# ============================================================
# CAREPOINT - MISSION E
# PATIENT JOURNEY AND RECONCILIATION ANALYSIS
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]
RAW_DATA_DIR = PROJECT_ROOT / "data" / "raw"
OUTPUT_DIR = PROJECT_ROOT / "data" / "processed" / "patient_journey"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# ============================================================
# 1. LOAD SOURCE DATA
# ============================================================

def load_source_data():
    source_files = {
        "patients": "patient_master.csv",
        "appointments": "appointments.csv",
        "visits": "visits.csv",
        "labs": "lab_orders.csv",
        "prescriptions": "prescriptions.csv",
        "dispensing": "pharmacy_dispensing.csv",
        "bills": "bills.csv",
        "payments": "payments.csv",
        "admissions": "admissions_discharge.csv",
    }

    data = {}

    print("\nLOADING SOURCE DATA")
    print("-" * 65)

    for name, filename in source_files.items():
        path = RAW_DATA_DIR / filename

        if not path.exists():
            raise FileNotFoundError(f"Source file not found: {path}")

        data[name] = pd.read_csv(path, dtype=str)
        print(f"{name:<18} {len(data[name]):>8,} records")

    print("-" * 65)
    print(f"Datasets loaded: {len(data)}")

    return data


# ============================================================
# 2. NORMALIZE STATUSES, TIMESTAMPS AND NUMERIC VALUES
# ============================================================

def normalize_statuses(data):
    status_columns = {
        "appointments": ["status"],
        "visits": ["visit_status"],
        "labs": ["lab_status"],
        "prescriptions": ["prescription_status"],
        "dispensing": ["dispense_status"],
        "bills": ["bill_status"],
        "payments": ["payment_status"],
        "admissions": ["discharge_status"],
    }

    for table, columns in status_columns.items():
        for column in columns:
            data[table][column] = (
                data[table][column]
                .astype("string")
                .str.strip()
                .str.upper()
            )

    return data


def normalize_timestamps(data):
    timestamp_columns = {
        "patients": ["registration_date", "updated_at"],
        "appointments": ["appointment_datetime"],
        "visits": [
            "checkin_time",
            "consultation_start",
            "consultation_end",
        ],
        "labs": [
            "ordered_at",
            "sample_collected_at",
            "result_ready_at",
        ],
        "prescriptions": ["prescribed_at"],
        "dispensing": ["dispensed_at"],
        "bills": ["bill_date"],
        "payments": ["payment_datetime"],
        "admissions": ["admitted_at", "discharged_at"],
    }

    for table, columns in timestamp_columns.items():
        for column in columns:
            data[table][column] = pd.to_datetime(
                data[table][column],
                format="mixed",
                dayfirst=True,
                errors="coerce",
            )

    return data


def normalize_numeric_values(data):
    numeric_columns = {
        "prescriptions": ["prescribed_quantity"],
        "dispensing": ["dispensed_quantity"],
        "bills": [
            "consultation_charge",
            "lab_charge",
            "pharmacy_charge",
            "discount",
            "net_amount",
        ],
        "payments": ["amount"],
    }

    for table, columns in numeric_columns.items():
        for column in columns:
            data[table][column] = pd.to_numeric(
                data[table][column],
                errors="coerce",
            )

    return data


def prepare_data(data):
    data = normalize_statuses(data)
    data = normalize_timestamps(data)
    data = normalize_numeric_values(data)
    return data


# ============================================================
# 3. PATIENT JOURNEY INTEGRATION
# ============================================================

def build_patient_journey(data):
    patients = data["patients"]
    appointments = data["appointments"]
    visits = data["visits"]

    # Attach patient registration information to visits.
    journey = visits.merge(
        patients[
            ["patient_id", "name_token", "registration_date", "city"]
        ].drop_duplicates("patient_id"),
        on="patient_id",
        how="left",
        indicator="patient_link_status",
    )

    # Attach appointment information to visits.
    appointment_columns = [
        "appointment_id",
        "appointment_datetime",
        "status",
        "source_system",
    ]

    appointment_lookup = appointments[
        appointment_columns
    ].drop_duplicates("appointment_id")

    journey = journey.merge(
        appointment_lookup,
        on="appointment_id",
        how="left",
        suffixes=("", "_appointment"),
        indicator="appointment_link_status",
    )

    journey["has_valid_patient"] = (
        journey["patient_link_status"] == "both"
    )

    journey["has_valid_appointment"] = (
        (journey["appointment_id"].notna())
        & (journey["appointment_link_status"] == "both")
    )

    journey["journey_type"] = np.select(
        [
            ~journey["has_valid_patient"],
            ~journey["has_valid_appointment"],
        ],
        [
            "VISIT_WITHOUT_VALID_PATIENT",
            "VISIT_WITHOUT_APPOINTMENT",
        ],
        default="APPOINTMENT_LINKED_VISIT",
    )

    # Appointment records that have no matching visit.
    visit_appointment_ids = set(
        visits["appointment_id"].dropna().astype(str)
    )

    appointment_without_visit = appointments[
        ~appointments["appointment_id"].astype(str).isin(
            visit_appointment_ids
        )
    ].copy()

    # Visits without a matching appointment.
    visit_without_appointment = visits[
        visits["appointment_id"].isna()
        | ~visits["appointment_id"].astype(str).isin(
            set(appointments["appointment_id"].dropna().astype(str))
        )
    ].copy()

    return journey, appointment_without_visit, visit_without_appointment


# ============================================================
# 4. LAB ORDER RECONCILIATION
# ============================================================

def reconcile_labs(data):
    labs = data["labs"].copy()
    visits = data["visits"]

    valid_visit_ids = set(visits["visit_id"].dropna())

    labs["has_valid_visit"] = labs["visit_id"].isin(valid_visit_ids)

    labs["lab_turnaround_minutes"] = (
        labs["result_ready_at"] - labs["ordered_at"]
    ).dt.total_seconds() / 60

    labs["lab_timing_issue"] = (
        labs["lab_turnaround_minutes"].lt(0)
        | labs["lab_turnaround_minutes"].isna()
    )

    orphan_labs = labs[~labs["has_valid_visit"]].copy()

    return labs, orphan_labs


# ============================================================
# 5. PRESCRIPTION AND PHARMACY RECONCILIATION
# ============================================================

def reconcile_prescriptions(data):
    prescriptions = data["prescriptions"].copy()
    dispensing = data["dispensing"].copy()
    visits = data["visits"]

    valid_visit_ids = set(visits["visit_id"].dropna())
    valid_prescription_ids = set(
        prescriptions["prescription_id"].dropna()
    )

    prescriptions["has_valid_visit"] = (
        prescriptions["visit_id"].isin(valid_visit_ids)
    )

    # Only count completed dispensing transactions.
    valid_dispensing = dispensing[
        dispensing["dispense_status"].isin(["DISPENSED", "PARTIAL"])
    ].copy()

    dispensing_totals = (
        valid_dispensing.groupby("prescription_id", dropna=False)
        .agg(
            total_dispensed_quantity=("dispensed_quantity", "sum"),
            dispensing_record_count=("dispense_id", "count"),
        )
        .reset_index()
    )

    reconciliation = prescriptions.merge(
        dispensing_totals,
        on="prescription_id",
        how="left",
    )

    reconciliation["total_dispensed_quantity"] = (
        reconciliation["total_dispensed_quantity"].fillna(0)
    )

    reconciliation["dispensing_record_count"] = (
        reconciliation["dispensing_record_count"].fillna(0)
    )

    reconciliation["quantity_difference"] = (
        reconciliation["total_dispensed_quantity"]
        - reconciliation["prescribed_quantity"]
    )

    reconciliation["reconciliation_status"] = np.select(
        [
            reconciliation["total_dispensed_quantity"].eq(0),
            reconciliation["quantity_difference"].lt(0),
            reconciliation["quantity_difference"].gt(0),
        ],
        [
            "UNMATCHED",
            "PARTIALLY_DISPENSED",
            "EXCESS_DISPENSED",
        ],
        default="FULLY_DISPENSED",
    )

    reconciliation.loc[
        ~reconciliation["has_valid_visit"],
        "reconciliation_status",
    ] = "INVALID_VISIT"

    unmatched_dispensing = dispensing[
        ~dispensing["prescription_id"].isin(valid_prescription_ids)
    ].copy()

    return reconciliation, unmatched_dispensing


# ============================================================
# 6. BILL AND PAYMENT RECONCILIATION
# ============================================================

def reconcile_bills(data):
    bills = data["bills"].copy()
    payments = data["payments"].copy()
    visits = data["visits"]

    valid_visit_ids = set(visits["visit_id"].dropna())
    valid_bill_ids = set(bills["bill_id"].dropna())

    bills["has_valid_visit"] = bills["visit_id"].isin(valid_visit_ids)

    successful_payments = payments[
        payments["payment_status"] == "SUCCESS"
    ].copy()

    payment_totals = (
        successful_payments.groupby("bill_id", dropna=False)
        .agg(
            successful_payment_amount=("amount", "sum"),
            successful_payment_count=("payment_id", "count"),
        )
        .reset_index()
    )

    reconciliation = bills.merge(
        payment_totals,
        on="bill_id",
        how="left",
    )

    reconciliation["successful_payment_amount"] = (
        reconciliation["successful_payment_amount"].fillna(0)
    )

    reconciliation["successful_payment_count"] = (
        reconciliation["successful_payment_count"].fillna(0)
    )

    reconciliation["balance_amount"] = (
        reconciliation["net_amount"]
        - reconciliation["successful_payment_amount"]
    )

    reconciliation["payment_reconciliation_status"] = np.select(
        [
            reconciliation["successful_payment_amount"].eq(0),
            reconciliation["balance_amount"].gt(0.01),
            reconciliation["balance_amount"].lt(-0.01),
        ],
        [
            "UNPAID",
            "PARTIALLY_PAID",
            "OVERPAID",
        ],
        default="FULLY_PAID",
    )

    reconciliation.loc[
        ~reconciliation["has_valid_visit"],
        "payment_reconciliation_status",
    ] = "INVALID_VISIT"

    orphan_payments = payments[
        ~payments["bill_id"].isin(valid_bill_ids)
    ].copy()

    return reconciliation, orphan_payments


# ============================================================
# 7. INPATIENT CHRONOLOGY VALIDATION
# ============================================================

def validate_admissions(data):
    admissions = data["admissions"].copy()
    visits = data["visits"]

    valid_visit_ids = set(visits["visit_id"].dropna())

    admissions["has_valid_visit"] = (
        admissions["visit_id"].isin(valid_visit_ids)
    )

    admissions["missing_admission_time"] = (
        admissions["admitted_at"].isna()
    )

    admissions["missing_discharge_time"] = (
        admissions["discharged_at"].isna()
        & (admissions["discharge_status"] == "DISCHARGED")
    )

    admissions["invalid_chronology"] = (
        admissions["admitted_at"].notna()
        & admissions["discharged_at"].notna()
        & (
            admissions["discharged_at"]
            < admissions["admitted_at"]
        )
    )

    admissions["chronology_status"] = np.select(
        [
            ~admissions["has_valid_visit"],
            admissions["missing_admission_time"],
            admissions["missing_discharge_time"],
            admissions["invalid_chronology"],
        ],
        [
            "INVALID_VISIT",
            "MISSING_ADMISSION_TIME",
            "MISSING_DISCHARGE_TIME",
            "INVALID_DATE_ORDER",
        ],
        default="VALID",
    )

    issues = admissions[
        admissions["chronology_status"] != "VALID"
    ].copy()

    return admissions, issues


# ============================================================
# 8. OPERATIONAL TIME METRICS
# ============================================================

def calculate_operational_metrics(data):
    appointments = data["appointments"]
    visits = data["visits"]
    labs = data["labs"]

    # Appointment waiting time:
    # Check-in time minus scheduled appointment time.
    appointment_waiting = visits.merge(
        appointments[
            ["appointment_id", "appointment_datetime"]
        ].drop_duplicates("appointment_id"),
        on="appointment_id",
        how="left",
    )

    appointment_waiting["waiting_minutes"] = (
        appointment_waiting["checkin_time"]
        - appointment_waiting["appointment_datetime"]
    ).dt.total_seconds() / 60

    appointment_waiting["waiting_time_status"] = np.select(
        [
            appointment_waiting["waiting_minutes"].isna(),
            appointment_waiting["waiting_minutes"].lt(0),
        ],
        [
            "MISSING_TIMESTAMP",
            "CHECKIN_BEFORE_APPOINTMENT",
        ],
        default="VALID",
    )

    # Consultation duration.
    consultation = visits.copy()

    consultation["consultation_duration_minutes"] = (
        consultation["consultation_end"]
        - consultation["consultation_start"]
    ).dt.total_seconds() / 60

    consultation["consultation_time_status"] = np.select(
        [
            consultation["consultation_duration_minutes"].isna(),
            consultation["consultation_duration_minutes"].lt(0),
        ],
        [
            "MISSING_TIMESTAMP",
            "INVALID_TIME_ORDER",
        ],
        default="VALID",
    )

    # Lab turnaround.
    lab_metrics = labs.copy()

    lab_metrics["turnaround_minutes"] = (
        lab_metrics["result_ready_at"]
        - lab_metrics["ordered_at"]
    ).dt.total_seconds() / 60

    return appointment_waiting, consultation, lab_metrics


# ============================================================
# 9. SAVE OUTPUT FILES
# ============================================================

def save_output(dataframe, filename):
    path = OUTPUT_DIR / filename
    dataframe.to_csv(path, index=False)
    print(f"Saved: {filename} ({len(dataframe):,} records)")


def generate_summary(data, journey, appointment_orphans,
                     visit_orphans, lab_orphans,
                     prescription_reconciliation,
                     unmatched_dispensing,
                     bill_reconciliation,
                     orphan_payments,
                     admission_issues):

    summary = {
        "source_record_counts": {
            name: int(len(df))
            for name, df in data.items()
        },
        "patient_journey": {
            "total_visits": int(len(journey)),
            "visits_without_appointment": int(len(visit_orphans)),
            "appointments_without_visit": int(len(appointment_orphans)),
        },
        "lab_reconciliation": {
            "total_lab_orders": int(len(data["labs"])),
            "lab_orders_without_valid_visit": int(len(lab_orphans)),
        },
        "prescription_reconciliation": {
            "total_prescriptions": int(len(prescription_reconciliation)),
            "unmatched_dispensing_records": int(len(unmatched_dispensing)),
            "unmatched_prescriptions": int(
                (prescription_reconciliation["reconciliation_status"] == "UNMATCHED").sum()
            ),
            "partially_dispensed": int(
                (prescription_reconciliation["reconciliation_status"] == "PARTIALLY_DISPENSED").sum()
            ),
            "excess_dispensed": int(
                (prescription_reconciliation["reconciliation_status"] == "EXCESS_DISPENSED").sum()
            ),
            "fully_dispensed": int(
                (prescription_reconciliation["reconciliation_status"] == "FULLY_DISPENSED").sum()
            ),
        },
        "bill_payment_reconciliation": {
            "total_bills": int(len(bill_reconciliation)),
            "orphan_payments": int(len(orphan_payments)),
            "unpaid": int(
                (bill_reconciliation["payment_reconciliation_status"] == "UNPAID").sum()
            ),
            "partially_paid": int(
                (bill_reconciliation["payment_reconciliation_status"] == "PARTIALLY_PAID").sum()
            ),
            "fully_paid": int(
                (bill_reconciliation["payment_reconciliation_status"] == "FULLY_PAID").sum()
            ),
            "overpaid": int(
                (bill_reconciliation["payment_reconciliation_status"] == "OVERPAID").sum()
            ),
        },
        "inpatient_chronology": {
            "total_admissions": int(len(data["admissions"])),
            "admission_records_with_issues": int(len(admission_issues)),
        },
    }

    summary_path = OUTPUT_DIR / "mission_e_summary.json"

    with open(summary_path, "w", encoding="utf-8") as file:
        json.dump(summary, file, indent=4)

    print(f"Saved: {summary_path.name}")

    return summary


# ============================================================
# 10. MAIN EXECUTION
# ============================================================

def main():
    print("=" * 70)
    print("CAREPOINT - MISSION E")
    print("PATIENT JOURNEY AND RECONCILIATION ANALYSIS")
    print("=" * 70)

    data = load_source_data()
    data = prepare_data(data)

    print("\nRUNNING PATIENT JOURNEY ANALYSIS")
    journey, appointment_orphans, visit_orphans = (
        build_patient_journey(data)
    )

    print("\nRUNNING LAB RECONCILIATION")
    labs, lab_orphans = reconcile_labs(data)

    print("\nRUNNING PRESCRIPTION RECONCILIATION")
    prescription_reconciliation, unmatched_dispensing = (
        reconcile_prescriptions(data)
    )

    print("\nRUNNING BILL AND PAYMENT RECONCILIATION")
    bill_reconciliation, orphan_payments = reconcile_bills(data)

    print("\nVALIDATING INPATIENT CHRONOLOGY")
    admissions, admission_issues = validate_admissions(data)

    print("\nCALCULATING OPERATIONAL METRICS")
    appointment_waiting, consultation, lab_metrics = (
        calculate_operational_metrics(data)
    )

    print("\nSAVING MISSION E OUTPUTS")
    print("-" * 65)

    save_output(journey, "patient_journey.csv")
    save_output(appointment_orphans, "appointments_without_visits.csv")
    save_output(visit_orphans, "visits_without_appointments.csv")
    save_output(labs, "lab_reconciliation.csv")
    save_output(lab_orphans, "lab_orders_without_valid_visits.csv")
    save_output(
        prescription_reconciliation,
        "prescription_dispensing_reconciliation.csv",
    )
    save_output(unmatched_dispensing, "unmatched_dispensing.csv")
    save_output(bill_reconciliation, "bill_payment_reconciliation.csv")
    save_output(orphan_payments, "orphan_payments.csv")
    save_output(admissions, "admission_chronology.csv")
    save_output(admission_issues, "admission_chronology_issues.csv")
    save_output(appointment_waiting, "appointment_waiting_metrics.csv")
    save_output(consultation, "consultation_duration_metrics.csv")
    save_output(lab_metrics, "lab_turnaround_metrics.csv")

    summary = generate_summary(
        data,
        journey,
        appointment_orphans,
        visit_orphans,
        lab_orphans,
        prescription_reconciliation,
        unmatched_dispensing,
        bill_reconciliation,
        orphan_payments,
        admission_issues,
    )

    print("\n" + "=" * 70)
    print("MISSION E EXECUTION COMPLETED")
    print("=" * 70)
    print(f"Total visits analyzed: {len(journey):,}")
    print(f"Appointments without visits: {len(appointment_orphans):,}")
    print(f"Visits without appointments: {len(visit_orphans):,}")
    print(f"Lab orders without valid visits: {len(lab_orphans):,}")
    print(f"Unmatched dispensing records: {len(unmatched_dispensing):,}")
    print(f"Orphan payments: {len(orphan_payments):,}")
    print(f"Admission chronology issues: {len(admission_issues):,}")
    print(f"\nOutput directory: {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
