"""Execute validated analytical SQL."""

from app.security.sql_guard import validate_sql

from app.services.serving import connect_serving


def execute_query(sql: str) -> dict:

    guarded_sql = validate_sql(sql)

    with connect_serving() as conn:

        cursor = conn.execute(guarded_sql)

        columns = [
            item[0] for item in cursor.description
        ]

        rows = cursor.fetchall()

    return {
        "sql": sql,
        "executed_sql": guarded_sql,
        "columns": columns,
        "rows": rows,
        "row_count": len(rows),
    }
