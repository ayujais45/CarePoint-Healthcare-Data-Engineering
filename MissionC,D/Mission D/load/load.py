import mysql.connector
import os


def get_connection():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password=os.environ["MYSQL_PASSWORD"],
        database="carepoint_dw"
    )


def load_rows(table_name, rows):
    if not rows:
        return 0, 0

    connection = get_connection()
    cursor = connection.cursor()

    try:
        columns = list(rows[0].keys())
        column_sql = ", ".join(f"`{col}`" for col in columns)
        placeholders = ", ".join(["%s"] * len(columns))

        update_sql = ", ".join(
            f"`{col}` = VALUES(`{col}`)"
            for col in columns
        )

        sql = (
            f"INSERT INTO `{table_name}` ({column_sql}) "
            f"VALUES ({placeholders}) "
            f"ON DUPLICATE KEY UPDATE {update_sql}"
        )

        cursor.executemany(
            sql,
            [tuple(row[col] for col in columns) for row in rows]
        )

        affected = cursor.rowcount
        connection.commit()

        inserted = max(0, affected - len(rows))
        updated = len(rows) - inserted

        return inserted, updated

    except Exception:
        connection.rollback()
        raise

    finally:
        cursor.close()
        connection.close()
