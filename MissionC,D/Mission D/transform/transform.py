
from datetime import datetime

REQUIRED_FIELDS = {
    "patient_master": ["patient_id", "source_system", "updated_at"],
    "appointments": ["appointment_id", "patient_id", "source_system"],
    "department_master": ["department_id", "department_name"],
    "doctor_master": ["doctor_id", "department_id"],
    "visits": ["visit_id", "patient_id"],
    "lab_orders": ["lab_order_id", "visit_id"],
    "prescriptions": ["prescription_id", "visit_id"],
    "pharmacy_dispensing": ["dispense_id", "prescription_id"],
    "admissions_discharge": ["admission_id", "patient_id", "visit_id"],
    "bills": ["bill_id", "visit_id"],
    "payments": ["payment_id", "bill_id"]
}

DATE_FIELDS = {
    "appointments": ["appointment_datetime"],
    "visits": [
        "checkin_time",
        "consultation_start",
        "consultation_end"
    ],
    "lab_orders": [
        "ordered_at",
        "sample_collected_at",
        "result_ready_at"
    ],
    "prescriptions": ["prescribed_at"],
    "pharmacy_dispensing": ["dispensed_at"],
    "admissions_discharge": ["admitted_at", "discharged_at"],
    "bills": ["bill_date"],
    "payments": ["payment_datetime"]
}


def parse_date(value):
    formats = [
        "%Y-%m-%d",
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%dT%H:%M:%S",
        "%d/%m/%Y %H:%M",
        "%d/%m/%Y",
        "%d-%m-%Y"
    ]

    for date_format in formats:
        try:
            return datetime.strptime(value.strip(), date_format)
        except ValueError:
            continue

    raise ValueError(f"Unsupported date format: {value}")


def transform_rows(rows, dataset_name, threshold=0.95):
    valid_rows = []
    rejected_rows = []

    required = REQUIRED_FIELDS[dataset_name]

    for row in rows:
        cleaned = {
            key: value.strip() if isinstance(value, str) else value
            for key, value in row.items()
        }

        if dataset_name == "department_master":
            flag = cleaned.get("active_flag", "").upper()

            if flag == "Y":
                cleaned["active_flag"] = 1
            elif flag == "N":
                cleaned["active_flag"] = 0
            else:
                rejected_rows.append({
                    "row": cleaned,
                    "reason": "Invalid active_flag. Expected Y or N."
                })
                continue

        missing = [
            field for field in required
            if not cleaned.get(field)
        ]

        if missing:
            rejected_rows.append({
                "row": cleaned,
                "reason": f"Missing required fields: {missing}"
            })
            continue

        try:
            if dataset_name == "patient_master":
                if not cleaned.get("dob"):
                    cleaned["dob"] = None
                else:
                    cleaned["dob"] = parse_date(
                        cleaned["dob"]
                    ).strftime("%Y-%m-%d")

                if not cleaned.get("registration_date"):
                    cleaned["registration_date"] = None
                else:
                    cleaned["registration_date"] = parse_date(
                        cleaned["registration_date"]
                    ).strftime("%Y-%m-%d")

                cleaned["updated_at"] = parse_date(
                    cleaned["updated_at"]
                ).strftime("%Y-%m-%d %H:%M:%S")

            # Convert date and datetime fields for MySQL.
            for field in DATE_FIELDS.get(dataset_name, []):
                if not cleaned.get(field):
                    cleaned[field] = None
                else:
                    cleaned[field] = parse_date(
                        cleaned[field]
                    ).strftime("%Y-%m-%d %H:%M:%S")

        except ValueError as error:
            rejected_rows.append({
                "row": cleaned,
                "reason": str(error)
            })
            continue

        valid_rows.append(cleaned)

    total = len(rows)
    quality_score = len(valid_rows) / total if total else 0

    if quality_score < threshold:
        raise ValueError(
            f"Validation threshold failed for {dataset_name}: "
            f"{quality_score:.2%} valid"
        )

    return valid_rows, rejected_rows
