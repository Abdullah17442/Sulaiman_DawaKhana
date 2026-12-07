# GeneralDoctor AI: Model Catalogue

This document describes the ten machine-learning models in `models/`: six tabular models trained on
patient records and laboratory values, and four image models trained on medical images. For each model it
records the purpose, data, method, evaluation results, limitations and the source it was taken from.

All figures are taken from the training notebooks and model reports in this folder. No model has been
re-run or re-evaluated for this document.

> **Clinical status.** These models are research artefacts. None has been clinically validated or
> approved, and none may be used to diagnose, rule out or treat any condition. The MVP PRD (v1.1,
> section 5.2) excludes disease diagnosis and diagnosis from X-ray, CT or blood-smear images. Any
> user-facing use requires external validation, clinical review and registration through the model
> registry with a recorded approval.

---

## 1. Summary

### 1.1 Tabular models

| Model | Folder | Predicts | Algorithm | Rows | Evaluation | Accuracy | Recall | ROC-AUC |
|---|---|---|---|---:|---|---:|---:|---:|
| Diabetes | `diabetes_text/` | Diabetes (yes/no) | Gradient Boosting | 96,146 | 5-fold CV | 0.971 | 0.685 | 0.979 |
| Dengue | `dengue_text/` | Dengue NS1 antigen result | Random Forest | 1,017 | 5-fold CV | 0.945 | 0.975 | 0.986 |
| Lung cancer | `lung_cancer_text/` | High vs low lung-cancer risk label | Logistic Regression | 4,010 | 5-fold CV | 0.948 | 0.912 | 0.991 |
| Malaria | `malaria_text/` | Malaria outcome (positive/negative) | Logistic Regression | 608 | 5-fold CV | 0.995 | 0.992 | 1.000 |
| Pneumonia | `pneumonia_text/` | Pneumonia admission | Random Forest | 1,167 | 5-fold CV | 0.826 | 0.975 | 0.830 |
| COVID-19 | `covid19_text/` | RT-PCR result from blood count | Extra Trees | 377 | Held-out test (76 rows) | 0.816 | 0.600 | 0.898 |

### 1.2 Image models

| Model | Folder | Classes | Architecture | Images | Test results | Weights in repo |
|---|---|---|---|---:|---|---|
| Pneumonia chest X-ray | `pneumonia_images/` | Normal, Pneumonia | MobileNetV3-Large | 5,856 | Accuracy 0.859, sensitivity 0.997, specificity 0.628, ROC-AUC 0.981 | No |
| COVID-19 chest X-ray | `covid19_chest_xray_images/` | Covid, Normal, Viral pneumonia | EfficientNet-B0 | 307 | Not reported (validation macro-F1 0.980) | No |
| Lung cancer CT | `lung_cancer_ct_scan_images/` | Benign, Malignant, Normal | EfficientNet-B0 | not recorded | Notebook not executed | No |
| Malaria cell images | `malaria_images/` | Parasitized, Uninfected | ResNet-18 | not recorded | Notebook not executed | No |

**How to read these numbers**

- **Recall (sensitivity)** is the share of true positive cases the model detects. In a screening context
  it is usually the most important metric, because a missed case is the costlier error.
- **ROC-AUC** measures how well the model ranks positive cases above negative ones, independent of the
  decision threshold.
- **Cross-validation (CV)** results are averages over five validation folds drawn from the same dataset.
  They are not results on independent data.

---

## 2. Tabular models: shared method

The five models trained in `*_final_model.ipynb` notebooks (all except COVID-19) use the same procedure:

1. **Model selection.** Six candidate algorithms were compared in an earlier notebook (not included). The
   best one was tuned with a small grid search on an 80% training split.
2. **Pipeline.** A scikit-learn `Pipeline` combines preprocessing (`ColumnTransformer` with imputation,
   `StandardScaler` for numeric columns, `OneHotEncoder` for categorical columns and, where used,
   `TfidfVectorizer` for free text) with the classifier.
3. **Evaluation.** Stratified 5-fold cross-validation on all rows (`random_state = 42`). The reports give
   per-fold results, mean, standard deviation and minimum.
4. **Final model.** One model is retrained on all rows and saved with `joblib`. The saved file contains the
   whole pipeline, so new records must use the same column names and encodings as the training data.
