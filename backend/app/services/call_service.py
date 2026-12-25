# backend/app/services/call_service.py

import re
from typing import Optional
from datetime import datetime, timezone

from app.database.connection import db

call_logs_collection = db["call_logs"]


def normalize_call(document: dict) -> dict:
    """Convert MongoDB documents to the API response format."""
    document = dict(document)
    document.pop("_id", None)
    if not document.get("id"):
        document["id"] = document.get("call_id") or ""
    if not document.get("call_id"):
        document["call_id"] = document.get("id") or ""
    if not document.get("caller_id"):
        document["caller_id"] = document.get("customer_id") or ""
    if not document.get("agent"):
        document["agent"] = document.get("agent_name") or "Unassigned"
    timestamp = (
        document.get("timestamp")
        or document.get("created_at")
        or document.get("started_at")
        or document.get("start_time")
        or document.get("end_time")
    )
    if isinstance(timestamp, datetime):
        document["timestamp"] = timestamp.isoformat()
    elif timestamp:
        document["timestamp"] = str(timestamp)
    else:
        document["timestamp"] = ""
    for field in ("created_at", "start_time", "started_at", "end_time", "detection_updated_at"):
        value = document.get(field)
        if isinstance(value, datetime):
            document[field] = value.isoformat()

    if document.get("risk_score") is None:
        document["risk_score"] = document.get(
            "detection_result", {}
        ).get("risk_score", 0)

    status = str(document.get("status", "")).lower()
    duration = document.get("duration")
    valid_duration = False
    if isinstance(duration, (int, float)) and duration >= 0:
        valid_duration = True
    elif isinstance(duration, str):
        try:
            duration = float(duration)
            valid_duration = duration >= 0
        except (TypeError, ValueError):
            duration = None
    else:
        duration = None

    start_value = document.get("accepted_at") or document.get("started_at") or document.get("start_time") or document.get("created_at")
    end_value = document.get("end_time")

    def parse_datetime(value):
        if isinstance(value, datetime):
            return value
        if value:
            try:
                return datetime.fromisoformat(str(value).replace("Z", "+00:00"))
            except (TypeError, ValueError):
                return None
        return None

    start = parse_datetime(start_value)
    end = parse_datetime(end_value)
    if status in ("completed", "ended") and valid_duration:
        document["duration"] = int(duration)
    elif status in ("completed", "ended") and start and end:
        document["duration"] = max(0, int((end - start).total_seconds()))
    elif status == "active" and start:
        document["duration"] = max(0, int((datetime.now(timezone.utc) - start.replace(tzinfo=timezone.utc) if start.tzinfo is None else (datetime.now(timezone.utc) - start)).total_seconds()))
    elif not valid_duration:
        document["duration"] = None

    return document


async def fetch_call_logs(
    search: str = "",
    status: str = "ALL",
    current_user: dict = None,
) -> list[dict]:
    query = {}
    if current_user:
        user_id = str(current_user["_id"])
        query["customer_id" if current_user["role"] == "customer" else "agent_id"] = user_id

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
            {"customer_id": {"$regex": pattern, "$options": "i"}},
            {"customer_name": {"$regex": pattern, "$options": "i"}},
            {"id": {"$regex": pattern, "$options": "i"}},
            {"call_id": {"$regex": pattern, "$options": "i"}},
            {"agent_id": {"$regex": pattern, "$options": "i"}},
            {"agent_name": {"$regex": pattern, "$options": "i"}},
            {"_id": {"$regex": pattern, "$options": "i"}},
        ]

    cursor = call_logs_collection.find(query).sort("created_at", -1)
    documents = await cursor.to_list(length=500)

    return [normalize_call(doc) for doc in documents]


async def fetch_metrics(current_user: dict = None) -> dict:
    match = {}
    if current_user:
        user_id = str(current_user["_id"])
        match["customer_id" if current_user["role"] == "customer" else "agent_id"] = user_id
    documents = await call_logs_collection.find(match).to_list(length=500)
    counts = {}
    for document in documents:
        status = str(document.get("status", "")).lower()
        counts[status] = counts.get(status, 0) + 1

    deepfakes = sum(
        1 for document in documents
        if document.get("detection_status") == "DEEPFAKE_BLOCKED"
        or document.get("status") == "Deepfake Blocked"
    )
    verified = sum(
        1 for document in documents
        if document.get("detection_status") == "VERIFIED_HUMAN"
        or document.get("status") == "Verified Human"
    )

    return {
        "total_calls": len(documents),
        "deepfakes_blocked": deepfakes,
        "verified_human": verified,
        "suspicious": counts.get("suspicious", 0),
        "completed_calls": counts.get("completed", 0),
        "active_calls": counts.get("active", 0),
        "pending_calls": counts.get("ringing", 0) + counts.get("requested", 0),
    }


async def fetch_call_by_id(call_id: str, current_user: dict = None) -> Optional[dict]:
    query = {
        "$or": [
            {"id": call_id},
            {"_id": call_id},
        ]
    }
    if current_user:
        user_id = str(current_user["_id"])
        scope_field = "customer_id" if current_user["role"] == "customer" else "agent_id"
        query[scope_field] = user_id
    document = await call_logs_collection.find_one(query)

    if document is None:
        return None

    return normalize_call(document)


def build_authorized_query(current_user: dict, search: str = "", status: str = "ALL") -> dict:
    user_id = str(current_user["_id"])
    if current_user["role"] == "customer":
        query = {"customer_id": user_id}
    else:
        query = {"agent_id": user_id}

    if status.upper() != "ALL":
        status_map = {
            "DEEPFAKE": "Deepfake Blocked",
            "VERIFIED": "Verified Human",
            "SUSPICIOUS": "Suspicious",
        }
        query["status"] = status_map.get(status.upper(), status)

    if search.strip():
        pattern = re.escape(search.strip())
        query["$or"] = [
            {"caller_id": {"$regex": pattern, "$options": "i"}},
            {"customer_id": {"$regex": pattern, "$options": "i"}},
            {"customer_name": {"$regex": pattern, "$options": "i"}},
            {"id": {"$regex": pattern, "$options": "i"}},
            {"call_id": {"$regex": pattern, "$options": "i"}},
            {"agent_id": {"$regex": pattern, "$options": "i"}},
            {"agent_name": {"$regex": pattern, "$options": "i"}},
        ]
    return query


async def fetch_authorized_call_logs(current_user: dict, search: str = "", status: str = "ALL") -> list[dict]:
    query = build_authorized_query(current_user, search, status)
    cursor = call_logs_collection.find(query).sort("created_at", -1)
    documents = await cursor.to_list(length=None)
    return [normalize_call(document) for document in documents]


async def fetch_authorized_call_logs_page(
    current_user: dict,
    search: str = "",
    status: str = "ALL",
    page: int = 1,
    page_size: int = 20,
) -> dict:
    query = build_authorized_query(current_user, search, status)
    safe_page = max(1, page)
    safe_size = min(100, max(1, page_size))
    total = await call_logs_collection.count_documents(query)
    cursor = call_logs_collection.find(query).sort("created_at", -1).skip((safe_page - 1) * safe_size).limit(safe_size)
    documents = await cursor.to_list(length=safe_size)
    return {
        "records": [normalize_call(document) for document in documents],
        "total": total,
        "page": safe_page,
        "page_size": safe_size,
        "pages": max(1, (total + safe_size - 1) // safe_size),
    }