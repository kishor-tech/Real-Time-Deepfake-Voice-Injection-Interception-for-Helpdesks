# backend/app/services/call_service.py

import re
from typing import Optional

from app.database.connection import db

call_logs_collection = db["call_logs"]


def normalize_call(document: dict) -> dict:
    """Convert MongoDB documents to the API response format."""
    document.pop("_id", None)

    # Your Atlas test document uses CALL-TEST-... as its _id.
    # Preserve the call ID in the response's id field.
    if not document.get("id"):
        document["id"] = document.get("id") or ""

    if document.get("risk_score") is None:
        document["risk_score"] = document.get(
            "detection_result", {}
        ).get("risk_score", 0)

    return document


async def fetch_call_logs(
    search: str = "",
    status: str = "ALL",
) -> list[dict]:
    query = {}

    status_map = {
        "DEEPFAKE": "Deepfake Blocked",
        "VERIFIED": "Verified Human",
        "SUSPICIOUS": "Suspicious",
    }

    if status.upper() in status_map:
        query["status"] = status_map[status.upper()]
    elif status.upper() != "ALL":
        query["status"] = status

    if search.strip():
        pattern = re.escape(search.strip())
        query["$or"] = [
            {"caller_id": {"$regex": pattern, "$options": "i"}},
            {"id": {"$regex": pattern, "$options": "i"}},
            {"_id": {"$regex": pattern, "$options": "i"}},
        ]

    cursor = call_logs_collection.find(query).sort("created_at", -1)
    documents = await cursor.to_list(length=500)

    return [normalize_call(doc) for doc in documents]


async def fetch_metrics() -> dict:
    pipeline = [
        {
            "$group": {
                "_id": "$status",
                "count": {"$sum": 1},
            }
        }
    ]

    results = await call_logs_collection.aggregate(
        pipeline
    ).to_list(length=None)

    counts = {item["_id"]: item["count"] for item in results}

    return {
        "total_calls": sum(counts.values()),
        "deepfakes_blocked": counts.get("Deepfake Blocked", 0),
        "verified_human": counts.get("Verified Human", 0),
        "suspicious": counts.get("Suspicious", 0),
    }


async def fetch_call_by_id(call_id: str) -> Optional[dict]:
    document = await call_logs_collection.find_one({
        "$or": [
            {"id": call_id},
            {"_id": call_id},
        ]
    })

    if document is None:
        return None

    return normalize_call(document)