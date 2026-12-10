"""Coordinates prediction API requests with prediction services."""

from backend.services.prediction_service import PredictionService


class PredictionController:
    def __init__(self, service: PredictionService | None = None) -> None:
        self.service = service or PredictionService()
