# Read-only model inventory

**Status:** metadata-only snapshot; not a model validation, approval, or provenance attestation.
**Owner:** Member 2.
**Date:** 2026-12-08.
**Method:** listed paths, filenames, extensions, and filesystem sizes only. No `.joblib` or `.pt` contents were read, loaded, deserialized, executed, hashed, or trained. No ONNX or safetensors files were found by extension.
**Inventory granularity:** The ten legacy-folder rows summarize non-artifact files by count, extension counts, and folder total bytes. The `.joblib` and `.pt` entries are listed individually with path, extension, and size. Plugin placeholders are summarized by folder path, extension counts, file count, and total bytes; their individual filenames and sizes are not listed.

## Legacy model folders

| Folder under `models/` | Files | Total bytes | Extensions and counts |
|---|---:|---:|---|
| `covid19_chest_xray_images/` | 2 | 17,316,353 | `.ipynb` 1, `.pt` 1 |
| `covid19_text/` | 2 | 6,935,264 | `.ipynb` 1, `.joblib` 1 |
| `dengue_text/` | 8 | 4,936,354 | `.csv` 1, `.ipynb` 1, `.joblib` 1, `.md` 1, `.png` 4 |
| `diabetes_text/` | 8 | 4,291,943 | `.csv` 1, `.ipynb` 1, `.joblib` 1, `.md` 1, `.png` 4 |
| `lung_cancer_ct_scan_images/` | 2 | 16,394,397 | `.ipynb` 1, `.pt` 1 |
| `lung_cancer_text/` | 8 | 461,041 | `.csv` 1, `.ipynb` 1, `.joblib` 1, `.md` 1, `.png` 4 |
| `malaria_images/` | 2 | 44,830,964 | `.ipynb` 1, `.pt` 1 |
| `malaria_text/` | 8 | 349,148 | `.csv` 1, `.ipynb` 1, `.joblib` 1, `.md` 1, `.png` 4 |
| `pneumonia_images/` | 2 | 17,867,043 | `.ipynb` 1, `.pt` 1 |
| `pneumonia_text/` | 8 | 6,708,777 | `.csv` 1, `.ipynb` 1, `.joblib` 1, `.md` 1, `.png` 4 |

## Files with `.joblib` or `.pt` extensions (metadata only)

| Path | Extension | Bytes |
|---|---:|---:|
| `models/covid19_chest_xray_images/covid(images).pt` | `.pt` | 16,339,119 |
| `models/covid19_text/covid_cbc_extra_trees.joblib` | `.joblib` | 6,865,624 |
| `models/dengue_text/dengue_random_forest.joblib` | `.joblib` | 4,650,152 |
| `models/diabetes_text/diabetes_gradient_boosting.joblib` | `.joblib` | 368,450 |
| `models/lung_cancer_ct_scan_images/Lung-cancer-CT-Scan(IMG).pt` | `.pt` | 16,339,567 |
| `models/lung_cancer_text/lung_cancer_logistic_regression.joblib` | `.joblib` | 3,774 |
| `models/malaria_images/Malaria(IMG).pt` | `.pt` | 44,780,555 |
| `models/malaria_text/malaria_logistic_regression.joblib` | `.joblib` | 17,655 |
| `models/pneumonia_images/pnemonia(images).pt` | `.pt` | 17,019,919 |
| `models/pneumonia_text/pneumonia_random_forest.joblib` | `.joblib` | 6,137,192 |

There are six `.joblib` and four `.pt` files. These are extension-based findings only; file contents and serialization formats were not independently inspected. The repository contract treats these formats as pickle-like and requires hash verification before loading. No `.onnx` or `.safetensors` files were found by extension.

## Plugin placeholder folders

Each listed folder contains 14 files totaling 1,333 bytes: four `.json`, one `.md`, seven `.py`, one `.txt`, and one `.yaml`. These counts and sizes do not establish executable behavior; the manifests/configs are placeholders and the Python files are structure-only.

- `models/covid19/cbc_pcr_model/`
- `models/covid19/xray_model/`
- `models/dengue/cbc_ns1_model/`
- `models/diabetes/glucose_risk_model/`
- `models/lung_cancer/ct_slice_model/`
- `models/lung_cancer/symptom_risk_model/`
- `models/malaria/blood_smear_model/`
- `models/malaria/symptom_outcome_model/`
- `models/pneumonia/admission_risk_model/`
- `models/pneumonia/xray_model/`

The registry YAML files contain comments only. The plugin manifests contain placeholder status text; the per-model config files contain comments saying thresholds remain null until supplied by a clinician.

## Documented discrepancies and limitations

- **Four `.pt` files:** the files listed above exist in the repository. [`models/model.md`](../../models/model.md) says the trained image weights are not in the repository. The filenames/extensions and sizes do not establish the files' identity or provenance. Reconcile this discrepancy from trusted provenance before any load; no contents were inspected.
- **Known limitations recorded by the assignment/catalogue:** dengue has a documented 40-row unit mismatch; malaria uses features described as near-target; pneumonia depends on hospital measurements users may not have; COVID-19 features remain undecided and its source dataset is documented as absent.
- [`models/model.md`](../../models/model.md) states that model results lack external validation and dataset provenance/licensing is not recorded. No model has a clinical approval, and thresholds remain null per [`docs/API_CONTRACT.md`](../../docs/API_CONTRACT.md), sections 6.2-6.4.
- [`docs/model_registry.md`](../../docs/model_registry.md) is structure-only. This inventory does not replace the required registry specification, conversion report, evaluation template, or unit-conversion tests.

## Unit-conversion note (draft, not code)

The Member 2 assignment calls out UCUM handling and the `10^3/uL` versus `10^9/L` mismatch. This note records only the unit relationship to investigate; it does not define clinical plausibility limits or authorize conversion:

| Observed notation | Candidate normalized notation | Draft handling |
|---|---|---|
| `10^3/uL` | `10^9/L` | These notations represent the same scale mathematically. Confirm accepted UCUM spellings and dataset column semantics before normalizing. |
| Missing, unknown, or conflicting unit | None | Do not guess or silently convert; mark the input unresolved and obtain data-owner review. |
| Unit appears probably wrong for the value | None | B2.3 requires rejection rather than conversion. Do not run that model; caller fallback mapping is pending the approved interface. Detection criteria are not supplied; keep this behavior unimplemented pending an approved data/clinical rule. |
| Implausible-value detection | Not defined | No numeric bounds are supplied here. CLIN/data-owner review is required before any plausibility rule is specified. |

## Evidence sources

Filesystem metadata was collected without reading model artifact contents. Descriptive limitations above come from the [Member 2 assignment](./prompt-m2-models.md), [`models/model.md`](../../models/model.md), and the draft [`docs/API_CONTRACT.md`](../../docs/API_CONTRACT.md). The [MVP PRD](./GeneralDoctor_AI_New_MVP_PRD_v1_1.pdf) excludes disease diagnosis and diagnosis from X-ray, CT, or blood-smear images; this inventory makes no clinical-use recommendation.
