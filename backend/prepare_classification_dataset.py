import csv
import random
from pathlib import Path

# SDNET2018 bridge deck dataset
DATASET = Path(
    r"D:\DATA_Maguire_20180517_ALL\DATA_Maguire_20180517_ALL\SDNET2018\D"
)

CRACKED = DATASET / "CD"
UNCRACKED = DATASET / "UD"

OUTPUT_DIR = Path(r"D:\infrascan\datasets\classification")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

random.seed(42)

# Collect image paths
cracked_images = list(CRACKED.glob("*.jpg"))
uncracked_images = list(UNCRACKED.glob("*.jpg"))

# Select equal numbers from both classes
count = min(len(cracked_images), len(uncracked_images))

selected_cracked = random.sample(cracked_images, count)
selected_uncracked = random.sample(uncracked_images, count)

# Create labeled records
records = []

for image in selected_cracked:
    records.append([str(image), 1, "cracked"])

for image in selected_uncracked:
    records.append([str(image), 0, "uncracked"])

# Shuffle records
random.shuffle(records)

# Save CSV
csv_path = OUTPUT_DIR / "sdnet2018_classification.csv"

with open(csv_path, "w", newline="") as file:
    writer = csv.writer(file)
    writer.writerow(["image_path", "label", "class_name"])
    writer.writerows(records)

print("Dataset preparation successful!")
print("Cracked images:", len(selected_cracked))
print("Uncracked images:", len(selected_uncracked))
print("Total images:", len(records))
print("CSV saved at:", csv_path)