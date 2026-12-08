# MILESTONE 3 - TASK 2
ADVANCED CNN AND TRANSFORMER MODEL COMPARISON
================================================

1. OBJECTIVE
Train and evaluate advanced CNN and Transformer-based object
detection models for multi-class road surface damage detection.

2. DATASET
Dataset: RDD2022_YOLO_small
Test images: 273
Test annotations: 701

Damage categories:
- Longitudinal Crack
- Transverse Crack
- Alligator Crack
- Pothole

All models were evaluated on the same independent test split.

3. TRAINING CONFIGURATION

YOLO11n:
- Fine-tuned baseline model
- Training: 10 epochs
- Image size: 416
- Device: CPU

YOLO11s:
- Pretrained YOLO11s model
- Training: 5 epochs
- Batch size: 2
- Image size: 416
- Device: CPU

RT-DETR-L:
- Pretrained RT-DETR-L Transformer detector
- Training: 3 epochs
- Batch size: 1
- Image size: 416
- Device: CPU

4. INDEPENDENT TEST RESULTS

Model       Precision   Recall   mAP50   mAP50-95
YOLO11n     30.56%      27.68%   20.97%  8.66%
YOLO11s     20.20%      19.68%   12.62%  4.93%
RT-DETR-L    1.03%       4.64%    0.47%  0.11%

5. OBSERVATIONS

- YOLO11n achieved the highest scores across all four reported
  detection metrics in this experiment.
- YOLO11s did not outperform the YOLO11n baseline.
- RT-DETR-L achieved very low detection scores after three
  training epochs and requires further training and tuning.
- The results show that a larger model does not automatically
  perform better, particularly with limited training.

6. MODEL SELECTION

YOLO11n is selected as the best-performing model among the
three models evaluated in this experiment.

This selection is based only on the current RDD2022 test
results. It does not establish that YOLO11n is universally
better than other detection architectures.

7. LIMITATIONS

- Training durations differed between models.
- The models were not trained for an equal number of epochs.
- CPU training and the relatively small prepared dataset
  limited the training budget.
- Detection performance remains modest and needs improvement.
- Results should not be interpreted as production-level
  infrastructure inspection accuracy.

8. CONCLUSION

The advanced CNN model YOLO11s and Transformer model RT-DETR-L
were trained and evaluated alongside the existing YOLO11n
baseline.

On the current independent test set, YOLO11n achieved the
best observed performance, with 30.56% precision, 27.68%
recall, 20.97% mAP50, and 8.66% mAP50-95.

Task 2 training, independent evaluation, and comparative
analysis have been completed. Further optimization is
recommended before deployment.

================================================
END OF REPORT
