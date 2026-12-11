import tensorflow as tf
import pandas as pd
from pathlib import Path

tf.config.threading.set_intra_op_parallelism_threads(2)
tf.config.threading.set_inter_op_parallelism_threads(2)

DATA_DIR = Path(r"D:\infrascan\datasets\classification")
IMAGE_SIZE = (128, 128)
BATCH_SIZE = 8

df = pd.read_csv(DATA_DIR / "train.csv")

# Select a small, balanced sample
cracked = df[df["label"] == 1].head(32)
uncracked = df[df["label"] == 0].head(32)

small_df = pd.concat([cracked, uncracked]).sample(
    frac=1, random_state=42
)

def load_image(path, label):
    image = tf.io.read_file(path)
    image = tf.io.decode_jpeg(image, channels=3)
    image = tf.image.resize(image, IMAGE_SIZE)
    image = image / 255.0
    return image, tf.cast(label, tf.float32)

ds = tf.data.Dataset.from_tensor_slices(
    (small_df["image_path"].values, small_df["label"].values)
)

ds = ds.map(load_image, num_parallel_calls=2)
ds = ds.batch(BATCH_SIZE)

model = tf.keras.Sequential([
    tf.keras.layers.Input(shape=(128, 128, 3)),
    tf.keras.layers.Conv2D(32, 3, activation="relu"),
    tf.keras.layers.MaxPooling2D(),
    tf.keras.layers.Conv2D(64, 3, activation="relu"),
    tf.keras.layers.MaxPooling2D(),
    tf.keras.layers.GlobalAveragePooling2D(),
    tf.keras.layers.Dense(64, activation="relu"),
    tf.keras.layers.Dense(1, activation="sigmoid")
])

model.compile(
    optimizer=tf.keras.optimizers.Adam(0.001),
    loss="binary_crossentropy",
    metrics=["accuracy"]
)

model.fit(ds, epochs=30)

predictions = model.predict(ds).flatten()

results = pd.DataFrame({
    "Actual": small_df["label"].values,
    "Probability": predictions
})

results["Predicted"] = (
    results["Probability"] >= 0.5
).astype(int)

print("\nPrediction comparison:")
print(results.to_string(index=False))

print("\nAverage probability by actual class:")
print(results.groupby("Actual")["Probability"].mean())

print("\nAccuracy by actual class:")
print(
    results.groupby("Actual").apply(
        lambda x: (x["Predicted"] == x["Actual"]).mean()
    )
)