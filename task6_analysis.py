
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt

ROOT = Path(r"C:\InfraScan")
OUT = ROOT / "eda_results" / "task6"
OUT.mkdir(parents=True, exist_ok=True)

# RDD2022: previously counted annotations
class_counts = {
    0: 26016,
    1: 11830,
    2: 10617,
    3: 10705,
    4: 6544
}

total = sum(class_counts.values())

df = pd.DataFrame({
    "Class_ID": list(class_counts.keys()),
    "Annotation_Count": list(class_counts.values())
})
df["Percentage"] = (
    df["Annotation_Count"] / total * 100
).round(2)

df.to_csv(OUT / "rdd2022_class_distribution.csv",
          index=False)

plt.figure(figsize=(8, 5))
plt.bar(df["Class_ID"].astype(str), df["Annotation_Count"])
plt.xlabel("Class ID")
plt.ylabel("Annotation Count")
plt.title("RDD2022 Defect Class Distribution")
plt.tight_layout()
plt.savefig(OUT / "rdd2022_class_distribution.png", dpi=200)
plt.close()

# SDNET2018: previously counted folder distribution
sdnet_counts = {
    "W": 18138,
    "P": 24334,
    "D": 13620
}

sdnet = pd.DataFrame({
    "Category": list(sdnet_counts.keys()),
    "Image_Count": list(sdnet_counts.values())
})
sdnet["Percentage"] = (
    sdnet["Image_Count"] / sum(sdnet_counts.values()) * 100
).round(2)

sdnet.to_csv(OUT / "sdnet2018_category_distribution.csv",
             index=False)

plt.figure(figsize=(8, 5))
plt.bar(sdnet["Category"], sdnet["Image_Count"])
plt.xlabel("Category Folder")
plt.ylabel("Image Count")
plt.title("SDNET2018 Category Distribution")
plt.tight_layout()
plt.savefig(OUT / "sdnet2018_category_distribution.png", dpi=200)
plt.close()

print("Task 6 analysis completed.")
print("\nRDD2022 class distribution:")
print(df.to_string(index=False))
print("\nSDNET2018 category distribution:")
print(sdnet.to_string(index=False))
print(f"\nOutput folder: {OUT}")
