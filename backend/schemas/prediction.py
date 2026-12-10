from datetime import datetime

from pydantic import BaseModel, Field


class TextPredictionRequest(BaseModel):
    text: str = Field(min_length=1, max_length=4000)
    conversation_id: str | None = None


class PredictionResponse(BaseModel):
    prediction_id: str
    conversation_id: str | None
    model_type: str
    prediction: str
    confidence: float | None = None
    guidance: str
    created_at: datetime
