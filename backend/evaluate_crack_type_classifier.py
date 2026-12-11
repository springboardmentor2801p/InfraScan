from pathlib import Path
import numpy as np
import pandas as pd
import tensorflow as tf

from sklearn.metrics import (
    classification_report,
    multilabel_confusion_matrix,
    roc_auc_score
)

CSV_PATH = Path(r"D:\infrascan\datasets\crack_type\crack_type_dataset.csv")
MODEL_PATH = Path(r"D:\infrascan\models\crack_type\crack_type_mobilenetv2.keras")
OUTPUT_DIR = Path(r"D:\infrascan\models\crack_type\evaluation")

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

CLASSES = ["longitudinal", "transverse", "alligator"]
IMAGE_SIZE = (224, 224)
BATCH_SIZE = 16

df = pd.read_csv(CSV_PATH)
val_df = df[df["split"] == "val"].copy()

def load_image(path):
    image = tf.io.read_file(path)
    image = tf.io.decode_image(
        image, channels=3, expand_animations=False
    )
    image.set_shape([None, None, 3])
    image = tf.image.resize(image, IMAGE_SIZE)
    image = tf.keras.applications.mobilenet_v2.preprocess_input(image)
    return image

dataset = tf.data.Dataset.from_tensor_slices(
    val_df["image_path"].values
)

dataset = dataset.map(
    load_image,
    num_parallel_calls=tf.data.AUTOTUNE
).batch(BATCH_SIZE).prefetch(tf.data.AUTOTUNE)

model = tf.keras.models.load_model(MODEL_PATH)

y_true = val_df[CLASSES].values.astype(int)
y_prob = model.predict(dataset)
y_pred = (y_prob >= 0.5).astype(int)

print("\nCLASSIFICATION REPORT")
report = classification_report(
    y_true,
    y_pred,
    target_names=CLASSES,
    zero_division=0
)
print(report)

print("\nMULTILABEL CONFUSION MATRICES")
print(multilabel_confusion_matrix(y_true, y_pred))

print("\nPER-CLASS AUC")
for i, name in enumerate(CLASSES):
    auc = roc_auc_score(y_true[:, i], y_prob[:, i])
    print(f"{name}: {auc:.4f}")

pd.DataFrame({
    "image_path": val_df["image_path"].values,
    **{
        f"actual_{name}": y_true[:, i]
        for i, name in enumerate(CLASSES)
    },
    **{
        f"predicted_{name}": y_pred[:, i]
        for i, name in enumerate(CLASSES)
    },
    **{
        f"probability_{name}": y_prob[:, i]
        for i, name in enumerate(CLASSES)
    }
}).to_csv(OUTPUT_DIR / "crack_type_predictions.csv", index=False)

print("\nEvaluation saved to:", OUTPUT_DIR)