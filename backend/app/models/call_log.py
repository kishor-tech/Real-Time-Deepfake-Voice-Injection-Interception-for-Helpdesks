from pydantic import BaseModel
from typing import List, Optional, Any

class CallLogBase(BaseModel):
    caller_id: str
    agent: str = ""
    duration: Any = 0
    risk_score: float
    status: str
    attack_type: str = ""
    anomalies: List[str] = []
    call_id: Optional[str] = None
    customer_id: Optional[str] = None
    customer_name: Optional[str] = None
    agent_id: Optional[str] = None
    agent_name: Optional[str] = None
    detection_status: Optional[str] = None

class CallLogResponse(CallLogBase):
    id: str
    timestamp: str = ""

class MetricsResponse(BaseModel):
    total_calls: int
    deepfakes_blocked: int
    verified_human: int
    suspicious: int
    completed_calls: int = 0
    active_calls: int = 0
    pending_calls: int = 0