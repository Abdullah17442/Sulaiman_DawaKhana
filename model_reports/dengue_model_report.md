# Dengue Prediction - Model Report

## Executive Summary

- **Algorithm:** Random Forest
- **Dataset:** `DEN_004_clean.csv`
- **Rows used:** 1,017
- **Evaluation:** Stratified 5-fold cross-validation on all rows
- **Saved model:** [`dengue_random_forest.joblib`](./../dengue_random_forest.joblib)
- **Mean accuracy:** 0.945
- **Mean precision:** 0.956
- **Mean recall:** 0.975
- **Mean F1:** 0.965
- **Mean ROC-AUC:** 0.986

## Dataset Profile

| Metric | Value |
|---|---:|
| Shape | 1,037 rows x 9 columns |
| Missing values | 0 |
| Duplicate rows (exact) | 20 |
| Majority-class share | 0.776 |

## Cross-Validation Results

| Fold | Accuracy | Precision | Recall | F1 | ROC-AUC |
|---:|---:|---:|---:|---:|---:|
| 1 | 0.917 | 0.929 | 0.969 | 0.948 | 0.975 |
| 2 | 0.946 | 0.957 | 0.975 | 0.966 | 0.979 |
| 3 | 0.956 | 0.963 | 0.981 | 0.972 | 0.995 |
| 4 | 0.956 | 0.963 | 0.981 | 0.972 | 0.993 |
| 5 | 0.951 | 0.969 | 0.969 | 0.969 | 0.987 |

| Statistic | Accuracy | Precision | Recall | F1 | ROC-AUC |
|---|---:|---:|---:|---:|---:|
| Mean | 0.945 | 0.956 | 0.975 | 0.965 | 0.986 |
| Std. dev. | 0.016 | 0.016 | 0.006 | 0.010 | 0.009 |
| Minimum | 0.917 | 0.929 | 0.969 | 0.948 | 0.975 |

### Mean Metric Chart

![Mean metrics](assets/dengue_mean_metrics.png)

### Metric Stability Across Folds

![Metrics by fold](assets/dengue_metrics_by_fold.png)

## Figures from Training Notebook

### Figure 1

![Notebook figure 1](assets/dengue_notebook_figure_1.png)

### Figure 2

![Notebook figure 2](assets/dengue_notebook_figure_2.png)

## Interpretation

- Accuracy indicates overall correct classification across the five validation folds.
- Precision reflects correctness among predictions of `NS1 positive`.
- Recall reflects detection of `NS1 positive` cases.
- F1 balances precision and recall.
- ROC-AUC reflects ranking quality across classification thresholds.
- No separate test set was used; the reported results are cross-validation estimates.

## Deployment Note

Use the saved pipeline for inference because it contains preprocessing and model parameters. Provide new records with the same feature names and encoding used during training.
