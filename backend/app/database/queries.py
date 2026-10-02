from app.database.connection import get_call_logs_collection, get_settings_collection
from typing import List, Optional

async def insert_call_log(log_data: dict):
    collection = get_call_logs_collection()
    await collection.insert_one(log_data)

async def get_logs(search: str = "", status: str = "ALL") -> List[dict]:
    collection = get_call_logs_collection()
    query = {}

    if search:
        query["$or"] = [
            {"_id": {"$regex": search, "$options": "i"}},
            {"caller_id": {"$regex": search, "$options": "i"}}
        ]

    if status != "ALL":
        status_map = {
            "DEEPFAKE": "Deepfake Blocked",
            "VERIFIED": "Verified Human",
            "SUSPICIOUS": "Suspicious"
        }
        if status in status_map:
            query["detection_result.status"] = status_map[status]

    cursor = collection.find(query).sort("created_at", -1)
    logs = await cursor.to_list(length=100)
    return logs

async def get_metrics():
    collection = get_call_logs_collection()
    total = await collection.count_documents({})
    deepfakes = await collection.count_documents({"detection_result.is_deepfake": True})
    verified = await collection.count_documents({"detection_result.status": "Verified Human"})
    return {
        "total_calls": total,
        "deepfakes_blocked": deepfakes,
        "verified_human": verified
    }