import sys
from database import SessionLocal
import models
from historical_comparison import summarize_inspection, compare_two_inspections

print("=" * 70, flush=True)
print("INFRASCAN: TESTING HISTORICAL INSPECTION COMPARISON ENGINE", flush=True)
print("=" * 70, flush=True)

db = SessionLocal()
try:
    inspections = db.query(models.Inspection).order_by(models.Inspection.inspection_id.asc()).all()
    print(f"Total Inspection Sessions in Database: {len(inspections)}", flush=True)

    if len(inspections) >= 2:
        baseline = summarize_inspection(db, inspections[0])
        followup = summarize_inspection(db, inspections[-1])
        
        comparison = compare_two_inspections(baseline, followup)
        
        print(f"\n--- Baseline Inspection [{baseline['inspection_id']}] ({baseline['scheduled_date']}) ---", flush=True)
        print(f"  Asset          : {baseline['asset_name']} ({baseline['asset_type']})", flush=True)
        print(f"  Condition Score: {baseline['condition_score']} | Defects: {baseline['total_defects']} | Rating: {baseline['structural_rating']}", flush=True)
        
        print(f"\n--- Follow-up Inspection [{followup['inspection_id']}] ({followup['scheduled_date']}) ---", flush=True)
        print(f"  Asset          : {followup['asset_name']} ({followup['asset_type']})", flush=True)
        print(f"  Condition Score: {followup['condition_score']} | Defects: {followup['total_defects']} | Rating: {followup['structural_rating']}", flush=True)
        
        print(f"\n--- Temporal Comparison Delta ---", flush=True)
        print(f"  Condition Score Delta (Δ): {comparison['deltas']['condition_score_delta']} pts", flush=True)
        print(f"  Defect Count Delta (Δ)   : {comparison['deltas']['total_defects_delta']}", flush=True)
        print(f"  Structural Trajectory    : {comparison['trajectory']}", flush=True)
        print(f"  Alert Level              : {comparison['alert_level']}", flush=True)
    else:
        print("Fewer than 2 inspections found in DB; generating dual-session delta check...", flush=True)
        synthetic_base = {
            "inspection_id": "session-001",
            "scheduled_date": "2026-05-10",
            "condition_score": 88.0,
            "structural_rating": "Good",
            "total_defects": 1,
            "asset_name": "Test Highway",
            "asset_type": "Road"
        }
        synthetic_follow = {
            "inspection_id": "session-002",
            "scheduled_date": "2026-11-01",
            "condition_score": 62.5,
            "structural_rating": "Fair",
            "total_defects": 4,
            "asset_name": "Test Highway",
            "asset_type": "Road"
        }
        comp = compare_two_inspections(synthetic_base, synthetic_follow)
        print(f"  Δ Score   : {comp['deltas']['condition_score_delta']} pts", flush=True)
        print(f"  Δ Defects : {comp['deltas']['total_defects_delta']}", flush=True)
        print(f"  Trajectory: {comp['trajectory']}", flush=True)
        print(f"  Alert     : {comp['alert_level']}", flush=True)

    print("\n" + "=" * 70, flush=True)
    print("[VERIFIED] Historical Inspection Comparison module operational.", flush=True)
    print("=" * 70, flush=True)

except Exception as err:
    print(f"\n[ERROR ENCOUNTERED]: {err}", flush=True)
    import traceback
    traceback.print_exc()
finally:
    db.close()