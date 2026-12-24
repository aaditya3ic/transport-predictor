from datetime import datetime
from enum import Enum
from typing import Optional
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

app = FastAPI(title="Transport Delay Predictor API")

@app.api_route("/health", methods=["GET", "HEAD"])
def health_check():
    return {"status": "ok"}

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "https://transport-predictor.vercel.app",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class DelaySeverity(str, Enum):
    ON_TIME = "ON_TIME"
    MODERATE_DELAY = "MODERATE_DELAY"
    SEVERE_DELAY = "SEVERE_DELAY"


class FlightPredictRequest(BaseModel):
    airline_code: str = Field(..., examples=["6E"])
    flight_number: str = Field(..., examples=["6E-2045"])
    origin_airport: str = Field(..., examples=["DEL"])
    destination_airport: str = Field(..., examples=["BOM"])
    departure_time: datetime
    visibility_meters: Optional[float] = Field(5000.0)
    wind_speed_kmh: Optional[float] = Field(12.0)


class PredictionResponse(BaseModel):
    service_type: str
    identifier: str
    predicted_delay_minutes: int
    delay_probability: float
    status: DelaySeverity
    risk_factors: list[str]


class TrainPredictRequest(BaseModel):
    train_number: str = Field(..., examples=["12555"])
    train_type: str = Field("Express", examples=["Rajdhani"])
    origin_station: str = Field(..., examples=["NDLS"])
    destination_station: str = Field(..., examples=["GKP"])
    scheduled_departure: datetime
    fog_index: Optional[float] = Field(0.0, ge=0.0, le=1.0)
    prior_delay_minutes: Optional[int] = Field(0)


def classify_delay(minutes: int) -> DelaySeverity:
    if minutes <= 15:
        return DelaySeverity.ON_TIME
    if minutes <= 45:
        return DelaySeverity.MODERATE_DELAY
    return DelaySeverity.SEVERE_DELAY


@app.get("/")
def root():
    return {
        "status": "active",
        "service": "Dual Domestic Transit Predictor (India)",
        "version": "1.0.0",
    }


@app.post("/api/predict/flight", response_model=PredictionResponse)
def predict_flight_delay(payload: FlightPredictRequest):
    factors = []
    base_delay = 5
    prob = 0.15

    if payload.visibility_meters is not None and payload.visibility_meters < 1000:
        base_delay += 40
        prob += 0.50
        factors.append("Low runway visual range (fog alert)")

    dep_hour = payload.departure_time.hour
    if payload.origin_airport in ["DEL", "BOM"] and 18 <= dep_hour <= 21:
        base_delay += 20
        prob += 0.25
        factors.append("High airspace congestion during evening departure window")

    return PredictionResponse(
        service_type="FLIGHT",
        identifier=f"{payload.airline_code} {payload.flight_number}",
        predicted_delay_minutes=base_delay,
        delay_probability=round(min(prob, 0.99), 2),
        status=classify_delay(base_delay),
        risk_factors=factors or ["Normal operating conditions"],
    )


@app.post("/api/predict/train", response_model=PredictionResponse)
def predict_train_delay(payload: TrainPredictRequest):
    factors = []
    base_delay = payload.prior_delay_minutes or 0
    prob = 0.20

    if base_delay > 0:
        cascading = int(base_delay * 0.4)
        base_delay += cascading
        prob += 0.35
        factors.append(f"Cascading schedule recovery delay (+{cascading} min)")

    if payload.fog_index is not None and payload.fog_index > 0.4:
        fog_delay = int(payload.fog_index * 60)
        base_delay += fog_delay
        prob += 0.40
        factors.append("Dense northern rail track fog caution speed restrictions")

    if payload.train_type.lower() in ["rajdhani", "shatabdi", "vande bharat"]:
        base_delay = max(0, base_delay - 15)
        factors.append("High route track clearance priority")

    return PredictionResponse(
        service_type="TRAIN",
        identifier=f"{payload.train_number} ({payload.train_type})",
        predicted_delay_minutes=base_delay,
        delay_probability=round(min(prob, 0.99), 2),
        status=classify_delay(base_delay),
        risk_factors=factors or ["Track schedule running on time"],
    )