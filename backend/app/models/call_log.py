from pydantic import BaseModel
from typing import List, Optional

class CallLogBase(BaseModel):
    caller_id: str
    agent: str
    duration: str
    risk_score: float
    status: str
    attack_type: str
    anomalies: List[str]

class CallLogResponse(CallLogBase):
    id: str
    timestamp: str

class MetricsResponse(BaseModel):
    total_calls: int
    deepfakes_blocked: int
    verified_human: int
    suspicious: int