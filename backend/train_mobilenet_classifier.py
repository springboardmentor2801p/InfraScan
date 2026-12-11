import tensorflow as tf
import pandas as pd
from pathlib import Path

# Limit CPU usage
tf.config.threading.set_intra_op_parallelism_threads(2)
tf.config.threading.set_inter_op_parallelism_threads(2)

# Project paths
DATA_DIR = Path(r"D:\infrascan\datasets\classification")
MODEL_DIR = Path(r"D:\infrascan\models")
MODEL_DIR.mkdir(parents=True, exist_ok=True)

IMAGE_SIZE = (224, 224)
BATCH_SIZE = 8
EPOCHS = 5

# Load CSV files
train_df = pd.read_csv(DATA_DIR / "train.csv")
val_df = pd.read_csv(DATA_DIR / "validation.csv")
test_df = pd.read_csv(DATA_DIR / "test.csv")

print("Training:", len(train_df))
print("Validation:", len(val_df))
print("Testing:", len(test_df))


# Image preprocessing
def load_image(path, label):
    image = tf.io.read_file(path)
    image = tf.io.decode_jpeg(image, channels=3)
    image = tf.image.resize(image, IMAGE_SIZE)

    # MobileNetV2 preprocessing: scales pixels to [-1, 1]
    image = tf.keras.applications.mobilenet_v2.preprocess_input(image)

    return image, tf.cast(label, tf.float32)


# Dataset creation
def create_dataset(dataframe, training=False):
    dataset = tf.data.Dataset.from_tensor_slices(
        (
            dataframe["image_path"].values,
            dataframe["label"].values
        )
    )

    dataset = dataset.map(load_image, num_parallel_calls=2)

    if training:
        dataset = dataset.shuffle(500)

    dataset = dataset.batch(BATCH_SIZE)
    dataset = dataset.prefetch(1)

    return dataset


train_ds = create_dataset(train_df, training=True)
val_ds = create_dataset(val_df)
test_ds = create_dataset(test_df)


# Load pretrained MobileNetV2
base_model = tf.keras.applications.MobileNetV2(
    weights="imagenet",
    include_top=False,
    input_shape=(224, 224, 3)
)

# Freeze pretrained layers
base_model.trainable = False


# Add crack classification layers
inputs = tf.keras.layers.Input(shape=(224, 224, 3))

x = base_model(inputs, training=False)

x = tf.keras.layers.GlobalAveragePooling2D()(x)

x = tf.keras.layers.Dropout(0.3)(x)

outputs = tf.keras.layers.Dense(
    1,
    activation="sigmoid"
)(x)

model = tf.keras.Model(inputs, outputs)


# Compile model
model.compile(
    optimizer=tf.keras.optimizers.Adam(learning_rate=0.001),
    loss="binary_crossentropy",
    metrics=["accuracy"]
)

print("\nMobileNetV2 Model Summary:")
model.summary()


# Train model
print("\nStarting MobileNetV2 training...\n")

history = model.fit(
    train_ds,
    validation_data=val_ds,
    epochs=EPOCHS
)


# Evaluate model
print("\nEvaluating MobileNetV2...\n")

loss, accuracy = model.evaluate(test_ds)

print("\nMobileNetV2 Test Results")
print("-------------------------")
print("Test Loss:", loss)
print("Test Accuracy:", accuracy)


# Save separately; do not overwrite the original CNN
model_path = MODEL_DIR / "mobilenetv2_crack_classifier.keras"

model.save(model_path)

print("\nMobileNetV2 model saved successfully!")
print("Location:", model_path)