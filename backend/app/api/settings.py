from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter(prefix="/api/settings", tags=["Settings"])

# Data model for system settings
class SystemSettings(BaseModel):
    sensitivity_threshold: float = 70.0  # Risk score threshold %
    auto_block_deepfakes: bool = True
    alert_notifications: bool = True
    webhook_url: str = ""

# In-memory settings state (replace with DB connection if needed)
current_settings = SystemSettings()

@router.get("", response_model=SystemSettings)
def get_settings():
    return current_settings

@router.put("", response_model=SystemSettings)
def update_settings(new_settings: SystemSettings):
    global current_settings
    current_settings = new_settings
    return current_settings