5. **Acceptance threshold.** The notebooks check results against a minimum accuracy of 0.80.

Each model folder holds the notebook, the cleaned dataset, the saved model and a report
(`model_reports/<name>_model_report.md`) with metric charts.

---

## 3. Tabular models: details

### 3.1 Diabetes: `diabetes_text/`

| Item | Detail |
|---|---|
| Task | Binary classification: diabetes (1) vs no diabetes (0), column `diabetes` |
| Data | `DIA_006_clean.csv`: 96,146 rows, 9 columns, no missing values, no duplicate rows |
| Class balance | 8,482 positive (8.8%), 87,664 negative. A model that never predicts diabetes scores 0.912 accuracy |
| Features | Numeric: `age`, `hypertension`, `heart_disease`, `bmi`, `HbA1c_level`, `blood_glucose_level`. Categorical: `gender`, `smoking_history` |
| Algorithm | `GradientBoostingClassifier(n_estimators=200, max_depth=3, random_state=42)` |
| Saved model | `diabetes_gradient_boosting.joblib` (pipeline) |

| Metric (5-fold CV) | Mean | Std. dev. | Minimum |
|---|---:|---:|---:|
| Accuracy | 0.971 | 0.001 | 0.970 |
| Precision | 0.981 | 0.004 | 0.977 |
| Recall | 0.685 | 0.008 | 0.675 |
| F1 | 0.807 | 0.006 | 0.799 |
| ROC-AUC | 0.979 | 0.001 | 0.978 |

**Limitations**

- At the default threshold of 0.5, the model misses about 31% of diabetes cases (recall 0.685). Its high
  accuracy mostly reflects the 91% majority class.
- `HbA1c_level` and `blood_glucose_level` are the laboratory measures used to diagnose diabetes. The
  model largely reproduces those measures. The notebook provides `USE_LAB_VALUES = False` to train
  without them.

### 3.2 Dengue: `dengue_text/`

| Item | Detail |
|---|---|
| Task | Binary classification: dengue NS1 antigen positive (1) vs negative (0) |
| Data | `DEN_004_clean.csv`: 1,037 rows, 9 columns, no missing values. 20 exact duplicate rows removed (1,017 used) |
| Class balance | 805 positive (77.6%), 232 negative |
| Features | Age, sex, platelet count (PLT), white cell count (WBC), haematocrit (HCT), red cell count (RBC), lymphocyte %, neutrophil % |
| Algorithm | `RandomForestClassifier(n_estimators=400, random_state=42)` |
| Saved model | `dengue_random_forest.joblib` (pipeline) |

| Metric (5-fold CV) | Mean | Std. dev. | Minimum |
|---|---:|---:|---:|
| Accuracy | 0.945 | 0.016 | 0.917 |
| Precision | 0.956 | 0.016 | 0.929 |
| Recall | 0.975 | 0.006 | 0.969 |
| F1 | 0.965 | 0.010 | 0.948 |
| ROC-AUC | 0.986 | 0.009 | 0.975 |

**Limitations**

- The model predicts the result of an NS1 antigen test from a blood count. It does not replace that test.
- 40 rows record PLT or WBC in a different unit (thousands), and 39 of them are positive. A model can
  learn the unit difference as a shortcut, so this should be corrected before any further use.
- With 77.6% positive cases, the majority-class baseline is already 0.776 accuracy.

### 3.3 Lung cancer risk: `lung_cancer_text/`

| Item | Detail |
|---|---|
| Task | Binary classification: high (1) vs low (0) lung-cancer risk, column `lung_cancer_risk` |
| Data | `LUN_014_symptom_clean.csv`: 5,000 rows, 17 columns, no missing values. 990 exact duplicate rows removed (4,010 used) |
| Class balance | Majority class 75.1% |
| Features | Age, gender, smoking status, smoking years, cigarettes per day, pack-years, passive smoking, occupational exposure, family history of cancer, COPD, asthma, previous TB, chronic cough, chest pain, shortness of breath, fatigue |
| Algorithm | `LogisticRegression(C=10, max_iter=2000)` |
| Saved model | `lung_cancer_logistic_regression.joblib` (pipeline) |

| Metric (5-fold CV) | Mean | Std. dev. | Minimum |
|---|---:|---:|---:|
| Accuracy | 0.948 | 0.009 | 0.934 |
| Precision | 0.920 | 0.023 | 0.885 |
| Recall | 0.912 | 0.012 | 0.903 |
| F1 | 0.916 | 0.013 | 0.894 |
| ROC-AUC | 0.991 | 0.001 | 0.989 |

