# Classification notebook execution order

Run `01_classification_training_fresh.ipynb` from top to bottom in Google Colab. The original `01_classification_training.ipynb` was also updated with the same validation fix.

1. Install notebook dependencies and mount Google Drive once.
2. Configure seed 42 and use the fixed dataset root `/content/drive/MyDrive/infrascan/dataset/classification`. The two class paths are `/content/drive/MyDrive/infrascan/dataset/classification/negative/Negative` and `/content/drive/MyDrive/infrascan/dataset/classification/positive/Positive`.
3. Confirm Drive is mounted and a GPU is available.
4. Validate only those two image directories. Supported files are recursively found beneath each directory, validated in parallel (four workers) with PIL integrity checks and a minimum size of 32 × 32. Progress is printed at least every 10 seconds and every 100 completed files to make Drive scanning visible. Unreadable/undersized files are listed and skipped; file pixels are not fully decompressed during the upfront scan. Training stops unless 20,000 valid images remain in each class.
5. Create reproducible, stratified 70/15/15 train/validation/test splits.
6. Apply the existing 224-pixel preprocessing and training augmentation, then train pretrained MobileNetV2 for five epochs. Select the checkpoint by validation accuracy.
7. Evaluate the selected checkpoint once on the held-out test set and save accuracy, precision, recall, F1, confusion matrix, classification report, training history, split manifest, checkpoint and application-compatible state dict.
8. Package outputs in a unique folder under `MyDrive/infrascan/experiments/classification/` and download the ZIP from Colab.

## Manual Colab steps

Choose **Runtime → Change runtime type → GPU**, authenticate when Google Drive prompts during mounting, verify the dataset is already present at the exact paths above, then run all cells. The notebook does not create, move, copy, rename, or reorganize dataset folders or images.
