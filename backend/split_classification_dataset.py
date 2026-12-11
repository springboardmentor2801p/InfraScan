
import csv
import random
from pathlib import Path

random.seed(42)

# Dataset paths
dataset_dir = Path(r"D:\infrascan\datasets\classification")

input_file = dataset_dir / "sdnet2018_classification.csv"

# Read CSV
with open(input_file, "r", newline="") as file:
    reader = csv.DictReader(file)
    records = list(reader)

# Separate classes
cracked = [row for row in records if row["label"] == "1"]
uncracked = [row for row in records if row["label"] == "0"]

# Shuffle each class separately
random.shuffle(cracked)
random.shuffle(uncracked)


def split_class(data):
    total = len(data)

    train_end = int(total * 0.70)
    val_end = int(total * 0.85)

    return (
        data[:train_end],
        data[train_end:val_end],
        data[val_end:]
    )


# Split both classes
cr_train, cr_val, cr_test = split_class(cracked)
un_train, un_val, un_test = split_class(uncracked)

# Combine classes
train = cr_train + un_train
validation = cr_val + un_val
test = cr_test + un_test

# Shuffle combined datasets
random.shuffle(train)
random.shuffle(validation)
random.shuffle(test)


def save_csv(filename, data):
    with open(dataset_dir / filename, "w", newline="") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=["image_path", "label", "class_name"]
        )
        writer.writeheader()
        writer.writerows(data)


save_csv("train.csv", train)
save_csv("validation.csv", validation)
save_csv("test.csv", test)

print("Dataset splitting successful!")
print("Training:", len(train))
print("Validation:", len(validation))
print("Testing:", len(test))

print("\nFiles saved in:", dataset_dir)