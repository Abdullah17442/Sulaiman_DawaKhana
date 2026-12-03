# Pneumonia Admission Prediction - Model Report

## Executive Summary

- **Algorithm:** Random Forest
- **Dataset:** `PNE_012_clean.csv`
- **Rows used:** 1,167
- **Evaluation:** Stratified 5-fold cross-validation on all rows
- **Saved model:** [`pneumonia_random_forest.joblib`](./../pneumonia_random_forest.joblib)
- **Mean accuracy:** 0.826
- **Mean precision:** 0.832
- **Mean recall:** 0.975
- **Mean F1:** 0.898
- **Mean ROC-AUC:** 0.830

## Dataset Profile

| Metric | Value |
|---|---:|
| Shape | 1,167 rows x 57 columns |
| Missing values | 6,453 |
| Duplicate rows (exact) | 0 |
| Majority-class share | 0.783 |

## Cross-Validation Results

| Fold | Accuracy | Precision | Recall | F1 | ROC-AUC |
|---:|---:|---:|---:|---:|---:|
| 1 | 0.821 | 0.828 | 0.973 | 0.894 | 0.837 |
| 2 | 0.808 | 0.817 | 0.973 | 0.888 | 0.803 |
| 3 | 0.820 | 0.841 | 0.951 | 0.892 | 0.842 |
| 4 | 0.837 | 0.840 | 0.978 | 0.904 | 0.841 |
| 5 | 0.845 | 0.835 | 1.000 | 0.910 | 0.827 |

| Statistic | Accuracy | Precision | Recall | F1 | ROC-AUC |
|---|---:|---:|---:|---:|---:|
| Mean | 0.826 | 0.832 | 0.975 | 0.898 | 0.830 |
| Std. dev. | 0.015 | 0.010 | 0.017 | 0.009 | 0.016 |
| Minimum | 0.808 | 0.817 | 0.951 | 0.888 | 0.803 |

### Mean Metric Chart

![Mean metrics](assets/pneumonia_mean_metrics.png)

### Metric Stability Across Folds

![Metrics by fold](assets/pneumonia_metrics_by_fold.png)

## Figures from Training Notebook

### Figure 1

![Notebook figure 1](assets/pneumonia_notebook_figure_1.png)

### Figure 2

![Notebook figure 2](assets/pneumonia_notebook_figure_2.png)

## Interpretation

- Accuracy indicates overall correct classification across the five validation folds.
- Precision reflects correctness among predictions of `Pneumonia`.
- Recall reflects detection of `Pneumonia` cases.
- F1 balances precision and recall.
- ROC-AUC reflects ranking quality across classification thresholds.
- No separate test set was used; the reported results are cross-validation estimates.

## Deployment Note

Use the saved pipeline for inference because it contains preprocessing and model parameters. Provide new records with the same feature names and encoding used during training.
