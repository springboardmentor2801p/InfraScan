import pandas as pd
import matplotlib.pyplot as plt
from PIL import Image
from pathlib import Path

DATA_DIR = Path(r"D:\infrascan\datasets\classification")

df = pd.read_csv(DATA_DIR / "train.csv")

cracked = df[df["label"] == 1].sample(5, random_state=42)
uncracked = df[df["label"] == 0].sample(5, random_state=42)

samples = pd.concat([cracked, uncracked])

fig, axes = plt.subplots(2, 5, figsize=(15, 7))

for ax, (_, row) in zip(axes.flat, samples.iterrows()):
    image = Image.open(row["image_path"]).convert("RGB")

    ax.imshow(image)
    label = "CRACKED" if row["label"] == 1 else "UNCRACKED"
    ax.set_title(label)
    ax.axis("off")

plt.tight_layout()
plt.show()