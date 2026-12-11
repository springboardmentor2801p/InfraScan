import pandas as pd

path = r"D:\infrascan\datasets\crack_type\crack_type_dataset.csv"

df = pd.read_csv(path)

classes = ["longitudinal", "transverse", "alligator"]

print("CRACK TYPE DISTRIBUTION BY SPLIT")
print()

for split in ["train", "val"]:
    subset = df[df["split"] == split]

    print(f"\n{split.upper()} IMAGES: {len(subset)}")

    for name in classes:
        print(f"{name}: {subset[name].sum()}")

    print(
        "No selected crack:",
        (subset[classes].sum(axis=1) == 0).sum()
    )

    print(
        "Multiple crack types:",
        (subset[classes].sum(axis=1) > 1).sum()
    )

print("\nDuplicate image paths:", df["image_path"].duplicated().sum())