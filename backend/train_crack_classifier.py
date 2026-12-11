import tensorflow as tf
import pandas as pd
from pathlib import Path

# ----------------------------------
# 1. Limit CPU threads
# ----------------------------------

tf.config.threading.set_intra_op_parallelism_threads(2)
tf.config.threading.set_inter_op_parallelism_threads(2)


# ----------------------------------
# 2. Project paths and settings
# ----------------------------------

DATA_DIR = Path(r"D:\infrascan\datasets\classification")
MODEL_DIR = Path(r"D:\infrascan\models")

MODEL_DIR.mkdir(parents=True, exist_ok=True)

IMAGE_SIZE = (224, 224)
BATCH_SIZE = 8
EPOCHS = 5


# ----------------------------------
# 3. Load CSV files
# ----------------------------------

train_df = pd.read_csv(DATA_DIR / "train.csv")
val_df = pd.read_csv(DATA_DIR / "validation.csv")
test_df = pd.read_csv(DATA_DIR / "test.csv")

print("Training images:", len(train_df))
print("Validation images:", len(val_df))
print("Testing images:", len(test_df))


# ----------------------------------
# 4. Load and preprocess images
# ----------------------------------

def load_image(path, label):

    image = tf.io.read_file(path)

    image = tf.io.decode_jpeg(
        image,
        channels=3
    )

    image = tf.image.resize(
        image,
        IMAGE_SIZE
    )

    image = image / 255.0

    return image, tf.cast(label, tf.float32)


# ----------------------------------
# 5. Create TensorFlow datasets
# ----------------------------------

def create_dataset(dataframe, training=False):

    dataset = tf.data.Dataset.from_tensor_slices(
        (
            dataframe["image_path"].values,
            dataframe["label"].values
        )
    )

    dataset = dataset.map(
        load_image,
        num_parallel_calls=2
    )

    if training:
        dataset = dataset.shuffle(500)

    dataset = dataset.batch(BATCH_SIZE)

    dataset = dataset.prefetch(1)

    return dataset


train_ds = create_dataset(
    train_df,
    training=True
)

val_ds = create_dataset(val_df)

test_ds = create_dataset(test_df)


# ----------------------------------
# 6. Build CNN classification model
# ----------------------------------

model = tf.keras.Sequential([

    tf.keras.layers.Input(
        shape=(224, 224, 3)
    ),

    tf.keras.layers.Conv2D(
        32,
        3,
        activation="relu"
    ),

    tf.keras.layers.MaxPooling2D(),

    tf.keras.layers.Conv2D(
        64,
        3,
        activation="relu"
    ),

    tf.keras.layers.MaxPooling2D(),

    tf.keras.layers.Conv2D(
        128,
        3,
        activation="relu"
    ),

    tf.keras.layers.MaxPooling2D(),

    tf.keras.layers.GlobalAveragePooling2D(),

    tf.keras.layers.Dense(
        64,
        activation="relu"
    ),

    tf.keras.layers.Dropout(0.5),

    tf.keras.layers.Dense(
        1,
        activation="sigmoid"
    )
])


# ----------------------------------
# 7. Compile model
# ----------------------------------

model.compile(
    optimizer="adam",
    loss="binary_crossentropy",
    metrics=["accuracy"]
)

print("\nCNN Model Summary:")

model.summary()


# ----------------------------------
# 8. Train model
# ----------------------------------

print("\nStarting CNN training...\n")

history = model.fit(
    train_ds,
    validation_data=val_ds,
    epochs=EPOCHS
)


# ----------------------------------
# 9. Evaluate model
# ----------------------------------

print("\nEvaluating model on test dataset...\n")

loss, accuracy = model.evaluate(test_ds)

print("\nTest Results")
print("----------------------")
print("Test Loss:", loss)
print("Test Accuracy:", accuracy)


# ----------------------------------
# 10. Save trained model
# ----------------------------------

model_path = MODEL_DIR / "crack_classifier.keras"

model.save(model_path)

print("\nModel saved successfully!")
print("Location:", model_path)
