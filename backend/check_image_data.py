import tensorflow as tf
import pandas as pd
from pathlib import Path

DATA_DIR = Path(r"D:\infrascan\datasets\classification")

df = pd.read_csv(DATA_DIR / "train.csv")

for label in [0, 1]:
    row = df[df["label"] == label].iloc[0]

    image = tf.io.read_file(row["image_path"])
    image = tf.io.decode_jpeg(image, channels=3)
    image = tf.image.resize(image, (224, 224))
    image = image / 255.0

    print("\nLabel:", label)
    print("Image:", row["image_path"])
    print("Shape:", image.shape)
    print("Minimum:", float(tf.reduce_min(image)))
    print("Maximum:", float(tf.reduce_max(image)))
    print("Mean:", float(tf.reduce_mean(image)))