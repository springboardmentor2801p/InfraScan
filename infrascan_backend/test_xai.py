from pathlib import Path
from xai_explainer import xai_engine

print("=" * 70)
print("INFRASCAN: TESTING EXPLAINABLE AI (GRAD-CAM) ENGINE")
print("=" * 70)

# Select a sample positive crack image
sample_dir = Path(r"C:\Users\shubh\OneDrive\Desktop\Infrascan\Concrete Crack Images for Classification\Positive")
if not sample_dir.exists():
    sample_dir = Path("uploads/raw")

test_image = list(sample_dir.glob("*.jpg"))[0]
out_heatmap = "test_gradcam_output.jpg"

print(f"Generating Grad-CAM attribution heatmap for: {test_image.name}")

result = xai_engine.generate_heatmap(
    image_path=str(test_image),
    output_path=out_heatmap,
    target_class=1  # Cracked_Concrete
)

print(f"Target Class       : {result['target_class_evaluated']}")
print(f"Model Confidence   : {result['class_probability'] * 100:.2f}%")
print(f"Peak Saliency      : {result['max_attribution_intensity']}")
print(f"Heatmap Output     : {result['xai_output_path']}")

assert Path(out_heatmap).exists(), "Grad-CAM image was not created on disk."
assert result["class_probability"] > 0.0, "Probability must be positive."

print("\n" + "=" * 70)
print("[VERIFIED] Grad-CAM Explainable AI generation operational.")
print("=" * 70)