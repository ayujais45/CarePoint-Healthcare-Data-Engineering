from pathlib import Path
import json
import re
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "processed" / "mission_f_corrected"
OUTPUT = ROOT / "data" / "processed" / "patient_journey_corrected"
OUTPUT.mkdir(parents=True, exist_ok=True)


def load_csv(filename):
    df = pd.read_csv(RAW / filename, dtype=str).fillna("")
    for col in df.columns:
        df[col] = df[col].str.strip()
    return df


def normalize_datetime(value):
    if pd.isna(value):
        return pd.NaT
    value = str(value).strip()
    if not value:
        return pd.NaT
    if re.match(r"^\d{4}-\d{2}-\d{2}", value):
        return pd.to_datetime(value, errors="coerce", dayfirst=False)
    return pd.to_datetime(value, errors="coerce", dayfirst=True)


def parse_datetime(series):
    return series.apply(normalize_datetime)


def normalize_status(series):
    return series.astype(str).str.strip().str.upper()


def to_number(series):
    return pd.to_numeric(series, errors="coerce").fillna(0)


def save_csv(df, filename):
    df.to_csv(OUTPUT / filename, index=False)


def duplicate_groups(df, key):
    counts = df.groupby(key).size()
    ids = counts[counts > 1].index
    return df[df[key].isin(ids)].copy()


print("\n" + "=" * 65)
print("CAREPOINT - MISSION E: PATIENT JOURNEY & RECONCILIATION")
print("=" * 65)

# LOAD DATA
patients_raw = load_csv("patient_master.csv")
appointments_raw = load_csv("appointments.csv")
visits_raw = load_csv("visits.csv")
labs_raw = load_csv("lab_orders.csv")
prescriptions_raw = load_csv("prescriptions.csv")
dispensing_raw = load_csv("pharmacy_dispensing.csv")
bills_raw = load_csv("bills.csv")
payments_raw = load_csv("payments.csv")
admissions_raw = load_csv("admissions_discharge.csv")

source_counts = {
    "patients": len(patients_raw),
    "appointments": len(appointments_raw),
    "visits": len(visits_raw),
    "labs": len(labs_raw),
    "prescriptions": len(prescriptions_raw),
    "dispensing": len(dispensing_raw),
    "bills": len(bills_raw),
    "payments": len(payments_raw),
    "admissions": len(admissions_raw),
}

for name, count in source_counts.items():
    print(f"{name.title():20} {count:>8,} records")


# --------------------------------------------------
# 1. PATIENT IDENTITY RESOLUTION
# --------------------------------------------------

print("\n[1/7] Resolving patient identities...")

patients = patients_raw.copy()

patients["dob_normalized"] = (
    pd.to_datetime(
        patients["dob"].str.strip(),
        format="mixed",
        dayfirst=True,
        errors="coerce"
    )
    .dt.strftime("%Y-%m-%d")
    .fillna("")
)

patients["updated_at_normalized"] = parse_datetime(
    patients["updated_at"]
)

for col in ["source_system", "name_token", "phone_token"]:
    patients[col] = patients[col].str.strip().str.upper()

patients["gender_normalized"] = (
    patients["gender_code"].str.strip().str.upper()
    .replace({"MALE": "M", "FEMALE": "F"})
)

identity_columns = [
    "source_system",
    "name_token",
    "gender_normalized",
    "phone_token",
    "dob_normalized",
]

patient_duplicate_rows = duplicate_groups(patients, "patient_id")

patient_duplicate_audit = []
patient_conflict_ids = set()
patient_exact_ids = set()
patient_update_ids = set()

for patient_id, group in patient_duplicate_rows.groupby("patient_id"):

    conflict = any(
        group[col].replace("", pd.NA).dropna().nunique() > 1
        for col in identity_columns
    )

    if conflict:
        classification = "IDENTITY_CONFLICT"
        patient_conflict_ids.add(patient_id)

    else:
        comparison = group.drop(
            columns=[
                "updated_at_normalized",
                "updated_at",
                "dob",
                "gender_code",
            ],
            errors="ignore",
        ).drop_duplicates()

        if len(comparison) == 1:
            classification = "EXACT_DUPLICATE"
            patient_exact_ids.add(patient_id)
        else:
            classification = "PATIENT_UPDATE"
            patient_update_ids.add(patient_id)

    patient_duplicate_audit.append({
        "patient_id": patient_id,
        "duplicate_records": len(group),
        "classification": classification,
    })

