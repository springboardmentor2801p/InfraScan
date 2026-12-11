
import os
import pandas as pd

# Input and output paths
INPUT_FILE = (
    r"D:\infrascan\models\crack_geometry"
    r"\crack_geometry_results.csv"
)

OUTPUT_DIR = r"D:\infrascan\models\crack_severity"
os.makedirs(OUTPUT_DIR, exist_ok=True)

OUTPUT_FILE = os.path.join(
    OUTPUT_DIR,
    "crack_severity_results.csv"
)

# Load geometry measurements
df = pd.read_csv(INPUT_FILE)

# Experimental classification rules
def classify_severity(row):

    area = row["crack_area_pixels"]
    width = row["average_width_pixels"]
    length = row["crack_length_pixels"]

    # No detected crack
    if area == 0 or length == 0:
        return "No Detected Crack"

    # Experimental categories
    if width >= 10 or area >= 7000:
        return "High"

    elif width >= 5 or area >= 2500:
        return "Moderate"

    else:
        return "Low"


# Apply classification
df["severity"] = df.apply(
    classify_severity,
    axis=1
)

# Save results
df.to_csv(OUTPUT_FILE, index=False)

# Display summary
print("\n========== CRACK SEVERITY RESULTS ==========")

print("\nSeverity distribution:")
print(df["severity"].value_counts().to_string())

print("\nTotal images:", len(df))

print("\nResults saved to:")
print(OUTPUT_FILE)
