import tensorflow as tf
import pandas as pd
import numpy as np

from pathlib import Path
from sklearn.metrics import (
    confusion_matrix,
    classification_report,
    accuracy_score
)

# Paths
DATA_DIR = Path(r"D:\infrascan\datasets\classification")
MODEL_PATH = Path(
    r"D:\infrascan\models\mobilenetv2_crack_classifier.keras"
)

IMAGE_SIZE = (224, 224)
BATCH_SIZE = 8

# Load test dataset
test_df = pd.read_csv(DATA_DIR / "test.csv")

def load_image(path, label):
    image = tf.io.read_file(path)
    image = tf.io.decode_jpeg(image, channels=3)
    image = tf.image.resize(image, IMAGE_SIZE)

    image = tf.keras.applications.mobilenet_v2.preprocess_input(
        image
    )

    return image, tf.cast(label, tf.float32)


test_ds = tf.data.Dataset.from_tensor_slices(
    (
        test_df["image_path"].values,
        test_df["label"].values
    )
)

test_ds = test_ds.map(load_image, num_parallel_calls=2)
test_ds = test_ds.batch(BATCH_SIZE).prefetch(1)

# Load trained model
model = tf.keras.models.load_model(MODEL_PATH)

# Generate predictions
probabilities = model.predict(test_ds)

predictions = (probabilities.flatten() >= 0.5).astype(int)

actual = test_df["label"].values

# Confusion matrix
cm = confusion_matrix(actual, predictions)

print("\nCONFUSION MATRIX")
print("----------------")
print(cm)

# Classification report
print("\nCLASSIFICATION REPORT")
print("---------------------")

print(
    classification_report(
        actual,
        predictions,
        target_names=["Uncracked", "Cracked"],
        digits=4
    )
)

print(
    "\nOverall Accuracy:",
    accuracy_score(actual, predictions)
)

# Save report
report = classification_report(
    actual,
    predictions,
    target_names=["Uncracked", "Cracked"],
    digits=4
)

output_path = Path(
    r"D:\infrascan\models\classification_evaluation.txt"
)

with open(output_path, "w") as file:
    file.write("MobileNetV2 Classification Evaluation\n")
    file.write("=====================================\n\n")
    file.write("Confusion Matrix:\n")
    file.write(str(cm))
    file.write("\n\n")
    file.write(report)

print("\nEvaluation report saved:")
print(output_path)