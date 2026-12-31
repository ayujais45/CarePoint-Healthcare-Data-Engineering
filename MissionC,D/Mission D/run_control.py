from datetime import datetime
from load.load import get_connection


def start_run(source_name, batch_id):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        INSERT INTO ETL_Run_Control
        (source_name, batch_id, start_time, status)
        VALUES (%s, %s, %s, %s)
    """, (source_name, batch_id, datetime.now(), "RUNNING"))

    run_id = cursor.lastrowid
    connection.commit()
    cursor.close()
    connection.close()

    return run_id


def finish_run(run_id, status, rows_read=0,
               inserted=0, updated=0, rejected=0,
               error_summary=None):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        UPDATE ETL_Run_Control
        SET end_time = %s,
            status = %s,
            rows_read = %s,
            inserted = %s,
            updated = %s,
            rejected = %s,
            error_summary = %s
        WHERE run_id = %s
    """, (
        datetime.now(), status, rows_read,
        inserted, updated, rejected,
        error_summary, run_id
    ))

    connection.commit()
    cursor.close()
    connection.close()
