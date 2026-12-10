# COVID-19 Model Catalogue

This catalogue covers the two models in the current `task.md` scope: one chest X-ray
image model and one blood-count-based text model. Other model artefacts from the former
project scope are not part of this active catalogue.

> **Clinical status:** These are research models, not clinically validated or approved
> diagnostic tools. Their outputs must not be presented as a confirmed diagnosis or as
> a substitute for professional care.

## Active models

| Model | Stored artefact | Input and output | Method | Available evaluation |
|---|---|---|---|---|
| COVID-19 image model | `trained_models/covid_image_model/covid(images).pt` | Chest X-ray image → Covid, Normal, or Viral pneumonia | EfficientNet-B0 | Validation macro-F1 0.980 at epoch 13. No test-set metrics are documented. |
| COVID-19 text model | `trained_models/covid_text_model/covid(text).joblib` | Age, sex, and complete blood count → RT-PCR positive/negative | Extra Trees | Held-out test accuracy 0.816, recall 0.600, and ROC-AUC 0.898. |

Both artefacts are present in their task.md `trained_models/` destinations. Evaluation
figures below are carried forward from the previous catalogue; they were not reproduced
as part of the folder migration.

## Image model

- **Artefact:** `trained_models/covid_image_model/covid(images).pt`
- **Classes:** Covid, Normal, Viral pneumonia.
- **Architecture:** EfficientNet-B0 with ImageNet-pretrained weights.
- **Dataset:** 307 cleaned images; the documented split is 193 training, 49 validation,
  and 65 test images.
- **Evaluation:** Best validation macro-F1 was 0.980 at epoch 13. Test-set metrics were
  not reported, so generalization performance is unknown.
- **Integration:** Use the image prediction flow specified by `task.md`
  (`POST /api/v1/predict/image`). Validate the uploaded image type and size before
  preprocessing or inference.
- **Loading note:** The `.pt` checkpoint must be loaded using the matching model
  architecture and preprocessing. Confirm its checkpoint structure against trusted
  training code before integrating it.

## Text model

- **Artefact:** `trained_models/covid_text_model/covid(text).joblib`
- **Task:** Predict an RT-PCR result from age, sex, and complete blood count features.
- **Algorithm:** Extra Trees classifier with median imputation.
- **Dataset:** 377 records; the documented evaluation used a stratified 80/20 split
  (301 training and 76 held-out test records), with repeated stratified 5-fold
  cross-validation on the training portion.
- **Reported metrics:**

  | Metric | Cross-validation mean | Held-out test |
  |---|---:|---:|
  | Accuracy | 0.793 | 0.816 |
  | Precision | 0.744 | 0.789 |
  | Recall | 0.584 | 0.600 |
  | F1 | 0.648 | 0.682 |
  | ROC-AUC | 0.841 | 0.898 |

- **Limitation:** The held-out recall means the model missed about 40% of positive
  cases in that test set. It must not be used to rule out COVID-19 or replace an RT-PCR
  test.
- **Integration:** Use the text prediction flow specified by `task.md`
  (`POST /api/v1/predict/text`). The request must match the model's training feature
  names, order, units, and encodings.
- **Loading note:** The previous catalogue documented this model as a bundle containing
  a pipeline and its feature list (`model` and `features`). Confirm the renamed
  `covid(text).joblib` has that structure before relying on it. Joblib files can
  execute code when loaded; load only trusted artefacts.

## Shared use and safety requirements

1. Keep the two models independent in the FastAPI backend, as specified by `task.md`.
2. Resolve artefact paths from the project root rather than depending on the process's
   current working directory.
3. Keep predictions as decision support only. Clearly communicate uncertainty and
   direct users to qualified medical care.
4. Do not let Gemini alter or overstate model results; explain the model output with
   appropriate limitations.
5. Before deployment, reproduce evaluation with the exact artefacts and preprocessing,
   verify dataset provenance and licences, and obtain clinical review.