**Limitations**

- The target is a risk label in the source dataset, not a confirmed diagnosis. How that label was assigned
  is not documented in the notebook.
- About 20% of the source rows were exact duplicates, which suggests the dataset may be partly synthetic.
  Its provenance should be confirmed before use.

### 3.4 Malaria: `malaria_text/`

| Item | Detail |
|---|---|
| Task | Binary classification: malaria outcome positive (1) vs negative (0) |
| Data | `MAL_010_clean.csv`: 608 records, 14 columns, 3 missing values |
| Class balance | 367 positive (60.4%), 241 negative |
| Features | Pregnancy, rainfall season, laboratory infection rate, and the free-text clinical diagnosis and symptoms fields (merged and vectorised with TF-IDF) |
| Removed columns | `outcome_code`, `complicated` and `treated_net`, which duplicate the target. `electricity`, `lab_equipment`, `doctor_patient`, `sanitised` and `location`, which describe the facility and separate the target in about 99% of rows |
| Algorithm | `LogisticRegression(C=10, max_iter=2000)` |
| Saved model | `malaria_logistic_regression.joblib` (pipeline) |

| Metric (5-fold CV) | Mean | Std. dev. | Minimum |
|---|---:|---:|---:|
| Accuracy | 0.995 | 0.011 | 0.975 |
| Precision | 1.000 | 0.000 | 1.000 |
| Recall | 0.992 | 0.018 | 0.959 |
| F1 | 0.996 | 0.009 | 0.979 |
| ROC-AUC | 1.000 | 0.000 | 1.000 |

**Limitations**

- The near-perfect scores are not evidence of real-world performance. The notebook states that
  `lab_infection_rate` is the main signal. In addition, the free-text diagnosis field contains the
  clinician's working diagnosis (for example "?Malaria in pregnancy"), which is close to the target itself.
- The notebook provides `USE_LAB_INFECTION_RATE = False` to train without the laboratory value. Results
  without it, and without the diagnosis text, have not been reported.

### 3.5 Pneumonia admission: `pneumonia_text/`

| Item | Detail |
|---|---|
| Task | Binary classification: admission with pneumonia (1) vs not (0), column `pneumonia_admission` |
| Data | `PNE_012_clean.csv`: 1,167 rows, 57 columns, 6,453 missing values |
| Class balance | 914 positive (78.3%), 253 negative |
| Features | Demographics, comorbidities, vital signs, blood chemistry, blood count and derived indices (for example SpO2/FiO2 ratio, shock index, neutrophil-lymphocyte ratio). Columns more than 80% empty were dropped: `respiratory_rate`, `ast_got`, `calcium` |
| Algorithm | `RandomForestClassifier(n_estimators=400, min_samples_leaf=3, random_state=42)` |
| Saved model | `pneumonia_random_forest.joblib` (pipeline) |

| Metric (5-fold CV) | Mean | Std. dev. | Minimum |
|---|---:|---:|---:|
| Accuracy | 0.826 | 0.015 | 0.808 |
| Precision | 0.832 | 0.010 | 0.817 |
| Recall | 0.975 | 0.017 | 0.951 |
| F1 | 0.898 | 0.009 | 0.888 |
| ROC-AUC | 0.830 | 0.016 | 0.803 |

**Limitations**

- Accuracy (0.826) is only slightly above the majority-class baseline (0.783). The high recall comes with
  many false positives among non-pneumonia cases.
- The features are hospital measurements (for example ferritin, procalcitonin, D-dimer) that a patient
  using the app would normally not have.

### 3.6 COVID-19 (blood count): `covid19_text/`

| Item | Detail |
|---|---|
| Task | Binary classification: RT-PCR positive (1) vs negative (0), from age, sex and complete blood count |
| Data | `CBCovid19EC.csv`: 377 rows, 22 features, no missing values, 33.4% positive. **The dataset is not included in this folder** |
| Excluded | Patient ID, PCR result and both sample dates. The notebook keeps sample date out because the positive rate falls from about 52% to 8% over the collection period, which would act as a shortcut |
| Algorithm | Median imputation followed by `ExtraTreesClassifier(n_estimators=300, random_state=42)` |
| Evaluation | 80/20 stratified split (301 training, 76 test rows). Repeated stratified 5-fold CV (3 repeats) on the training split, then a single evaluation on the held-out test set |
| Saved model | `covid_cbc_extra_trees.joblib`: a dictionary `{"model": pipeline, "features": [column names]}`, retrained on all 377 rows |

