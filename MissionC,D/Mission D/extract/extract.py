import csv
import os
from datetime import datetime


def extract_csv(file_path):
    """Read source CSV without modifying the original file."""
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"Source file not found: {file_path}")

    with open(file_path, "r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        rows = list(reader)

    return {
        "rows": rows,
        "rows_read": len(rows),
        "file_ingestion_time": datetime.fromtimestamp(
            os.path.getmtime(file_path)
        ).strftime("%Y-%m-%d %H:%M:%S")
    }
