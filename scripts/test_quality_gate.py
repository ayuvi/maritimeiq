"""Validate blocked publication for invalid scenarios."""

import argparse
import hashlib
import json
import subprocess
import sys

from pathlib import Path

import duckdb


ROOT = Path(__file__).resolve().parents[1]
RUNTIME = ROOT / "data/runtime"
SERVING = RUNTIME / "serving.duckdb"

BASELINE = (
    ROOT / "evidence/data_quality"
    / "cp008_baseline_sha256.txt"
)


def fingerprint(path):
    return hashlib.sha256(
        path.read_bytes()
    ).hexdigest()


def publication_metadata():
    with duckdb.connect(
        str(SERVING),
        read_only=True
    ) as conn:

        return conn.execute("""
            SELECT run_id, data_per, published_at
            FROM ops.publication
        """).fetchall()


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--scenario",
        required=True,
        choices=["telat", "rusak"]
    )

    args = parser.parse_args()

    expected_tests = {
        "telat": "freshness_terminal",
        "rusak": "relationships_terminal_events"
    }

    baseline = BASELINE.read_text().split()[0]

    before = fingerprint(SERVING)
    metadata_before = publication_metadata()

    assert before == baseline, (
        "Serving database differs from baseline"
    )

    print("===== FAILURE SIMULATION =====", flush=True)
    print("Scenario:", args.scenario, flush=True)
    print("Baseline SHA256:", baseline, flush=True)

    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "app.pipeline.runner",
            "--scenario",
            args.scenario
        ],
        cwd=ROOT,
        capture_output=True,
        text=True
    )

    print(result.stdout)
    print(result.stderr)

    after = fingerprint(SERVING)
    metadata_after = publication_metadata()

    history = (
        RUNTIME / "pipeline_history.jsonl"
    ).read_text().splitlines()

    latest = json.loads(history[-1])

    print("===== FAILURE VALIDATION =====")

    assert result.returncode == 1, (
        "Unexpected pipeline exit code"
    )

    assert latest["scenario"] == args.scenario
    assert latest["status"] == "failed"
    assert latest["publication"] == "blocked"

    assert "Silver quality tests" in latest["error"]

    output = result.stdout + result.stderr

    assert any(
        "FAIL" in line
        and expected_tests[args.scenario] in line
        for line in output.splitlines()
    ), "Expected data quality test failure not detected"

    assert before == after
    assert after == baseline
    assert metadata_before == metadata_after

    print("[PASS] Expected pipeline failure detected")
    print("[PASS] Expected data quality test failed")
    print("[PASS] Publication blocked")
    print("[PASS] Serving database hash unchanged")
    print("[PASS] Previous publication metadata preserved")

    print()
    print("Before SHA256:", before)
    print("After SHA256 :", after)
    print("Pipeline exit code:", result.returncode)
    print("Scenario:", args.scenario)

    print()
    print("ALL FAILURE VALIDATIONS PASSED")


if __name__ == "__main__":
    main()
