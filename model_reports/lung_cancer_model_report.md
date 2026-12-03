# Lung Cancer Risk Prediction - Model Report

## Executive Summary

- **Algorithm:** Logistic Regression
- **Dataset:** `LUN_014_symptom_clean.csv`
- **Rows used:** 4,010
- **Evaluation:** Stratified 5-fold cross-validation on all rows
- **Saved model:** [`lung_cancer_logistic_regression.joblib`](./../lung_cancer_logistic_regression.joblib)
- **Mean accuracy:** 0.948
- **Mean precision:** 0.920
- **Mean recall:** 0.912
- **Mean F1:** 0.916
- **Mean ROC-AUC:** 0.991

## Dataset Profile

| Metric | Value |
|---|---:|
| Shape | 5,000 rows x 17 columns |
| Missing values | 0 |
| Duplicate rows (exact) | 990 |
| Majority-class share | 0.751 |

## Cross-Validation Results

| Fold | Accuracy | Precision | Recall | F1 | ROC-AUC |
|---:|---:|---:|---:|---:|---:|
| 1 | 0.945 | 0.918 | 0.904 | 0.911 | 0.991 |
| 2 | 0.953 | 0.917 | 0.932 | 0.924 | 0.991 |
| 3 | 0.954 | 0.942 | 0.908 | 0.924 | 0.992 |
| 4 | 0.954 | 0.938 | 0.912 | 0.925 | 0.993 |
| 5 | 0.934 | 0.885 | 0.903 | 0.894 | 0.989 |

| Statistic | Accuracy | Precision | Recall | F1 | ROC-AUC |
|---|---:|---:|---:|---:|---:|
| Mean | 0.948 | 0.920 | 0.912 | 0.916 | 0.991 |
| Std. dev. | 0.009 | 0.023 | 0.012 | 0.013 | 0.001 |
| Minimum | 0.934 | 0.885 | 0.903 | 0.894 | 0.989 |

### Mean Metric Chart

![Mean metrics](assets/lung_cancer_mean_metrics.png)

### Metric Stability Across Folds

![Metrics by fold](assets/lung_cancer_metrics_by_fold.png)

## Figures from Training Notebook

### Figure 1

![Notebook figure 1](assets/lung_cancer_notebook_figure_1.png)

### Figure 2

![Notebook figure 2](assets/lung_cancer_notebook_figure_2.png)

## Interpretation

- Accuracy indicates overall correct classification across the five validation folds.
- Precision reflects correctness among predictions of `High risk`.
- Recall reflects detection of `High risk` cases.
- F1 balances precision and recall.
- ROC-AUC reflects ranking quality across classification thresholds.
- No separate test set was used; the reported results are cross-validation estimates.

## Deployment Note

Use the saved pipeline for inference because it contains preprocessing and model parameters. Provide new records with the same feature names and encoding used during training.
