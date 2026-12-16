"""Restrictive SQL validation for MaritimeIQ analytics."""

import sqlglot

from sqlglot import exp
from sqlglot.optimizer.scope import traverse_scope

from app.pipeline.publisher import GOLD_TABLES


class SQLGuardError(ValueError):
    pass


ALLOWED_TABLES = set(GOLD_TABLES)

MAX_SQL_LENGTH = 5000

MAX_ROWS = 200


ALLOWED_FUNCTIONS = {
    "COUNT",
    "SUM",
    "AVG",
    "MIN",
    "MAX",
    "ROUND",
    "ABS",
    "COALESCE",
    "NULLIF",
    "CAST",
    "TRY_CAST",
    "UPPER",
    "LOWER",
    "LENGTH",
    "TRIM",
    "EXTRACT",
    "DATE_TRUNC",
    "DATEDIFF",
    "DATE_DIFF",
    "RANK",
    "DENSE_RANK",
    "ROW_NUMBER",
    "CASE",
    "IF",
}


def validate_sql(sql: str) -> str:

    sql = sql.strip()

    if not sql:
        raise SQLGuardError("Empty query")

    if len(sql) > MAX_SQL_LENGTH:
        raise SQLGuardError("Query too long")

    if any(
        token in sql
        for token in ("--", "/*", "*/")
    ):
        raise SQLGuardError(
            "SQL comments are not allowed"
        )

    try:
        statements = sqlglot.parse(
            sql,
            read="duckdb"
        )
    except Exception as error:
        raise SQLGuardError(
            "Invalid SQL syntax"
        ) from error

    if (
        len(statements) != 1
        or statements[0] is None
    ):
        raise SQLGuardError(
            "Only one SQL statement is allowed"
        )

    tree = statements[0]

    if not isinstance(tree, exp.Select):
        raise SQLGuardError(
            "Only SELECT queries are allowed"
        )

    blocked_types = {
        "Insert",
        "Update",
        "Delete",
        "Drop",
        "Create",
        "Alter",
        "Copy",
        "Command",
        "Attach",
        "Detach",
        "Merge",
        "Set",
        "Transaction",
        "Into",
        "Lateral",
        "Unnest",
        "GenerateSeries",
        "UDTF",
    }

    for node in tree.walk():

        if type(node).__name__ in blocked_types:

            raise SQLGuardError(
                f"Forbidden SQL operation: "
                f"{type(node).__name__}"
            )

        if isinstance(node, exp.Func):

            name = (
                node.name
                if isinstance(node, exp.Anonymous)
                else node.sql_name()
            ).upper()

            if name not in ALLOWED_FUNCTIONS:
                raise SQLGuardError(
                    f"Function not allowed: {name}"
                )

    physical_tables = 0

    for scope in traverse_scope(tree):

        for _, (_, source) in (
            scope.selected_sources.items()
        ):

            if not isinstance(source, exp.Table):
                continue

            if not isinstance(
                source.this,
                exp.Identifier
            ):
                raise SQLGuardError(
                    "Table functions are forbidden"
                )

            if source.catalog:
                raise SQLGuardError(
                    "Catalog access is forbidden"
                )

            if source.db.lower() != "gold":
                raise SQLGuardError(
                    "Only gold schema is allowed"
                )

            if (
                source.name.lower()
                not in ALLOWED_TABLES
            ):
                raise SQLGuardError(
                    "Table is not allowlisted"
                )

            physical_tables += 1

    if physical_tables == 0:
        raise SQLGuardError(
            "Query must reference a Gold table"
        )

    normalized = tree.sql(
        dialect="duckdb"
    )

    return (
        "SELECT * FROM ("
        + normalized
        + f") AS guarded_result LIMIT {MAX_ROWS}"
    )