| Metric | CV mean (± std. dev.) | Held-out test |
|---|---:|---:|
| Accuracy | 0.793 (± 0.049) | 0.816 |
| Precision | 0.744 (± 0.084) | 0.789 |
| Recall | 0.584 (± 0.129) | 0.600 |
| F1 | 0.648 (± 0.101) | 0.682 |
| ROC-AUC | 0.841 (± 0.053) | 0.898 |

**Limitations**

- The model misses about 40% of PCR-positive cases (recall about 0.6). The notebook itself describes it as
  "a screening aid at best, never a replacement for a PCR test".
- CV accuracy (0.793) is just below the project's 0.80 target. With 377 rows, results vary by about five
  points between splits, and the 76-row test set is small.
- The saved file has a different structure from the other tabular models: use
  `bundle["model"]` with columns `bundle["features"]`.

---

## 4. Image models

The image notebooks were developed in Google Colab with PyTorch and torchvision, using ImageNet-pretrained
backbones. Their trained weights (`best.pt`) were saved to Google Drive and **are not in this repository**.
Only the notebooks are included.

### 4.1 Pneumonia chest X-ray: `pneumonia_images/`

| Item | Detail |
|---|---|
| Task | Binary classification of chest X-rays: Normal vs Pneumonia |
| Data | Kaggle `chest-xray-pneumonia` (5,856 images) |
| Split | Patient-level split, so no patient appears in more than one set. Train 4,468 (1,157 normal / 3,311 pneumonia), validation 764, test 624 (234 / 390) |
| Architecture | MobileNetV3-Large, about 4.2 M parameters, input 192 px |
| Training | Up to 15 epochs, batch size 32, class-weighted loss (weights 1.931 / 0.675), dropout 0.4, label smoothing 0.1, weight decay 0.01, early stopping on validation AUC |
| Decision threshold | Tuned on validation to 0.69 |

| Metric (test set, 624 images) | Threshold 0.5 | Tuned threshold 0.69 |
|---|---:|---:|
| Accuracy | 0.840 | 0.859 |
| Balanced accuracy | 0.787 | 0.813 |
| Sensitivity (recall) | 0.997 | 0.997 |
| Specificity | 0.577 | 0.628 |
| Precision (PPV) | 0.797 | 0.817 |
| NPV | 0.993 | 0.993 |
| F1 | 0.886 | 0.898 |
| ROC-AUC | 0.981 | 0.981 |

**Limitations**

- Specificity is low (0.628): 87 of 234 normal X-rays are flagged as pneumonia. The notebook notes this as
  a known issue with this dataset.
- Validation accuracy (0.994) is far above test accuracy (0.859), so the validation results overstate
  performance.
- The evaluation output in the committed notebook comes from an earlier training run: it loads a checkpoint
  from epoch 16 in another Drive folder, while the training log above it stops early at epoch 7. The model
  should be re-evaluated from a single run before its results are relied on.

### 4.2 COVID-19 chest X-ray: `covid19_chest_xray_images/`

| Item | Detail |
|---|---|
| Task | Three-class classification of chest X-rays: Covid, Normal, Viral pneumonia |
| Data | Kaggle `pranavraikokte/covid19-image-dataset`: 307 images after cleaning |
| Split | Train 193 (84 / 54 / 55), validation 49, test 65 |
| Architecture | EfficientNet-B0, about 4.0 M parameters, ImageNet-pretrained, class-weighted loss |
| Result | Best validation macro-F1 0.980 at epoch 13 |

**Limitations**

- The notebook reports no metrics on its 65-image test set. Performance on unseen data is therefore unknown.
- The dataset is very small (307 images), so validation results are unstable.

### 4.3 Lung cancer CT: `lung_cancer_ct_scan_images/`

