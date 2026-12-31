
import json
import os
import sys
from datetime import datetime

from extract.extract import extract_csv
from transform.transform import transform_rows
from load.load import get_connection, load_rows
from run_control import start_run, finish_run
from logger import logger


BASE_DIR = os.path.dirname(os.path.abspath(__file__))

with open(
    os.path.join(BASE_DIR, "config", "etl_config.json"),
    "r",
    encoding="utf-8"
) as file:
    CONFIG = json.load(file)


def get_watermark(source_name):
    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute(
            """
            SELECT last_watermark
            FROM ETL_Watermark
            WHERE source_name = %s
            """,
            (source_name,)
        )

        result = cursor.fetchone()
        return result[0] if result else None

    finally:
        cursor.close()
        connection.close()


def save_watermark(source_name, watermark):
    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute(
            """
            INSERT INTO ETL_Watermark
                (source_name, last_watermark)
            VALUES (%s, %s)
            ON DUPLICATE KEY UPDATE
                last_watermark = VALUES(last_watermark)
            """,
            (source_name, str(watermark))
        )

        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        cursor.close()
        connection.close()


def enrich_visit_rows(rows):
    """Get source_system from the related Appointment record."""
    connection = get_connection()
    cursor = connection.cursor()

    try:
        for row in rows:
            cursor.execute(
                """
                SELECT source_system
                FROM Appointment
                WHERE appointment_id = %s
                """,
                (row["appointment_id"],)
            )

            result = cursor.fetchone()

            if not result:
                raise ValueError(
                    f"Appointment not found: {row['appointment_id']}"
                )

            row["source_system"] = result[0]

        return rows

    finally:
        cursor.close()
        connection.close()


def process_dataset(dataset_name, settings, batch_id):
    source_name = dataset_name
    run_id = start_run(source_name, batch_id)

    rows_read = 0
    inserted = 0
    updated = 0
    rejected = 0

    try:
        source_file = os.path.join(
            CONFIG["source_directory"],
            settings["source_file"]
        )

        extracted = extract_csv(source_file)
        rows = extracted["rows"]
        rows_read = extracted["rows_read"]

        logger.info(
            "%s: extracted %s rows",
            dataset_name,
            rows_read
        )

        valid_rows, rejected_rows = transform_rows(
            rows,
            dataset_name,
            CONFIG["validation_threshold"]
        )

        rejected = len(rejected_rows)

        load_mode = settings["load_mode"]
        new_watermark = None

        if load_mode == "incremental":
            watermark_column = settings["watermark_column"]
            previous_watermark = get_watermark(source_name)

            if watermark_column == "updated_at":
                if previous_watermark:
                    valid_rows = [
                        row for row in valid_rows
                        if row[watermark_column] > previous_watermark
                    ]

                if valid_rows:
                    new_watermark = max(
                        row[watermark_column]
                        for row in valid_rows
                    )

            elif watermark_column == "file_ingestion_time":
                file_time = extracted["file_ingestion_time"]

                if previous_watermark == file_time:
                    valid_rows = []
                else:
                    new_watermark = file_time

        if dataset_name == "visits" and valid_rows:
            valid_rows = enrich_visit_rows(valid_rows)

        inserted, updated = load_rows(
            settings["target_table"],
            valid_rows
        )

        if load_mode == "incremental" and new_watermark:
            save_watermark(source_name, new_watermark)

        finish_run(
            run_id,
            "SUCCESS",
            rows_read,
            inserted,
            updated,
            rejected,
            None
        )

        logger.info(
            "%s completed: read=%s inserted=%s updated=%s rejected=%s",
            dataset_name,
            rows_read,
            inserted,
            updated,
            rejected
        )

    except Exception as error:
        error_message = str(error)

        try:
            finish_run(
                run_id,
                "FAILED",
                rows_read,
                inserted,
                updated,
                rejected,
                error_message
            )
        except Exception as control_error:
            logger.error(
                "Could not update run-control record: %s",
                control_error
            )

        logger.exception(
            "%s failed: %s",
            dataset_name,
            error_message
        )

        raise


def main():
    batch_id = (
        "BATCH-" + datetime.now().strftime("%Y%m%d%H%M%S")
    )

    logger.info("Healthcare ETL started. Batch ID: %s", batch_id)

    # Parent datasets are loaded before dependent datasets.
    execution_order = [
        "department_master",
        "doctor_master",
        "patient_master",
        "appointments",
        "visits",
        "lab_orders",
        "prescriptions",
        "pharmacy_dispensing",
        "admissions_discharge",
        "bills",
        "payments"
    ]

    try:
        for dataset_name in execution_order:
            settings = CONFIG["datasets"][dataset_name]

            logger.info("Processing dataset: %s", dataset_name)

            process_dataset(
                dataset_name,
                settings,
                batch_id
            )

        logger.info(
            "Healthcare ETL completed successfully. Batch ID: %s",
            batch_id
        )

        print("ETL PIPELINE COMPLETED SUCCESSFULLY")
        print("Batch ID:", batch_id)

    except Exception as error:
        logger.error("ETL pipeline failed: %s", error)
        print("ETL PIPELINE FAILED:", error)
        sys.exit(1)


if __name__ == "__main__":
    main()
