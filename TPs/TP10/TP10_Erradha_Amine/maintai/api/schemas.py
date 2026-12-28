"""Contrat d'entrée et de sortie de l'API."""
from pydantic import BaseModel, ConfigDict, Field


class SensorReading(BaseModel):
    model_config = ConfigDict(extra="forbid", json_schema_extra={"examples": [
        {"temperature_c": 72.5, "vibration_mm_s": 6.1, "load_pct": 85, "runtime_hours": 15000}]})

    temperature_c: float = Field(ge=-40, le=150, description="Température (°C)")
    vibration_mm_s: float = Field(ge=0, le=50, description="Vitesse de vibration (mm/s)")
    load_pct: float = Field(ge=0, le=100, description="Charge (% du nominal)")
    runtime_hours: float = Field(ge=0, le=200_000, description="Heures de fonctionnement")


class Question(BaseModel):
    question: str = Field(min_length=3, max_length=500)


class Answer(BaseModel):
    answer: str
    sources: list[str]


class PredictionOut(BaseModel):
    failure_probability: float
    alert: bool
    threshold: float
    model_version: str


class HealthOut(BaseModel):
    status: str
    model_loaded: bool
