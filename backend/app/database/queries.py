from app.database.connection import get_call_logs_collection, get_settings_collection
from typing import List, Dict, Any, Optional


async def insert_call_log(log_data: Dict[str, Any]) -> str:
    """Inserts a new call analysis log document."""
    collection = get_call_logs_collection()
    result = await collection.insert_one(log_data)
    return str(result.inserted_id)


async def get_logs(search: str = "", status: str = "ALL") -> List[Dict[str, Any]]:
    """Fetches logs with regex search and status filtering."""
    collection = get_call_logs_collection()
    query: Dict[str, Any] = {}

    if search.strip():
        query["$or"] = [
            {"id": {"$regex": search, "$options": "i"}},
            {"_id": {"$regex": search, "$options": "i"}},
            {"caller_id": {"$regex": search, "$options": "i"}},
            {"agent": {"$regex": search, "$options": "i"}}
        ]

    if status != "ALL":
        status_map = {
            "DEEPFAKE": "Deepfake Blocked",
            "VERIFIED": "Verified Human",
            "SUSPICIOUS": "Suspicious"
        }
        if status in status_map:
            query["status"] = status_map[status]

    # Return newest calls first
    cursor = collection.find(query).sort("created_at", -1)
    logs = await cursor.to_list(length=100)
    return logs

async def get_call_by_id(call_id: str) -> Optional[Dict[str, Any]]:
    """Retrieves a single call session by ID."""
    collection = get_call_logs_collection()
    return await collection.find_one({"$or": [{"_id": call_id}, {"id": call_id}]})


async def get_metrics() -> Dict[str, int]:
    """Computes total counts for top-level dashboard metrics."""
    collection = get_call_logs_collection()
    total = await collection.count_documents({})
    deepfakes = await collection.count_documents({
        "$or": [
            {"status": "Deepfake Blocked"},
            {"risk_score": {"$gte": 80.0}}
        ]
    })
    verified = await collection.count_documents({
        "status": "Verified Human"
    })

    return {
        "total_calls": total,
        "deepfakes_blocked": deepfakes,
        "verified_human": verified
    }

async def get_system_settings() -> Dict[str, Any]:
    """Retrieves current global detection settings."""
    collection = get_settings_collection()
    settings = await collection.find_one({"_id": "global_config"})
    if not settings:
        default_settings = {
            "_id": "global_config",
            "sensitivity_threshold": 80.0,
            "auto_block_deepfakes": True,
            "desktop_notifications": True,
            "security_alerts": True,
            "sip_server": "sip.voiceguard.local",
            "sip_port": "5060",
            "api_key": "VGAI-••••••••••••",
            "webhook_url": "https://example.com/webhook"
        }
        await collection.insert_one(default_settings)
        return default_settings
    return settings

async def update_system_settings(new_settings: Dict[str, Any]) -> Dict[str, Any]:
    """Upserts global detection thresholds."""
    collection = get_settings_collection()
    await collection.update_one(
        {"_id": "global_config"},
        {"$set": new_settings},
        upsert=True
    )
    return new_settings