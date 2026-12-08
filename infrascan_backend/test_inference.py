from classifier_service import screening_engine
from detector_service import distress_detector
from pathlib import Path

# Test on the sample image that previously produced the false positive
sample_img = Path(r"C:\Users\shubh\OneDrive\Desktop\Infrascan\Rda200\India\train\images\India_000172.jpg")
if not sample_img.exists():
    sample_img = list(Path("uploads/raw").glob("*.*"))[0]

print("=" * 60)
print(f"TESTING FINE-TUNED AI PIPELINE ON: {sample_img.name}")
print("=" * 60)

# 1. Tier-1 Screening
screening = screening_engine.predict(str(sample_img))
print(f"[Tier-1 Screening] Result: {screening['prediction']} | Confidence: {screening['confidence']*100:.2f}%")

# 2. Tier-2 Detection
detections = distress_detector.detect_defects(str(sample_img))
print(f"[Tier-2 Detection] Defects Found: {len(detections)}")
for idx, d in enumerate(detections, 1):
    print(f"  {idx}. Class: {d['defect_type']:<24} | Conf: {d['confidence_score']*100:.2f}% | Severity: {d['severity']}")
print("=" * 60)