| Item | Detail |
|---|---|
| Task | Three-class classification of lung CT slices: Benign, Malignant, Normal |
| Data | Kaggle `adityamahimkar/iqothnccd-lung-cancer-dataset` (IQ-OTH/NCCD). The notebook removes the duplicated nested copy by file hash and skips the unlabelled "Test cases" folder |
| Architecture | EfficientNet-B0, ImageNet-pretrained, input 224 px |
| Training configuration | 30 epochs, batch size 32, learning rate 3e-4, strong augmentation, dropout 0.4, weight decay 0.01, label smoothing 0.05, first 2 epochs with a frozen backbone, plateau scheduler, early stopping on macro-F1 (patience 5), class-weighted loss |

**Status:** the committed notebook has no saved outputs, so no results are available.

### 4.4 Malaria cell images: `malaria_images/`

| Item | Detail |
|---|---|
| Task | Binary classification of thin blood-smear cell images: Parasitized vs Uninfected |
| Data | Kaggle `iarunava/cell-images-for-detecting-malaria` (NIH/NLM). The notebook audits the data for a nested duplicate copy, non-image files, corrupt images, exact and near duplicates, and label conflicts |
| Split | Grouped by patient or slide: 15% test, then 15% of the remainder for validation |
| Architecture | ResNet-18, ImageNet-pretrained, input 128 px |
| Training configuration | 8 epochs, batch size 64, learning rate 1e-3, weight decay 1e-4 |

**Status:** the committed notebook has no saved outputs, so no results are available.

---

## 5. Limitations that apply to all models

1. **No external validation.** Every result comes from the dataset the model was trained on. None has been
   tested on data from another source, population or time period.
2. **Optimistic tabular estimates.** For the five cross-validated models, hyperparameters were chosen on an
   80% split of the same data that was later cross-validated, which can inflate the reported scores
   slightly.
3. **Default thresholds.** The tabular models use a 0.5 decision threshold. No threshold has been chosen
   for a clinical purpose, and none has been approved by a clinician.
4. **Data provenance and licensing.** The origin and licence of the tabular datasets (`DIA_006`, `DEN_004`,
   `LUN_014`, `MAL_010`, `PNE_012`, `CBCovid19EC`) are not recorded. The image datasets come from Kaggle,
   each under its own licence. Both must be confirmed before any commercial use (PRD section 14).
5. **Security of saved models.** `.joblib` files are Python pickles: loading one executes code stored in
   the file. Load only files from a trusted, verified source. The project's model architecture requires a
   recorded SHA-256 checksum and prefers non-executable formats (ONNX or safetensors) for deployment.
6. **Reproducibility.** The notebooks do not record library versions. Results should be reproduced in a
   pinned environment before deployment.
7. **Missing artefacts.** The trained weights of all four image models are not in the repository, and the
   COVID-19 blood-count dataset is not either.

---

## 6. Using a tabular model

```python
import joblib
import pandas as pd

# Only load files from a trusted source: joblib files can execute code when loaded.
model = joblib.load("models/diabetes_text/diabetes_gradient_boosting.joblib")

record = pd.DataFrame([{
    "gender": "Female", "age": 54.0, "hypertension": 0, "heart_disease": 0,
    "smoking_history": "never", "bmi": 27.3, "HbA1c_level": 6.1, "blood_glucose_level": 140,
}])
probability = model.predict_proba(record)[:, 1]
```

Inputs must use the same column names, units and category values as the training data. For the COVID-19
model, load the bundle and select `bundle["features"]` before calling `bundle["model"]`.

---

## 7. Sources

Each folder was copied unchanged from the branch below.

| Folder | Source branch | Commit |
|---|---|---|
| `diabetes_text/` | `model/diabetes(text)` | `1f476bb` |
| `dengue_text/` | `model/dengue(text)` | `72e02c2` |
| `lung_cancer_text/` | `model/lung-cancer(text)` | `e7ddb24` |
| `malaria_text/` | `model/malaria(text)` | `47bb804` |
| `pneumonia_text/` | `model/pneumonia(text)` | `e5de2b1` |
| `covid19_text/` | `model/covid-19` | `f5167b4` |
| `pneumonia_images/` | `pneumonia(images)` | `91bb9a6` |
| `covid19_chest_xray_images/` | `covid-19ChestXray(images)` | `ba15aff` |
| `lung_cancer_ct_scan_images/` | `lung_cancer_ct_scan(images)` | `9922352` |
| `malaria_images/` | `Malaria(images)` | `ce7933b` |
