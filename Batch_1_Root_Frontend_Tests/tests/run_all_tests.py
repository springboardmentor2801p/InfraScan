"""
InfraScan Comprehensive Master Test Runner
Executes all unit, integration, model inference, and regulatory workflow tests.
Generates a structured report verifying 100% test execution.
"""

import sys
import time
import subprocess
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
TESTS_DIR = ROOT_DIR / "tests"
BACKEND_DIR = ROOT_DIR / "backend"

TEST_SCRIPTS = [
    ("Image Quality Assessment", TESTS_DIR / "test_image_quality.py"),
    ("Image Preprocessing Pipeline", TESTS_DIR / "test_preprocessing.py"),
    ("Forensic Geometry & Calibration", TESTS_DIR / "test_geometry_and_calibration.py"),
    ("GPS Coordinate Validation & Integrity", TESTS_DIR / "test_coordinate_validation.py"),
    ("YOLOv8 Detection Pipeline", TESTS_DIR / "test_yolo_detection.py"),
    ("RDD2022 Multi-Class Damage Detection", TESTS_DIR / "test_rdd2022_detection.py"),
    ("Asset-Aware Multi-Infrastructure Inference", TESTS_DIR / "test_asset_aware_inference.py"),
    ("Inference Diversity & Non-Hardcoding Audit", TESTS_DIR / "test_real_inference_diversity.py"),
    ("Comprehensive Milestone 1 & 2 Suite", BACKEND_DIR / "test_full_m1_m2_verification.py"),
    ("REST API & Health Endpoints", BACKEND_DIR / "test_api.py"),
    ("End-to-End Workflow & Persistence", BACKEND_DIR / "test_integration_flow.py"),
    ("Persona RBAC & Separation Audit", BACKEND_DIR / "test_phase3_audit_rbac_dataflow.py"),
    ("Milestone 3 Verification & Gap Audit", TESTS_DIR / "test_milestone3_suite.py"),
    ("Optional InfraBot Assistant", TESTS_DIR / "test_infrabot.py"),
]


def run_master_suite():
    print("=" * 80)
    print("INFRASCAN MASTER VERIFICATION SUITE — MILESTONE 1 & MILESTONE 2")
    print(f"Working Directory: {ROOT_DIR}")
    print(f"Timestamp: {time.strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 80)

    results = []
    total_start = time.time()

    for name, script_path in TEST_SCRIPTS:
        print(f"\n[EXEC] Running Test Suite: {name} ...")
        t0 = time.time()
        try:
            cmd = [sys.executable, "-u", str(script_path)]
            proc = subprocess.run(
                cmd,
                cwd=str(ROOT_DIR),
                capture_output=True,
                text=True,
                timeout=180
            )
            elapsed = time.time() - t0
            if proc.returncode == 0:
                print(f"[PASS] {name} ({elapsed:.2f}s)")
                # Print indented key lines from stdout
                lines = proc.stdout.strip().split("\n")
                summary_lines = [l for l in lines if "[PASS]" in l or "100%" in l or "VERIFIED" in l]
                for l in summary_lines[:5]:
                    print(f"       {l.strip()}")
                results.append((name, "PASSED", elapsed, None))
            else:
                print(f"[FAIL] {name} ({elapsed:.2f}s) - Exit code {proc.returncode}")
                print(proc.stderr[:500] if proc.stderr else proc.stdout[-500:])
                results.append((name, "FAILED", elapsed, proc.stderr or proc.stdout))
        except Exception as e:
            elapsed = time.time() - t0
            print(f"[ERROR] {name} exception: {e}")
            results.append((name, "ERROR", elapsed, str(e)))

    total_time = time.time() - total_start

    print("\n" + "=" * 80)
    print("MASTER TEST EXECUTION SUMMARY")
    print("=" * 80)
    passed_count = sum(1 for r in results if r[1] == "PASSED")
    total_count = len(results)

    for name, status, elapsed, err in results:
        status_str = f"[{status}]".ljust(10)
        print(f"{status_str} {name.ljust(45)} ({elapsed:.2f}s)")

    print("-" * 80)
    print(f"Total Suites Executed: {total_count} | Passed: {passed_count} | Failed: {total_count - passed_count}")
    print(f"Total Execution Time: {total_time:.2f} seconds")
    print("=" * 80)

    if passed_count == total_count:
        print("\nALL VERIFICATION SUITES COMPLETED WITH 100% SUCCESS!")
        return 0
    else:
        print("\nSOME SUITES FAILED.")
        return 1


if __name__ == "__main__":
    sys.exit(run_master_suite())
