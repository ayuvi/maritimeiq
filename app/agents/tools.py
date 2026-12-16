"""MaritimeIQ Agent function tools."""

import json

from dataclasses import dataclass, field

from agents import RunContextWrapper, function_tool

from app.services.serving import (
    get_data_status,
    get_gold_schema,
)

from app.services.glossary import get_business_glossary
from app.services.query import execute_query


@dataclass
class AgentContext:
    sql_trace: list = field(default_factory=list)
    tools_called: list = field(default_factory=list)


@function_tool
def get_schema(
    ctx: RunContextWrapper[AgentContext]
) -> str:
    """Discover available Gold tables and column types."""

    ctx.context.tools_called.append("get_schema")

    return json.dumps(
        get_gold_schema(),
        default=str
    )


@function_tool
def get_status(
    ctx: RunContextWrapper[AgentContext]
) -> str:
    """Get the trusted snapshot and latest pipeline status."""

    ctx.context.tools_called.append("get_status")

    return json.dumps(
        get_data_status(),
        default=str
    )


@function_tool
def get_glossary(
    ctx: RunContextWrapper[AgentContext]
) -> str:
    """Get maritime business terms and metric definitions."""

    ctx.context.tools_called.append("get_glossary")

    return json.dumps(
        get_business_glossary(),
        default=str
    )


@function_tool
def query_gold(
    ctx: RunContextWrapper[AgentContext],
    sql: str
) -> str:
    """Execute one read-only analytical SQL SELECT.

    Args:
        sql: DuckDB SQL referencing approved Gold tables.
    """

    ctx.context.tools_called.append("query_gold")

    trace = {
        "sql": sql,
        "status": "pending",
    }

    ctx.context.sql_trace.append(trace)

    try:

        result = execute_query(sql)

        trace["status"] = "success"
        trace["executed_sql"] = result["executed_sql"]
        trace["row_count"] = result["row_count"]

        return json.dumps(
            result,
            default=str
        )

    except Exception:

        trace["status"] = "rejected_or_failed"

        return json.dumps({
            "status": "error",
            "message": (
                "Query rejected or failed. "
                "Check the approved schema, column names, "
                "and SQL Guard restrictions."
            )
        })
