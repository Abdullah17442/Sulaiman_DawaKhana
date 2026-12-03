# Diabetes Prediction - Model Report

## Executive Summary

- **Algorithm:** Gradient Boosting
- **Dataset:** `DIA_006_clean.csv`
- **Rows used:** 96,146
- **Evaluation:** Stratified 5-fold cross-validation on all rows
- **Saved model:** [`diabetes_gradient_boosting.joblib`](./../diabetes_gradient_boosting.joblib)
- **Mean accuracy:** 0.971
- **Mean precision:** 0.981
- **Mean recall:** 0.685
- **Mean F1:** 0.807
- **Mean ROC-AUC:** 0.979

## Dataset Profile

| Metric | Value |
|---|---:|
| Shape | 96,146 rows x 9 columns |
| Missing values | 0 |
| Duplicate rows (exact) | 0 |
| Majority-class share | 0.912 |

## Cross-Validation Results

| Fold | Accuracy | Precision | Recall | F1 | ROC-AUC |
|---:|---:|---:|---:|---:|---:|
| 1 | 0.970 | 0.979 | 0.675 | 0.799 | 0.979 |
| 2 | 0.971 | 0.986 | 0.682 | 0.807 | 0.979 |
| 3 | 0.972 | 0.984 | 0.695 | 0.814 | 0.981 |
| 4 | 0.970 | 0.977 | 0.681 | 0.803 | 0.978 |
| 5 | 0.971 | 0.978 | 0.691 | 0.810 | 0.978 |

| Statistic | Accuracy | Precision | Recall | F1 | ROC-AUC |
|---|---:|---:|---:|---:|---:|
| Mean | 0.971 | 0.981 | 0.685 | 0.807 | 0.979 |
| Std. dev. | 0.001 | 0.004 | 0.008 | 0.006 | 0.001 |
| Minimum | 0.970 | 0.977 | 0.675 | 0.799 | 0.978 |

### Mean Metric Chart

![Mean metrics](assets/diabetes_mean_metrics.png)

### Metric Stability Across Folds

![Metrics by fold](assets/diabetes_metrics_by_fold.png)

## Figures from Training Notebook

### Figure 1

![Notebook figure 1](assets/diabetes_notebook_figure_1.png)

### Figure 2

![Notebook figure 2](assets/diabetes_notebook_figure_2.png)

## Interpretation

- Accuracy indicates overall correct classification across the five validation folds.
- Precision reflects correctness among predictions of `Diabetes`.
- Recall reflects detection of `Diabetes` cases.
- F1 balances precision and recall.
- ROC-AUC reflects ranking quality across classification thresholds.
- No separate test set was used; the reported results are cross-validation estimates.

## Deployment Note

Use the saved pipeline for inference because it contains preprocessing and model parameters. Provide new records with the same feature names and encoding used during training.
