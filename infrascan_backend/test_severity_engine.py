from damage_severity_engine import severity_engine

print("=" * 70)
print("INFRASCAN: TESTING DAMAGE SEVERITY & CONDITION INDEX ENGINE")
print("=" * 70)

# Case 1: Pristine Surface
clean_case = severity_engine.evaluate_inspection(
    asset_type="Bridge",
    detections=[],
    screening={"is_defective": False, "confidence": 0.88},
    geometry={"crack_detected": False}
)
print(f"Case 1 (Sound): Score: {clean_case['condition_index']} ({clean_case['condition_index_name']}) | Rating: {clean_case['structural_rating']}")
print(f"  --> Action: {clean_case['recommended_action']}")

# Case 2: Severe Alligator Crack + Deep Pothole (Like our test road sample)
damaged_case = severity_engine.evaluate_inspection(
    asset_type="Road",
    detections=[
        {"defect_type": "D20_Alligator_Crack", "confidence_score": 0.45, "severity": "Critical"},
        {"defect_type": "D20_Alligator_Crack", "confidence_score": 0.27, "severity": "Severe"}
    ],
    screening={"is_defective": True, "confidence": 0.82},
    geometry={"crack_detected": True, "max_width_mm": 87.17, "length_mm": 4076.5}
)
print(f"\nCase 2 (Damaged): Score: {damaged_case['condition_index']} ({damaged_case['condition_index_name']}) | Rating: {damaged_case['structural_rating']}")
print(f"  --> Action: {damaged_case['recommended_action']}")
print(f"  --> Deduct Breakdown: {damaged_case['defect_contributions']}")

assert clean_case["condition_index"] == 100.0, "Pristine case deduction failed"
assert damaged_case["priority_level"] >= 4, "Damaged case priority score too low"

print("\n" + "=" * 70)
print("[VERIFIED] ASTM D6433 Damage Severity Assessment Engine operational.")
print("=" * 70)