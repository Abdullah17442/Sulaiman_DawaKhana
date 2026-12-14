from datetime import datetime

from pydantic import BaseModel, Field, model_validator


class TextPredictionRequest(BaseModel):
    text: str | None = Field(default=None, min_length=1, max_length=4000)
    conversation_id: str | None = None
    sex: str | int | float | None = None
    age: float | None = Field(default=None, ge=0, le=120)
    leukocytes: float | None = Field(default=None, ge=0)
    neutrophilsP: float | None = Field(default=None, ge=0)
    lymphocytesP: float | None = Field(default=None, ge=0)
    monocytesP: float | None = Field(default=None, ge=0)
    eosinophilsP: float | None = Field(default=None, ge=0)
    basophilsP: float | None = Field(default=None, ge=0)
    neutrophils: float | None = Field(default=None, ge=0)
    lymphocytes: float | None = Field(default=None, ge=0)
    monocytes: float | None = Field(default=None, ge=0)
    eosinophils: float | None = Field(default=None, ge=0)
    basophils: float | None = Field(default=None, ge=0)
    redbloodcells: float | None = Field(default=None, ge=0)
    mcv: float | None = Field(default=None, ge=0)
    mch: float | None = Field(default=None, ge=0)
    mchc: float | None = Field(default=None, ge=0)
    rdwP: float | None = Field(default=None, ge=0)
    hemoglobin: float | None = Field(default=None, ge=0)
    hematocritP: float | None = Field(default=None, ge=0)
    platelets: float | None = Field(default=None, ge=0)
    mpv: float | None = Field(default=None, ge=0)

    @model_validator(mode="after")
    def validate_input(self) -> "TextPredictionRequest":
        if self.text:
            return self
        structured_fields = [
            "sex",
            "age",
            "leukocytes",
            "neutrophilsP",
            "lymphocytesP",
            "monocytesP",
            "eosinophilsP",
            "basophilsP",
            "neutrophils",
            "lymphocytes",
            "monocytes",
            "eosinophils",
            "basophils",
            "redbloodcells",
            "mcv",
            "mch",
            "mchc",
            "rdwP",
            "hemoglobin",
            "hematocritP",
            "platelets",
            "mpv",
        ]
        missing = [name for name in structured_fields if getattr(self, name) is None]
        if missing:
            raise ValueError(
                "Provide text or all structured blood-count fields; "
                f"missing: {', '.join(missing)}"
            )
        return self


class PredictionResponse(BaseModel):
    prediction_id: str
    conversation_id: str | None
    model_type: str
    prediction: str
    confidence: float | None = None
    guidance: str
    created_at: datetime