patient_duplicate_audit = pd.DataFrame(patient_duplicate_audit)

patients_trusted = patients[
    ~patients["patient_id"].isin(patient_conflict_ids)
].copy()

patients_trusted = patients_trusted.sort_values(
    "updated_at_normalized",
    na_position="first"
)

patients_trusted = patients_trusted.drop_duplicates(
    "patient_id", keep="last"
)

save_csv(patient_duplicate_rows, "patient_duplicate_records.csv")
save_csv(patient_duplicate_audit, "patient_duplicate_audit.csv")

save_csv(
    patients[patients["patient_id"].isin(patient_conflict_ids)],
    "patient_identity_conflicts.csv"
)

save_csv(patients_trusted, "resolved_patient_master.csv")

print("Duplicate patient groups:", len(patient_duplicate_audit))
print("Exact duplicate groups:", len(patient_exact_ids))
print("Patient update groups:", len(patient_update_ids))
print("Identity conflict groups:", len(patient_conflict_ids))
print("Trusted patient records:", len(patients_trusted))


# --------------------------------------------------
# 2. APPOINTMENTS
# --------------------------------------------------

print("\n[2/7] Resolving appointment duplicates...")

appointments = appointments_raw.copy()

appointments["appointment_datetime_normalized"] = parse_datetime(
    appointments["appointment_datetime"]
)

appointment_duplicates = duplicate_groups(
    appointments, "appointment_id"
)

appointments = appointments.drop_duplicates(
    "appointment_id", keep="first"
)

appointments["status_normalized"] = normalize_status(
    appointments["status"]
)

save_csv(appointment_duplicates, "appointment_duplicate_records.csv")
save_csv(appointments, "resolved_appointments.csv")

print("Duplicate appointment groups:",
      appointment_duplicates["appointment_id"].nunique())
print("Unique appointments:", len(appointments))


# --------------------------------------------------
# 3. PATIENT JOURNEY
# --------------------------------------------------

print("\n[3/7] Building integrated patient journeys...")

visits = visits_raw.copy()

for col in [
    "checkin_time",
    "consultation_start",
    "consultation_end",
]:
    visits[col + "_normalized"] = parse_datetime(visits[col])

visits["visit_status_normalized"] = normalize_status(
    visits["visit_status"]
)

patient_lookup = patients_trusted[
    [
        "patient_id",
        "name_token",
        "dob_normalized",
        "gender_normalized",
        "city",
    ]
]

appointment_lookup = appointments[
    [
        "appointment_id",
        "appointment_datetime_normalized",
        "status_normalized",
    ]
]

journey = visits.merge(
    patient_lookup,
    on="patient_id",
    how="left",
    indicator="patient_merge_status",
)

journey = journey.merge(
    appointment_lookup,
    on="appointment_id",
    how="left",
    indicator="appointment_merge_status",
)

journey["patient_reference_status"] = journey[
    "patient_merge_status"
].map({
    "both": "VALID_PATIENT",
    "left_only": "MISSING_OR_CONFLICTED_PATIENT",
})

journey["appointment_reference_status"] = "VALID_APPOINTMENT"

journey.loc[
    journey["appointment_id"].eq(""),
    "appointment_reference_status"
] = "MISSING_APPOINTMENT_REFERENCE"

journey.loc[
    (journey["appointment_id"].ne("")) &
    (journey["appointment_merge_status"] == "left_only"),
    "appointment_reference_status"
] = "INVALID_APPOINTMENT_REFERENCE"

journey["journey_type"] = "APPOINTMENT_LINKED_VISIT"

journey.loc[
    journey["appointment_id"].eq(""),
    "journey_type"
] = "WALK_IN_VISIT"

