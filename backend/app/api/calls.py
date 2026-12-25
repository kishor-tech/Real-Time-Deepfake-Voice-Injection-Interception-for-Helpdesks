from datetime import datetime, timezone
from typing import Optional
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel

from app.api.auth import get_current_user, require_role
from app.database.connection import get_call_logs_collection

router = APIRouter(prefix="/api/calls", tags=["Live Calls"])


class CallAction(BaseModel):
    call_id: str


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def serialize_call(call: dict) -> dict:
    def iso(value):
        return value.isoformat() if hasattr(value, "isoformat") else (str(value) if value else None)
    return {
        "call_id": call.get("call_id"),
        "customer_id": str(call.get("customer_id", "")),
        "customer_name": call.get("customer_name"),
        "agent_id": str(call.get("agent_id", "")) if call.get("agent_id") else None,
        "agent_name": call.get("agent_name"),
        "status": call.get("status"),
        "start_time": iso(call.get("start_time")),
        "end_time": iso(call.get("end_time")),
        "duration": call.get("duration", 0),
        "risk_score": call.get("risk_score", 0.0),
        "detection_status": call.get("detection_status"),
        "anomalies": call.get("anomalies", []),
        "created_at": iso(call.get("created_at")),
    }


@router.get("/availability")
async def availability(current_user: dict = Depends(get_current_user)):
    from app.websocket.signaling import get_available_agent_count
    return {"available": get_available_agent_count() > 0, "agent_count": get_available_agent_count()}


@router.post("/request")
async def request_call(customer: dict = Depends(require_role("customer"))):
    calls = get_call_logs_collection()
    call_id = f"VG-{uuid4().hex[:12].upper()}"
    now = utc_now()
    record = {
        "call_id": call_id,
        "id": call_id,
        "caller_id": str(customer["_id"]),
        "customer_id": str(customer["_id"]),
        "customer_name": customer["name"],
        "agent_id": None,
        "agent_name": None,
        "status": "ringing",
        "created_at": now,
        "start_time": now,
        "end_time": None,
        "duration": 0,
        "risk_score": 0.0,
        "detection_status": "PENDING",
        "anomalies": [],
        "agent": "Unassigned",
    }
    await calls.insert_one(record)

    from app.websocket.signaling import notify_incoming_call
    await notify_incoming_call(record)
    return {"call": serialize_call(record)}


@router.post("/accept")
async def accept_call(data: CallAction, agent: dict = Depends(require_role("agent"))):
    calls = get_call_logs_collection()
    call = await calls.find_one({"call_id": data.call_id})
    if not call:
        raise HTTPException(status_code=404, detail="Call not found")
    if call["status"] not in ("ringing", "requested"):
        raise HTTPException(status_code=409, detail="Call is no longer available")

    await calls.update_one(
        {"call_id": data.call_id},
        {"$set": {
            "agent_id": str(agent["_id"]),
            "agent_name": agent["name"],
            "agent": agent["name"],
            "status": "active",
            "accepted_at": utc_now(),
        }},
    )
    call.update({
        "agent_id": str(agent["_id"]),
        "agent_name": agent["name"],
        "agent": agent["name"],
        "status": "active",
    })

    from app.websocket.signaling import notify_call_accepted
    await notify_call_accepted(call)
    return {"call": serialize_call(call)}


@router.post("/reject")
async def reject_call(data: CallAction, agent: dict = Depends(require_role("agent"))):
    calls = get_call_logs_collection()
    call = await calls.find_one({"call_id": data.call_id})
    if not call:
        raise HTTPException(status_code=404, detail="Call not found")
    if call["status"] not in ("ringing", "requested"):
        raise HTTPException(status_code=409, detail="Call is no longer available")

    await calls.update_one(
        {"call_id": data.call_id},
        {"$set": {
            "status": "rejected",
            "end_time": utc_now(),
            "agent_id": str(agent["_id"]),
            "agent_name": agent["name"],
            "agent": agent["name"],
        }},
    )
    call["status"] = "rejected"
    call["agent_id"] = str(agent["_id"])
    call["agent_name"] = agent["name"]
    call["agent"] = agent["name"]
    from app.websocket.signaling import notify_call_rejected
    await notify_call_rejected(call)
    return {"call": serialize_call(call)}


@router.post("/end")
async def end_call(data: CallAction, current_user: dict = Depends(get_current_user)):
    calls = get_call_logs_collection()
    call = await calls.find_one({"call_id": data.call_id})
    if not call:
        raise HTTPException(status_code=404, detail="Call not found")

    user_id = str(current_user["_id"])
    if user_id not in (call.get("customer_id"), call.get("agent_id")):
        raise HTTPException(status_code=403, detail="You are not a participant in this call")

    now = utc_now()
    started = call.get("accepted_at") or call.get("start_time") or now
    if started.tzinfo is None:
        started = started.replace(tzinfo=timezone.utc)
    duration = max(0, int((now - started).total_seconds()))
    await calls.update_one(
        {"call_id": data.call_id},
        {"$set": {"status": "completed", "end_time": now, "duration": duration}},
    )
    call.update({"status": "completed", "end_time": now, "duration": duration})
    from app.websocket.signaling import notify_call_ended
    await notify_call_ended(call)
    return {"call": serialize_call(call)}


@router.get("/history")
async def call_history(current_user: dict = Depends(get_current_user)):
    calls = get_call_logs_collection()
    user_id = str(current_user["_id"])
    role = current_user["role"]
    query = {"customer_id": user_id} if role == "customer" else {"agent_id": user_id}
    cursor = calls.find(query).sort("created_at", -1)
    records = await cursor.to_list(length=500)
    return {"calls": [serialize_call(call) for call in records]}
