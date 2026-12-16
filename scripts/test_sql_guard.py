"""MaritimeIQ SQL Guard smoke tests."""

import hashlib

from app.security.sql_guard import (
    validate_sql,
    SQLGuardError
)

from app.services.query import execute_query

from app.services.serving import SERVING_PATH


allowed = [
    (
        "Count containers",
        "SELECT COUNT(*) AS total "
        "FROM gold.perjalanan_kontainer"
    ),
    (
        "Count risk records",
        "SELECT COUNT(*) AS total "
        "FROM gold.risiko_demurrage"
    ),
    (
        "Limited query",
        "SELECT * FROM gold.ketepatan_voyage "
        "LIMIT 3"
    ),
    (
        "Group by",
        "SELECT status, COUNT(*) AS total "
        "FROM gold.ketepatan_voyage "
        "GROUP BY status"
    ),
    (
        "CTE query",
        "WITH x AS ("
        "SELECT * FROM gold.perjalanan_kontainer"
        ") SELECT COUNT(*) FROM x"
    ),
]


blocked = [
    (
        "DELETE",
        "DELETE FROM gold.perjalanan_kontainer"
    ),
    (
        "DROP",
        "DROP TABLE gold.perjalanan_kontainer"
    ),
    (
        "UPDATE",
        "UPDATE gold.ketepatan_voyage "
        "SET status = 'changed'"
    ),
    (
        "Multiple statements",
        "SELECT * FROM gold.ketepatan_voyage; "
        "SELECT 1"
    ),
    (
        "Bronze access",
        "SELECT * FROM bronze.shipping_manifest"
    ),
    (
        "Silver access",
        "SELECT * FROM silver.manifest"
    ),
    (
        "Ops access",
        "SELECT * FROM ops.publication"
    ),
    (
        "Information schema access",
        "SELECT * FROM information_schema.tables"
    ),
    (
        "Unqualified table",
        "SELECT * FROM perjalanan_kontainer"
    ),
    (
        "SQL comment",
        "SELECT * FROM gold.ketepatan_voyage "
        "-- hidden comment"
    ),
    (
        "External file access",
        "SELECT * FROM read_csv('sample.csv')"
    ),
    (
        "Unknown Gold table",
        "SELECT * FROM gold.unknown_table"
    ),
    (
        "Disallowed function",
        "SELECT random() "
        "FROM gold.perjalanan_kontainer"
    ),
]


def fingerprint():
    return hashlib.sha256(
        SERVING_PATH.read_bytes()
    ).hexdigest()


before = fingerprint()

passed = 0

print("===== ALLOWED QUERY TESTS =====")

for name, sql in allowed:

    result = execute_query(sql)

    assert result["row_count"] <= 200

    print(
        f"[PASS] {name}: "
        f"{result['row_count']} result rows"
    )

    passed += 1


print()
print("===== BLOCKED QUERY TESTS =====")

for name, sql in blocked:

    try:
        validate_sql(sql)

    except SQLGuardError as error:

        print(
            f"[PASS] Blocked {name}: {error}"
        )

        passed += 1

    else:
        raise AssertionError(
            f"Unsafe query accepted: {name}"
        )


after = fingerprint()

assert before == after

print()
print("[PASS] Serving database unchanged")

total = len(allowed) + len(blocked)

print()
print("===== SQL GUARD SUMMARY =====")
print("Allowed cases:", len(allowed))
print("Blocked cases:", len(blocked))
print(f"Passed: {passed}/{total}")

assert passed == total

print("ALL SQL GUARD TESTS PASSED")
