from pathlib import Path
import pandas as pd
import numpy as np
import tensorflow as tf

from tensorflow.keras.applications import MobileNetV2
from tensorflow.keras.applications.mobilenet_v2 import preprocess_input
from tensorflow.keras.layers import Input, GlobalAveragePooling2D, Dropout, Dense
from tensorflow.keras.models import Model
from tensorflow.keras.callbacks import ModelCheckpoint, EarlyStopping

# Paths
CSV_PATH = Path(r"D:\infrascan\datasets\crack_type\crack_type_dataset.csv")
MODEL_DIR = Path(r"D:\infrascan\models\crack_type")
MODEL_DIR.mkdir(parents=True, exist_ok=True)

# Settings
IMAGE_SIZE = (224, 224)
BATCH_SIZE = 16
EPOCHS = 5

CLASSES = ["longitudinal", "transverse", "alligator"]

# Load dataset
df = pd.read_csv(CSV_PATH)

train_df = df[df["split"] == "train"].copy()
val_df = df[df["split"] == "val"].copy()

# Image loading
def load_image(path, labels):
    image = tf.io.read_file(path)
    image = tf.io.decode_image(image, channels=3, expand_animations=False)
    image.set_shape([None, None, 3])

    image = tf.image.resize(image, IMAGE_SIZE)
    image = preprocess_input(image)

    return image, labels

def create_dataset(dataframe, shuffle=False):
    paths = dataframe["image_path"].values
    labels = dataframe[CLASSES].values.astype("float32")

    dataset = tf.data.Dataset.from_tensor_slices((paths, labels))

    if shuffle:
        dataset = dataset.shuffle(
            buffer_size=len(dataframe),
            seed=42
        )

    dataset = dataset.map(
        load_image,
        num_parallel_calls=tf.data.AUTOTUNE
    )

    return dataset.batch(BATCH_SIZE).prefetch(tf.data.AUTOTUNE)

train_ds = create_dataset(train_df, shuffle=True)
val_ds = create_dataset(val_df)

# MobileNetV2 feature extractor
base_model = MobileNetV2(
    weights="imagenet",
    include_top=False,
    input_shape=(224, 224, 3)
)

base_model.trainable = False

inputs = Input(shape=(224, 224, 3))

x = base_model(inputs, training=False)
x = GlobalAveragePooling2D()(x)
x = Dropout(0.3)(x)

outputs = Dense(
    len(CLASSES),
    activation="sigmoid"
)(x)

model = Model(inputs, outputs)

model.compile(
    optimizer=tf.keras.optimizers.Adam(learning_rate=0.001),
    loss="binary_crossentropy",
    metrics=[
        tf.keras.metrics.BinaryAccuracy(name="binary_accuracy"),
        tf.keras.metrics.AUC(name="auc", multi_label=True)
    ]
)

model.summary()

# Save best model
checkpoint = ModelCheckpoint(
    MODEL_DIR / "crack_type_mobilenetv2.keras",
    monitor="val_loss",
    save_best_only=True
)

early_stop = EarlyStopping(
    monitor="val_loss",
    patience=2,
    restore_best_weights=True
)

# Train
history = model.fit(
    train_ds,
    validation_data=val_ds,
    epochs=EPOCHS,
    callbacks=[checkpoint, early_stop]
)

pd.DataFrame(history.history).to_csv(
    MODEL_DIR / "training_history.csv",
    index=False
)

print("\nCrack-type classifier training completed!")
print("Model:", MODEL_DIR / "crack_type_mobilenetv2.keras")