journey.loc[
    journey["appointment_reference_status"].eq(
        "INVALID_APPOINTMENT_REFERENCE"
    ),
    "journey_type"
] = "VISIT_WITH_INVALID_APPOINTMENT"

journey = journey.drop(
    columns=["patient_merge_status", "appointment_merge_status"]
)

visit_appointment_ids = set(
    visits["appointment_id"].replace("", pd.NA).dropna()
)

appointments_without_visits = appointments[
    ~appointments["appointment_id"].isin(visit_appointment_ids)
].copy()

visits_without_appointments = journey[
    journey["appointment_reference_status"].isin([
        "MISSING_APPOINTMENT_REFERENCE",
        "INVALID_APPOINTMENT_REFERENCE",
    ])
].copy()

save_csv(journey, "patient_journey.csv")
save_csv(appointments_without_visits, "appointments_without_visits.csv")
save_csv(visits_without_appointments, "visits_without_appointments.csv")

print("Integrated visits:", len(journey))
print("Appointments without visits:", len(appointments_without_visits))
print("Visits without valid appointments:", len(visits_without_appointments))


# --------------------------------------------------
# 4. LAB RECONCILIATION
# --------------------------------------------------

print("\n[4/7] Reconciling laboratory orders...")

labs = labs_raw.copy()
valid_visit_ids = set(visits["visit_id"])

labs["visit_reference_status"] = "VALID_VISIT"

labs.loc[
    labs["visit_id"].eq(""),
    "visit_reference_status"
] = "MISSING_VISIT_REFERENCE"

labs.loc[
    (labs["visit_id"].ne("")) &
    (~labs["visit_id"].isin(valid_visit_ids)),
    "visit_reference_status"
] = "INVALID_VISIT_REFERENCE"

for col in ["ordered_at", "sample_collected_at", "result_ready_at"]:
    labs[col + "_normalized"] = parse_datetime(labs[col])

labs["lab_turnaround_minutes"] = (
    labs["result_ready_at_normalized"] -
    labs["sample_collected_at_normalized"]
).dt.total_seconds() / 60

labs["turnaround_status"] = "CALCULATED"

labs.loc[
    labs["visit_reference_status"] != "VALID_VISIT",
    "turnaround_status"
] = "EXCLUDED_INVALID_VISIT_REFERENCE"

labs.loc[
    labs["lab_turnaround_minutes"].isna(),
    "turnaround_status"
] = "MISSING_TIMESTAMP"

labs.loc[
    labs["lab_turnaround_minutes"] < 0,
    "turnaround_status"
] = "INVALID_TIMESTAMP_CHRONOLOGY"

labs_without_valid_visits = labs[
    labs["visit_reference_status"] != "VALID_VISIT"
].copy()

save_csv(labs, "lab_reconciliation.csv")
save_csv(
    labs_without_valid_visits,
    "lab_orders_without_valid_visits.csv"
)

print("Total lab orders:", len(labs))
print("Lab orders without valid visits:", len(labs_without_valid_visits))
print("Valid visit-linked lab orders:",
      len(labs) - len(labs_without_valid_visits))


# --------------------------------------------------
# 5. PRESCRIPTION AND DISPENSING
# --------------------------------------------------

print("\n[5/7] Reconciling prescriptions and dispensing...")

prescriptions = prescriptions_raw.copy()

prescriptions["prescribed_quantity"] = to_number(
    prescriptions["prescribed_quantity"]
) if "to_number" in globals() else pd.to_numeric(
    prescriptions["prescribed_quantity"], errors="coerce"
).fillna(0)

prescriptions["prescribed_at_normalized"] = parse_datetime(
    prescriptions["prescribed_at"]
)

prescription_duplicates = duplicate_groups(
    prescriptions, "prescription_id"
)

prescriptions = prescriptions.drop_duplicates(
    "prescription_id", keep="first"
)

dispensing = dispensing_raw.copy()
dispensing["dispensed_quantity"] = pd.to_numeric(
    dispensing["dispensed_quantity"], errors="coerce"
).fillna(0)

dispensing["dispense_status_normalized"] = normalize_status(
    dispensing["dispense_status"]
)

dispensing["prescription_reference_status"] = "VALID_PRESCRIPTION"

