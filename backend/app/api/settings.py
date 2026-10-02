from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter(prefix="/api/settings", tags=["Settings"])

class SystemSettings(BaseModel):
    sensitivity_threshold: float = 80.0
    auto_block_deepfakes: bool = True
    desktop_notifications: bool = True
    security_alerts: bool = True
    sip_server: str = "sip.voiceguard.local"
    sip_port: str = "5060"
    api_key: str = "VGAI-••••••••••••"
    webhook_url: str = "https://example.com/webhook"


current_settings = SystemSettings()

@router.get("", response_model=SystemSettings)
def get_settings():
    return current_settings

@router.put("", response_model=SystemSettings)
def update_settings(new_settings: SystemSettings):
    global current_settings
    current_settings = new_settings
    return current_settings