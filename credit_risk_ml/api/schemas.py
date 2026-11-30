"""Contrat d'entrée et de sortie de l'API."""

from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field

PayStatus = Annotated[int, Field(ge=-2, le=8)]
Bill = float
Payment = Annotated[float, Field(ge=0)]


class ClientFeatures(BaseModel):
    """Un client. SEX et MARRIAGE sont volontairement absents (décision D2)."""

    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)

    row_id: Annotated[int, Field(ge=0)] | None = None  # relie prédictions et labels
    LIMIT_BAL: Annotated[float, Field(gt=0)]
    AGE: Annotated[int, Field(ge=18, le=100)]
    EDUCATION: Annotated[int, Field(ge=0, le=6)]
    PAY_0: PayStatus
    PAY_2: PayStatus
    PAY_3: PayStatus
    PAY_4: PayStatus
    PAY_5: PayStatus
    PAY_6: PayStatus
    BILL_AMT1: Bill
    BILL_AMT2: Bill
    BILL_AMT3: Bill
    BILL_AMT4: Bill
    BILL_AMT5: Bill
    BILL_AMT6: Bill
    PAY_AMT1: Payment
    PAY_AMT2: Payment
    PAY_AMT3: Payment
    PAY_AMT4: Payment
    PAY_AMT5: Payment
    PAY_AMT6: Payment


class ModelIdentity(BaseModel):
    name: str
    alias: str
    version: str


class ModelInfo(ModelIdentity):
    run_id: str
    data_sha256: str
    gate_decision: str
    decision_threshold: float


class Prediction(BaseModel):
    row_id: int | None
    prediction: int
    probability: float
    threshold: float
    model: ModelIdentity


class Health(BaseModel):
    status: str


class ErrorBody(BaseModel):
    code: str
    message: str
    details: list[dict]