valid_prescription_ids = set(prescriptions["prescription_id"])

dispensing.loc[
    dispensing["prescription_id"].eq(""),
    "prescription_reference_status"
] = "MISSING_PRESCRIPTION_REFERENCE"

dispensing.loc[
    (dispensing["prescription_id"].ne("")) &
    (~dispensing["prescription_id"].isin(valid_prescription_ids)),
    "prescription_reference_status"
] = "INVALID_PRESCRIPTION_REFERENCE"

dispensing_duplicates = duplicate_groups(
    dispensing, "dispense_id"
)

successful_dispensing = dispensing[
    dispensing["prescription_reference_status"].eq("VALID_PRESCRIPTION") &
    dispensing["dispense_status_normalized"].isin(
        ["DISPENSED", "PARTIAL", "SUCCESS", "COMPLETED"]
    )
]

dispensed_totals = successful_dispensing.groupby(
    "prescription_id"
)["dispensed_quantity"].sum().reset_index()

dispensed_totals.rename(
    columns={"dispensed_quantity": "total_dispensed_quantity"},
    inplace=True
)

prescription_reconciliation = prescriptions.merge(
    dispensed_totals,
    on="prescription_id",
    how="left"
)

prescription_reconciliation["total_dispensed_quantity"] = (
    prescription_reconciliation["total_dispensed_quantity"].fillna(0)
)

prescription_reconciliation["dispensing_status"] = "FULLY_DISPENSED"

prescription_reconciliation.loc[
    prescription_reconciliation["total_dispensed_quantity"].eq(0),
    "dispensing_status"
] = "UNMATCHED"

prescription_reconciliation.loc[
    (
        prescription_reconciliation["total_dispensed_quantity"] > 0
    ) &
    (
        prescription_reconciliation["total_dispensed_quantity"] <
        prescription_reconciliation["prescribed_quantity"]
    ),
    "dispensing_status"
] = "PARTIALLY_DISPENSED"

prescription_reconciliation.loc[
    prescription_reconciliation["total_dispensed_quantity"] >
    prescription_reconciliation["prescribed_quantity"],
    "dispensing_status"
] = "EXCESS_DISPENSED"

unmatched_dispensing = dispensing[
    dispensing["prescription_reference_status"] != "VALID_PRESCRIPTION"
]

save_csv(
    prescription_reconciliation,
    "prescription_dispensing_reconciliation.csv"
)
save_csv(unmatched_dispensing, "unmatched_dispensing.csv")
save_csv(prescription_duplicates, "prescription_duplicate_records.csv")
save_csv(dispensing_duplicates, "dispensing_duplicate_records.csv")

print("Unique prescriptions:", len(prescriptions))
print("Unmatched dispensing records:", len(unmatched_dispensing))
print(
    "Unmatched prescriptions:",
    (prescription_reconciliation["dispensing_status"] == "UNMATCHED").sum()
)


# --------------------------------------------------
# 6. BILL AND PAYMENT RECONCILIATION
# --------------------------------------------------

print("\n[6/7] Reconciling bills and payments...")

bills = bills_raw.copy()

for col in [
    "consultation_charge",
    "lab_charge",
    "pharmacy_charge",
    "discount",
    "net_amount",
]:
    bills[col] = pd.to_numeric(bills[col], errors="coerce").fillna(0)

bills["bill_date_normalized"] = parse_datetime(bills["bill_date"])
bills["bill_status_normalized"] = normalize_status(bills["bill_status"])

bill_duplicates = duplicate_groups(bills, "bill_id")

bills["_correction_priority"] = (
    bills["bill_status_normalized"].eq("CORRECTED").astype(int)
)

bills = bills.sort_values(
    ["_correction_priority", "bill_date_normalized"],
    na_position="first"
)

bills_current = bills.drop_duplicates(
    "bill_id", keep="last"
).drop(columns=["_correction_priority"])

payments = payments_raw.copy()

payments["amount"] = pd.to_numeric(
    payments["amount"], errors="coerce"
).fillna(0)

payments["payment_status_normalized"] = normalize_status(
    payments["payment_status"]
)

