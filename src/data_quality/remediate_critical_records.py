
from pathlib import Path
import pandas as pd
import shutil
import re
ROOT = Path(__file__).resolve().parents[2]

SOURCE = ROOT / "data" / "raw"
CORRECTED = ROOT / "data" / "processed" / "mission_f_corrected"
QUARANTINE = ROOT / "data" / "quarantine" / "mission_f" / "remediation"
ISSUES = ROOT / "reports" / "mission_f" / "data_quality_issues.csv"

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

CORRECTED.mkdir(parents=True, exist_ok=True)
QUARANTINE.mkdir(parents=True, exist_ok=True)

issues = pd.read_csv(ISSUES).fillna("")

critical = issues[
    (issues["severity"] == "CRITICAL") &
    (issues["row_index"].astype(str) != "-1")
].copy()

print("=" * 60)
print("CAREPOINT - CRITICAL DATA REMEDIATION")
print("=" * 60)

for filename in SOURCE.glob("*.csv"):
    shutil.copy2(filename, CORRECTED / filename.name)

for source, pk in PK.items():
    filename = f"{source}.csv"
    path = CORRECTED / filename

    if not path.exists():
        continue

    df = pd.read_csv(path, dtype=str).fillna("")

    source_issues = critical[critical["source"] == source]

    bad_indices = set(
        pd.to_numeric(source_issues["row_index"], errors="coerce")
        .dropna()
        .astype(int)
        .tolist()
    )

    bad_indices = {
        i for i in bad_indices
        if 0 <= i < len(df)
    }

    rejected = df.loc[sorted(bad_indices)].copy()

    if not rejected.empty:
        rejected.to_csv(
            QUARANTINE / f"{source}_critical_rejected.csv",
            index=False
        )

    df = df.drop(index=sorted(bad_indices)).copy()

    # Normalize bill status before selecting corrected versions.
    if source == "bills":
        df["bill_status"] = df["bill_status"].str.strip().str.upper()

        corrected = df[df["bill_status"] == "CORRECTED"]
        other = df[df["bill_status"] != "CORRECTED"]

        corrected_ids = set(corrected["bill_id"])
        other = other[~other["bill_id"].isin(corrected_ids)]

        df = pd.concat([other, corrected], ignore_index=True)

    # Keep the newest patient record version.
    if source == "patient_master" and "updated_at" in df.columns:
        def parse_update_date(value):
             value = str(value).strip()
             if not value:
                  return pd.NaT

             if re.match(r"^\d{4}-\d{2}-\d{2}", value):
                  return pd.to_datetime(value, errors="coerce", yearfirst=True)
             return pd.to_datetime(value, errors="coerce", dayfirst=True)
        df["_sort_date"] = df["updated_at"].apply(parse_update_date)
        df = df.sort_values("_sort_date")
        df = df.drop_duplicates(pk, keep="last")
        df = df.drop(columns=["_sort_date"])

    else:
        df = df.drop_duplicates(pk, keep="first")

    df = df.reset_index(drop=True)
    df.to_csv(path, index=False)

    print(
        f"{source}: original={len(pd.read_csv(SOURCE / filename))}, "
        f"quarantined={len(rejected)}, corrected={len(df)}"
    )

print("\nOriginal raw files were not modified.")
print("Corrected files:", CORRECTED)
print("Rejected records:", QUARANTINE)
print("\nREMEDIATION COMPLETED")
