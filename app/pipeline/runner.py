"""Automated MaritimeIQ pipeline with quality gate."""

import argparse
import fcntl
import json
import os
import subprocess
import sys
import tempfile
import time

from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from app.ingestion.contracts import PROJECT_ROOT
from app.pipeline.publisher import publish_gold


ROOT = PROJECT_ROOT
RUNTIME = ROOT / "data/runtime"
SERVING = RUNTIME / "serving.duckdb"


def execute_step(name, command, env):

    print(f"\n===== {name} =====", flush=True)

    started = time.monotonic()

    result = subprocess.run(
        command,
        cwd=ROOT,
        env=env
    )

    if result.returncode != 0:
        raise RuntimeError(
            f"{name} failed: exit code "
            f"{result.returncode}"
        )

    elapsed = round(
        time.monotonic() - started, 2
    )

    print(
        f"[PASS] {name}: {elapsed}s",
        flush=True
    )


def verify_test_results(
    target: Path,
    expected_count: int
):

    artifact = target / "run_results.json"

    with artifact.open() as file:
        results = json.load(file)["results"]

    if len(results) != expected_count:
        raise RuntimeError(
            f"Expected {expected_count} tests, "
            f"received {len(results)}"
        )

    failed = [
        {
            "test": row["unique_id"],
            "status": row["status"],
        }
        for row in results
        if row["status"] != "pass"
    ]

    if failed:
        raise RuntimeError(
            "Quality gate rejected tests: "
            + json.dumps(failed)
        )

    print(
        f"[PASS] Quality gate: "
        f"{len(results)}/{expected_count} tests"
    )


def run_pipeline(scenario: str):

    if scenario not in {
        "normal", "telat", "rusak"
    }:
        raise ValueError("Invalid scenario")

    RUNTIME.mkdir(
        parents=True, exist_ok=True
    )

    run_id = str(uuid4())
    started = time.monotonic()

    metadata_path = (
        ROOT / "data/source"
        / scenario / "_meta.json"
    )

    with metadata_path.open() as file:
        metadata = json.load(file)

    data_per = metadata["data_per"]

    print("===== MARITIMEIQ PIPELINE =====")
    print("Pipeline run ID:", run_id)
    print("Scenario:", scenario)
    print("Snapshot:", data_per)

    with (RUNTIME / "pipeline.lock").open(
        "a+"
    ) as lock:

        fcntl.flock(
            lock,
            fcntl.LOCK_EX | fcntl.LOCK_NB
        )

        with tempfile.TemporaryDirectory(
            prefix="candidate-",
            dir=RUNTIME
        ) as directory:

            candidate_dir = Path(directory)

            warehouse = (
                candidate_dir / "warehouse.duckdb"
            )

            target = candidate_dir / "dbt_target"

            env = os.environ.copy()

            env["WAREHOUSE_PATH"] = str(warehouse)
            env["MARITIMEIQ_SCENARIO"] = scenario

            dbt_options = [
                "--project-dir", str(ROOT / "dbt"),
                "--profiles-dir", str(ROOT / "dbt"),
                "--target-path", str(target),
                "--vars", json.dumps({
                    "data_per": data_per
                }),
            ]

            def dbt_step(name, action, extra=None):

                execute_step(
                    name,
                    [
                        sys.executable,
                        "-m", "dbt.cli.main",
                        action,
                        *dbt_options,
                        *(extra or []),
                    ],
                    env
                )

            try:

                execute_step(
                    "Bronze ingestion",
                    [
                        sys.executable,
                        "-m",
                        "app.ingestion.bronze",
                        "--scenario", scenario,
                    ],
                    env
                )

                dbt_step(
                    "Reference seeds",
                    "seed"
                )

                dbt_step(
                    "Silver transformation",
                    "run",
                    ["--select", "path:models/silver"]
                )

                dbt_step(
                    "Silver quality tests",
                    "test",
                    ["--select", "path:models/silver"]
                )

                verify_test_results(target, 23)

                dbt_step(
                    "Gold transformation",
                    "run",
                    ["--select", "path:models/gold"]
                )

                dbt_step(
                    "All quality tests",
                    "test"
                )

                verify_test_results(target, 34)

                publication = publish_gold(
                    warehouse=warehouse,
                    serving=SERVING,
                    run_id=run_id,
                    data_per=data_per,
                )

                summary = {
                    "status": "success",
                    "run_id": run_id,
                    "scenario": scenario,
                    "data_per": data_per,
                    "quality_tests": "34/34",
                    "publication": publication,
                }

            except Exception as error:

                summary = {
                    "status": "failed",
                    "run_id": run_id,
                    "scenario": scenario,
                    "data_per": data_per,
                    "error": str(error),
                    "serving_available": (
                        SERVING.exists()
                    ),
                    "publication": "blocked",
                }

            summary["duration_seconds"] = round(
                time.monotonic() - started, 2
            )

            summary["finished_at"] = (
                datetime.now(timezone.utc)
                .isoformat()
            )

            print("\n===== PIPELINE SUMMARY =====")
            print(json.dumps(summary, indent=2))

            with (
                RUNTIME / "pipeline_history.jsonl"
            ).open("a") as file:

                file.write(
                    json.dumps(summary) + "\n"
                )

            return summary


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--scenario",
        choices=["normal", "telat", "rusak"],
        default="normal"
    )

    args = parser.parse_args()
    result = run_pipeline(args.scenario)

    sys.exit(
        0 if result["status"] == "success" else 1
    )
