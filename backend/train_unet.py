import os
import tensorflow as tf
import pandas as pd

from sklearn.model_selection import train_test_split
from tensorflow.keras import layers, Model
from tensorflow.keras.callbacks import ModelCheckpoint, EarlyStopping

from prepare_deepcrack import load_dataset, TRAIN_IMAGES, TRAIN_MASKS


# Configuration
IMAGE_SIZE = 256
BATCH_SIZE = 2
EPOCHS = 5

MODEL_DIR = r"D:\infrascan\models"
os.makedirs(MODEL_DIR, exist_ok=True)

MODEL_PATH = os.path.join(MODEL_DIR, "unet_deepcrack.keras")


# Dice coefficient
def dice_coefficient(y_true, y_pred):
    smooth = 1.0

    y_true = tf.reshape(y_true, [-1])
    y_pred = tf.reshape(y_pred, [-1])

    intersection = tf.reduce_sum(y_true * y_pred)

    return (
        (2.0 * intersection + smooth)
        / (tf.reduce_sum(y_true) + tf.reduce_sum(y_pred) + smooth)
    )


# Combined loss
def dice_loss(y_true, y_pred):
    return 1.0 - dice_coefficient(y_true, y_pred)


def combined_loss(y_true, y_pred):
    bce = tf.keras.losses.binary_crossentropy(y_true, y_pred)
    return bce + dice_loss(y_true, y_pred)


# U-Net convolution block
def conv_block(inputs, filters):

    x = layers.Conv2D(filters, 3, padding="same", activation="relu")(inputs)
    x = layers.BatchNormalization()(x)

    x = layers.Conv2D(filters, 3, padding="same", activation="relu")(x)
    x = layers.BatchNormalization()(x)

    return x


# U-Net architecture
def build_unet():

    inputs = layers.Input((IMAGE_SIZE, IMAGE_SIZE, 3))

    # Encoder
    c1 = conv_block(inputs, 16)
    p1 = layers.MaxPooling2D()(c1)

    c2 = conv_block(p1, 32)
    p2 = layers.MaxPooling2D()(c2)

    c3 = conv_block(p2, 64)
    p3 = layers.MaxPooling2D()(c3)

    c4 = conv_block(p3, 128)
    p4 = layers.MaxPooling2D()(c4)

    # Bottleneck
    c5 = conv_block(p4, 256)

    # Decoder
    u6 = layers.Conv2DTranspose(128, 2, strides=2, padding="same")(c5)
    u6 = layers.Concatenate()([u6, c4])
    c6 = conv_block(u6, 128)

    u7 = layers.Conv2DTranspose(64, 2, strides=2, padding="same")(c6)
    u7 = layers.Concatenate()([u7, c3])
    c7 = conv_block(u7, 64)

    u8 = layers.Conv2DTranspose(32, 2, strides=2, padding="same")(c7)
    u8 = layers.Concatenate()([u8, c2])
    c8 = conv_block(u8, 32)

    u9 = layers.Conv2DTranspose(16, 2, strides=2, padding="same")(c8)
    u9 = layers.Concatenate()([u9, c1])
    c9 = conv_block(u9, 16)

    outputs = layers.Conv2D(1, 1, activation="sigmoid")(c9)

    return Model(inputs, outputs, name="InfraScan_UNet")


if __name__ == "__main__":

    print("Loading DeepCrack dataset...")

    X, Y = load_dataset(TRAIN_IMAGES, TRAIN_MASKS)

    print("Images:", X.shape)
    print("Masks:", Y.shape)

    # Split into training and validation sets
    X_train, X_val, Y_train, Y_val = train_test_split(
        X,
        Y,
        test_size=0.20,
        random_state=42
    )

    print("Training images:", len(X_train))
    print("Validation images:", len(X_val))

    # Build model
    model = build_unet()

    model.compile(
        optimizer=tf.keras.optimizers.Adam(learning_rate=0.001),
        loss=combined_loss,
        metrics=["accuracy", dice_coefficient]
    )

    model.summary()

    # Save best model
    callbacks = [
        ModelCheckpoint(
            MODEL_PATH,
            monitor="val_loss",
            save_best_only=True,
            verbose=1
        ),
        EarlyStopping(
            monitor="val_loss",
            patience=2,
            restore_best_weights=True
        )
    ]

    print("\nStarting U-Net training...")

    history = model.fit(
        X_train,
        Y_train,
        validation_data=(X_val, Y_val),
        batch_size=BATCH_SIZE,
        epochs=EPOCHS,
        callbacks=callbacks,
        verbose=1
    )

    # Save training history
    history_path = os.path.join(MODEL_DIR, "unet_training_history.csv")

    pd.DataFrame(history.history).to_csv(history_path, index=False)

    print("\nTraining completed!")
    print("Model saved:", MODEL_PATH)
    print("Training history saved:", history_path)