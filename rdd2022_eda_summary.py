
import os
import csv
import matplotlib.pyplot as plt

OUT = r"D:\InfraScan\results\RDD2022"
os.makedirs(OUT, exist_ok=True)

data = {
    "India": {
        "training_images": 7706,
        "test_images": 1959,
        "objects": {
            "D00": 1555, "D01": 179, "D0w0": 1,
            "D10": 68, "D11": 45, "D20": 2021,
            "D40": 3187, "D43": 57, "D44": 1062, "D50": 28
        }
    },
    "Japan": {
        "training_images": 10506,
        "test_images": 2627,
        "objects": {
            "D00": 4049, "D10": 3979, "D20": 6199,
            "D40": 2243, "D43": 736, "D44": 3995, "D50": 3553
        }
    }
}

# Save dataset summary
with open(os.path.join(OUT, "dataset_summary.csv"), "w", newline="") as f:
    writer = csv.writer(f)
    writer.writerow(["Country", "Training Images", "Test Images"])
    for country, values in data.items():
        writer.writerow([
            country, values["training_images"], values["test_images"]
        ])

# Save class distribution
classes = sorted(set().union(
    *(values["objects"].keys() for values in data.values())
))

with open(os.path.join(OUT, "class_distribution.csv"), "w", newline="") as f:
    writer = csv.writer(f)
    writer.writerow(["Class", "India Objects", "Japan Objects"])
    for cls in classes:
        writer.writerow([
            cls,
            data["India"]["objects"].get(cls, 0),
            data["Japan"]["objects"].get(cls, 0)
        ])

# Plot combined class distribution
totals = {
    cls: sum(values["objects"].get(cls, 0) for values in data.values())
    for cls in classes
}

plt.figure(figsize=(10, 6))
plt.bar(totals.keys(), totals.values())
plt.title("RDD2022 India + Japan: Annotated Objects by Class")
plt.xlabel("Damage Class")
plt.ylabel("Number of Annotated Objects")
plt.tight_layout()
plt.savefig(os.path.join(OUT, "combined_class_distribution.png"), dpi=150)
plt.close()

# Write a text report
with open(os.path.join(OUT, "EDA_report.txt"), "w") as f:
    f.write("InfraScan - RDD2022 EDA Summary\n")
    f.write("=" * 40 + "\n\n")
    for country, values in data.items():
        f.write(f"{country}\n")
        f.write(f"Training images: {values['training_images']}\n")
        f.write(f"Test images: {values['test_images']}\n")
        f.write(f"Annotated objects: {sum(values['objects'].values())}\n\n")
    f.write("Note: Japan bounding boxes were validated on a 100-file sample.\n")
    f.write("India bounding boxes were validated across all annotated objects.\n")

print("EDA summary created successfully.")
print("Output folder:", OUT)