payments["payment_datetime_normalized"] = parse_datetime(
    payments["payment_datetime"]
)

payment_duplicates = duplicate_groups(payments, "payment_id")

payments = payments.drop_duplicates(
    "payment_id", keep="first"
)

valid_bill_ids = set(bills_current["bill_id"])

payments["bill_reference_status"] = "VALID_BILL"

payments.loc[
    payments["bill_id"].eq(""),
    "bill_reference_status"
] = "MISSING_BILL_REFERENCE"

payments.loc[
    (payments["bill_id"].ne("")) &
    (~payments["bill_id"].isin(valid_bill_ids)),
    "bill_reference_status"
] = "INVALID_BILL_REFERENCE"

orphan_payments = payments[
    payments["bill_reference_status"] != "VALID_BILL"
]

successful_payments = payments[
    payments["bill_reference_status"].eq("VALID_BILL") &
    payments["payment_status_normalized"].eq("SUCCESS")
]

payment_totals = successful_payments.groupby(
    "bill_id"
)["amount"].sum().reset_index()

payment_totals.rename(
    columns={"amount": "successful_payment_amount"},
    inplace=True
)

bill_reconciliation = bills_current.merge(
    payment_totals,
    on="bill_id",
    how="left"
)

bill_reconciliation["successful_payment_amount"] = (
    bill_reconciliation["successful_payment_amount"].fillna(0)
)

bill_reconciliation["payment_status"] = "FULLY_PAID"

bill_reconciliation.loc[
    bill_reconciliation["successful_payment_amount"].eq(0),
    "payment_status"
] = "UNPAID"

bill_reconciliation.loc[
    (
        bill_reconciliation["successful_payment_amount"] > 0
    ) &
    (
        bill_reconciliation["successful_payment_amount"] <
        bill_reconciliation["net_amount"]
    ),
    "payment_status"
] = "PARTIALLY_PAID"

bill_reconciliation.loc[
    bill_reconciliation["successful_payment_amount"] >
    bill_reconciliation["net_amount"],
    "payment_status"
] = "OVERPAID"

save_csv(bill_duplicates, "bill_duplicate_records.csv")
save_csv(payment_duplicates, "payment_duplicate_records.csv")
save_csv(bills_current, "current_bills_after_corrections.csv")
save_csv(orphan_payments, "orphan_payments.csv")
save_csv(bill_reconciliation, "bill_payment_reconciliation.csv")

print("Original bill records:", len(bills_raw))
print("Current unique bills:", len(bills_current))
print("Orphan payments:", len(orphan_payments))


# --------------------------------------------------
# 7. ADMISSION CHRONOLOGY
# --------------------------------------------------

print("\n[7/7] Checking admission and discharge chronology...")

admissions = admissions_raw.copy()

admissions["admitted_at_normalized"] = parse_datetime(
    admissions["admitted_at"]
)

admissions["discharged_at_normalized"] = parse_datetime(
    admissions["discharged_at"]
)

admissions["visit_reference_status"] = "VALID_VISIT"

admissions.loc[
    admissions["visit_id"].eq(""),
    "visit_reference_status"
] = "MISSING_VISIT_REFERENCE"

admissions.loc[
    (admissions["visit_id"].ne("")) &
    (~admissions["visit_id"].isin(valid_visit_ids)),
    "visit_reference_status"
] = "INVALID_VISIT_REFERENCE"

admissions["chronology_status"] = "VALID"

admissions.loc[
    admissions["admitted_at_normalized"].isna(),
    "chronology_status"
] = "MISSING_ADMISSION_TIME"

admissions.loc[
    admissions["discharged_at_normalized"].isna(),
    "chronology_status"
] = "MISSING_DISCHARGE_TIME"

admissions.loc[
    (
        admissions["admitted_at_normalized"].notna()
    ) &
    (
        admissions["discharged_at_normalized"].notna()
    ) &
    (
        admissions["discharged_at_normalized"] <
        admissions["admitted_at_normalized"]
    ),
    "chronology_status"
] = "DISCHARGE_BEFORE_ADMISSION"

