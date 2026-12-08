
import json
import numpy as np
import torch

from torch.utils.data import DataLoader
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix
)

from train_model import (
    CrackCNN,
    CrackDataset,
    CSV_FILE,
    MODEL_DIR,
    DEVICE
)


BATCH_SIZE = 32

MODEL_FILE = MODEL_DIR / "best_crack_model.pth"
THRESHOLD_FILE = MODEL_DIR / "threshold_config.json"


def get_predictions(model, dataset):
    loader = DataLoader(
        dataset,
        batch_size=BATCH_SIZE,
        shuffle=False,
        num_workers=0
    )

    all_labels = []
    all_probabilities = []

    model.eval()

    with torch.no_grad():
        for images, labels in loader:
            images = images.to(DEVICE)

            outputs = model(images)

            probabilities = torch.softmax(
                outputs, dim=1
            )[:, 1]

            all_labels.extend(labels.numpy())
            all_probabilities.extend(
                probabilities.cpu().numpy()
            )

    return (
        np.array(all_labels),
        np.array(all_probabilities)
    )


def evaluate_threshold(y_true, probabilities, threshold):
    predictions = (
        probabilities >= threshold
    ).astype(int)

    accuracy = accuracy_score(
        y_true, predictions
    )

    precision = precision_score(
        y_true, predictions, zero_division=0
    )

    recall = recall_score(
        y_true, predictions, zero_division=0
    )

    f1 = f1_score(
        y_true, predictions, zero_division=0
    )

    return accuracy, precision, recall, f1


def main():

    print("\n===== THRESHOLD OPTIMIZATION =====")

    if not MODEL_FILE.exists():
        raise FileNotFoundError(
            f"Model checkpoint not found: {MODEL_FILE}"
        )

    # Load the existing trained model
    model = CrackCNN().to(DEVICE)

    checkpoint = torch.load(
        MODEL_FILE,
        map_location=DEVICE
    )

    model.load_state_dict(
        checkpoint["model_state_dict"]
    )

    print("Trained model loaded successfully.")
    print("Device:", DEVICE)

    # Load validation dataset
    validation_dataset = CrackDataset(
        CSV_FILE, "validation"
    )

    y_val, val_probabilities = get_predictions(
        model, validation_dataset
    )

    print("\n--- Validation Threshold Results ---")
    print(
        f"{'Threshold':<12}"
        f"{'Accuracy':<12}"
        f"{'Precision':<12}"
        f"{'Recall':<12}"
        f"{'F1 Score':<12}"
    )

    thresholds = np.arange(
        0.10, 0.91, 0.05
    )

    best_threshold = 0.5
    best_f1 = -1

    for threshold in thresholds:

        accuracy, precision, recall, f1 = (
            evaluate_threshold(
                y_val,
                val_probabilities,
                threshold
            )
        )

        print(
            f"{threshold:<12.2f}"
            f"{accuracy:<12.4f}"
            f"{precision:<12.4f}"
            f"{recall:<12.4f}"
            f"{f1:<12.4f}"
        )

        if f1 > best_f1:
            best_f1 = f1
            best_threshold = float(threshold)

    print("\nBest validation threshold:",
          round(best_threshold, 2))

    print("Best validation F1-score:",
          round(best_f1, 4))

    # Save threshold separately.
    # The trained model checkpoint remains unchanged.
    with open(THRESHOLD_FILE, "w") as file:
        json.dump(
            {"threshold": best_threshold},
            file,
            indent=4
        )

    print("\nThreshold configuration saved:")
    print(THRESHOLD_FILE)

    # Evaluate only once on the test dataset
    test_dataset = CrackDataset(
        CSV_FILE, "test"
    )

    y_test, test_probabilities = get_predictions(
        model, test_dataset
    )

    accuracy, precision, recall, f1 = (
        evaluate_threshold(
            y_test,
            test_probabilities,
            best_threshold
        )
    )

    test_predictions = (
        test_probabilities >= best_threshold
    ).astype(int)

    print("\n===== FINAL TEST RESULTS =====")

    print("Selected Threshold:",
          round(best_threshold, 2))

    print("Test Accuracy :",
          round(accuracy, 4))

    print("Test Precision:",
          round(precision, 4))

    print("Test Recall   :",
          round(recall, 4))

    print("Test F1 Score :",
          round(f1, 4))

    print("\nConfusion Matrix:")
    print(
        confusion_matrix(
            y_test,
            test_predictions
        )
    )

    print("\nThreshold optimization completed!")


if __name__ == "__main__":
    main()
