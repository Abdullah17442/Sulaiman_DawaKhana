# Malaria Outcome Prediction - Model Report

## Executive Summary

- **Algorithm:** Logistic Regression
- **Dataset:** `MAL_010_clean.csv`
- **Rows used:** 608
- **Evaluation:** Stratified 5-fold cross-validation on all rows
- **Saved model:** [`malaria_logistic_regression.joblib`](./../malaria_logistic_regression.joblib)
- **Mean accuracy:** 0.995
- **Mean precision:** 1.000
- **Mean recall:** 0.992
- **Mean F1:** 0.996
- **Mean ROC-AUC:** 1.000

## Dataset Profile

| Metric | Value |
|---|---:|
| Shape | 608 rows x 14 columns |
| Missing values | 3 |
| Duplicate rows (exact) | 0 |
| Majority-class share | 0.604 |

## Cross-Validation Results

| Fold | Accuracy | Precision | Recall | F1 | ROC-AUC |
|---:|---:|---:|---:|---:|---:|
| 1 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| 2 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| 3 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| 4 | 0.975 | 1.000 | 0.959 | 0.979 | 1.000 |
| 5 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |

| Statistic | Accuracy | Precision | Recall | F1 | ROC-AUC |
|---|---:|---:|---:|---:|---:|
| Mean | 0.995 | 1.000 | 0.992 | 0.996 | 1.000 |
| Std. dev. | 0.011 | 0.000 | 0.018 | 0.009 | 0.000 |
| Minimum | 0.975 | 1.000 | 0.959 | 0.979 | 1.000 |

### Mean Metric Chart

![Mean metrics](assets/malaria_mean_metrics.png)

### Metric Stability Across Folds

![Metrics by fold](assets/malaria_metrics_by_fold.png)

## Figures from Training Notebook

### Figure 1

![Notebook figure 1](assets/malaria_notebook_figure_1.png)

### Figure 2

![Notebook figure 2](assets/malaria_notebook_figure_2.png)

## Interpretation

- Accuracy indicates overall correct classification across the five validation folds.
- Precision reflects correctness among predictions of `Positive`.
- Recall reflects detection of `Positive` cases.
- F1 balances precision and recall.
- ROC-AUC reflects ranking quality across classification thresholds.
- No separate test set was used; the reported results are cross-validation estimates.

## Deployment Note

Use the saved pipeline for inference because it contains preprocessing and model parameters. Provide new records with the same feature names and encoding used during training.