admissions.loc[
    admissions["visit_reference_status"] != "VALID_VISIT",
    "chronology_status"
] = admissions["visit_reference_status"]

admission_issues = admissions[
    admissions["chronology_status"] != "VALID"
]

save_csv(admissions, "admission_chronology.csv")
save_csv(admission_issues, "admission_chronology_issues.csv")

print("Total admissions:", len(admissions))
print("Admissions with chronology/reference issues:", len(admission_issues))


# --------------------------------------------------
# METRICS
# --------------------------------------------------

appointment_metrics = journey.copy()

appointment_metrics["appointment_waiting_minutes"] = (
    appointment_metrics["checkin_time_normalized"] -
    appointment_metrics["appointment_datetime_normalized"]
).dt.total_seconds() / 60

appointment_metrics["waiting_status"] = "CALCULATED"

appointment_metrics.loc[
    appointment_metrics["appointment_datetime_normalized"].isna(),
    "waiting_status"
] = "MISSING_APPOINTMENT_TIME"

appointment_metrics.loc[
    appointment_metrics["appointment_waiting_minutes"] < 0,
    "waiting_status"
] = "EARLY_CHECKIN"

consultation_metrics = journey.copy()

consultation_metrics["consultation_duration_minutes"] = (
    consultation_metrics["consultation_end_normalized"] -
    consultation_metrics["consultation_start_normalized"]
).dt.total_seconds() / 60

consultation_metrics["duration_status"] = "CALCULATED"

consultation_metrics.loc[
    consultation_metrics["consultation_duration_minutes"].isna(),
    "duration_status"
] = "MISSING_CONSULTATION_TIME"

consultation_metrics.loc[
    consultation_metrics["consultation_duration_minutes"] < 0,
    "duration_status"
] = "INVALID_CONSULTATION_CHRONOLOGY"

save_csv(appointment_metrics, "appointment_waiting_metrics.csv")
save_csv(consultation_metrics, "consultation_duration_metrics.csv")
save_csv(labs, "lab_turnaround_metrics.csv")


# --------------------------------------------------
# SUMMARY
# --------------------------------------------------

prescription_status_counts = (
    prescription_reconciliation["dispensing_status"]
    .value_counts().to_dict()
)

bill_status_counts = (
    bill_reconciliation["payment_status"]
    .value_counts().to_dict()
)

summary = {
    "project": "CarePoint",
    "mission": "Mission E - Patient Journey and Reconciliation",
    "source_record_counts": source_counts,
    "resolved_record_counts": {
        "trusted_patients": len(patients_trusted),
        "unique_appointments": len(appointments),
        "unique_prescriptions": len(prescriptions),
        "unique_bills": len(bills_current),
        "unique_payments": len(payments),
    },
    "patient_identity": {
        "exact_duplicate_groups": len(patient_exact_ids),
        "update_groups": len(patient_update_ids),
        "identity_conflict_groups": len(patient_conflict_ids),
    },
    "patient_journey": {
        "total_visits": len(journey),
        "appointments_without_visits": len(appointments_without_visits),
        "visits_without_valid_appointments": len(visits_without_appointments),
    },
    "laboratory": {
        "total_orders": len(labs),
        "orders_without_valid_visits": len(labs_without_valid_visits),
    },
    "prescription_dispensing": {
        "total_prescriptions": len(prescriptions),
        "invalid_dispensing_records": len(unmatched_dispensing),
        "status_counts": prescription_status_counts,
    },
    "billing_payments": {
        "total_current_bills": len(bills_current),
        "orphan_payments": len(orphan_payments),
        "status_counts": bill_status_counts,
    },
    "admissions": {
        "total_admissions": len(admissions),
        "chronology_or_reference_issues": len(admission_issues),
    },
}

with open(
    OUTPUT / "mission_e_summary.json",
    "w",
    encoding="utf-8"
) as file:
    json.dump(summary, file, indent=4, default=str)

print("\n" + "=" * 65)
print("MISSION E EXECUTION COMPLETED")
print("=" * 65)
print(json.dumps(summary, indent=4, default=str))
print("\nOutput directory:")
print(OUTPUT)
print("\nGenerated CSV and JSON reports successfully.")
