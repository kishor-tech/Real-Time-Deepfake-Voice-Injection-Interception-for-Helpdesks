import os
import time
from datetime import datetime, timezone
from typing import Dict

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query
from jose import jwt, JWTError
from bson import ObjectId

from app.database.connection import get_auth_users_collection, get_call_logs_collection
from app.ml.detector import detector_engine

router = APIRouter(tags=["Call Signaling"])
SECRET_KEY = os.getenv("JWT_SECRET_KEY")
ALGORITHM = "HS256"

agent_sockets: Dict[str, WebSocket] = {}
user_sockets: Dict[str, WebSocket] = {}
agent_heartbeats: Dict[str, float] = {}


def get_available_agent_count() -> int:
    return len(agent_sockets)


def public_call(call: dict) -> dict:
    def json_value(value):
        if isinstance(value, (datetime,)):
            return value.isoformat()
        if hasattr(value, "__str__") and value.__class__.__module__.startswith("bson"):
            return str(value)
        return value

    return {
        "call_id": call.get("call_id"),
        "customer_id": str(call.get("customer_id", "")),
        "customer_name": call.get("customer_name"),
        "agent_id": str(call.get("agent_id", "")) if call.get("agent_id") else None,
        "agent_name": call.get("agent_name"),
        "status": call.get("status"),
        "start_time": json_value(call.get("start_time")),
        "end_time": json_value(call.get("end_time")),
        "duration": call.get("duration", 0),
        "risk_score": call.get("risk_score", 0.0),
        "detection_status": call.get("detection_status"),
        "anomalies": call.get("anomalies", []),
        "created_at": json_value(call.get("created_at")),
    }


async def authenticate_socket(token: str):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = payload.get("sub")
        if not user_id:
            return None
        users = get_auth_users_collection()
        return await users.find_one({"_id": ObjectId(user_id)})
    except (JWTError, Exception):
        return None


async def notify_incoming_call(call: dict):
    payload = {"type": "incoming_call", "call": public_call(call)}
    for socket in list(agent_sockets.values()):
        try:
            await socket.send_json(payload)
        except Exception:
            pass


async def notify_call_accepted(call: dict):
    payload = {"type": "call_accepted", "call": public_call(call)}
    customer_id = str(call.get("customer_id", ""))
    agent_id = str(call.get("agent_id", ""))
    for key in (customer_id, agent_id):
        socket = user_sockets.get(key)
        if socket:
            try:
                await socket.send_json(payload)
            except Exception:
                pass


async def notify_call_rejected(call: dict):
    payload = {"type": "call_rejected", "call": public_call(call)}
    customer_id = str(call.get("customer_id", ""))
    socket = user_sockets.get(customer_id)
    if socket:
        try:
            await socket.send_json(payload)
        except Exception:
            pass


async def notify_call_ended(call: dict):
    payload = {"type": "call_ended", "call": public_call(call)}
    for key in (str(call.get("customer_id", "")), str(call.get("agent_id", ""))):
        socket = user_sockets.get(key)
        if socket:
            try:
                await socket.send_json(payload)
            except Exception:
                pass


@router.websocket("/ws/calls")
async def call_lobby(websocket: WebSocket, token: str = Query(...)):
    user = await authenticate_socket(token)
    if not user:
        await websocket.close(code=1008, reason="Unauthorized")
        return
    await websocket.accept()
    user_id = str(user["_id"])
    role = user.get("role")
    user_sockets[user_id] = websocket
    if role == "agent":
        agent_sockets[user_id] = websocket
        agent_heartbeats[user_id] = time.monotonic()

    try:
        await websocket.send_json({"type": "lobby_connected", "user": {"id": user_id, "name": user["name"], "role": role}})
        while True:
            message = await websocket.receive_json()
            if message.get("type") == "ping" and role == "agent":
                agent_heartbeats[user_id] = time.monotonic()
                await websocket.send_json({"type": "pong"})
                continue
            call_id = message.get("call_id")
            if not call_id:
                continue

            calls = get_call_logs_collection()
            call = await calls.find_one({"call_id": call_id})
            if not call:
                await websocket.send_json({"type": "error", "error": "Call not found"})
                continue

            participants = {str(call.get("customer_id", "")), str(call.get("agent_id", ""))}
            if user_id not in participants:
                await websocket.send_json({"type": "error", "error": "Not authorized for this call"})
                continue

            if message.get("type") in ("offer", "answer", "ice-candidate"):
                recipient_id = str(call["agent_id"]) if role == "customer" else str(call["customer_id"])
                recipient = user_sockets.get(recipient_id)
                if recipient:
                    await recipient.send_json({
                        "type": message["type"],
                        "call_id": call_id,
                        "payload": message.get("payload"),
                    })
    except WebSocketDisconnect:
        pass
    finally:
        user_sockets.pop(user_id, None)
        if role == "agent":
            agent_sockets.pop(user_id, None)
            agent_heartbeats.pop(user_id, None)


@router.websocket("/ws/detection/{call_id}")
async def detection_stream(websocket: WebSocket, call_id: str, token: str = Query(...)):
    user = await authenticate_socket(token)
    if not user or user.get("role") != "customer":
        await websocket.close(code=1008, reason="Unauthorized")
        return

    calls = get_call_logs_collection()
    call = await calls.find_one({"call_id": call_id})
    if not call or str(call.get("customer_id")) != str(user["_id"]):
        await websocket.close(code=1008, reason="Not authorized for this call")
        return

    await websocket.accept()
    try:
        while True:
            audio = await websocket.receive_bytes()
            analysis = await __import__("asyncio").to_thread(detector_engine.analyze_chunk, audio)
            result = {
                "risk_score": analysis["risk_score"],
                "is_deepfake": analysis["is_deepfake"],
                "status": analysis["status"],
                "anomalies": analysis["anomalies"],
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
            await calls.update_one(
                {"call_id": call_id},
                {"$set": {
                    "risk_score": result["risk_score"],
                    "detection_status": result["status"],
                    "anomalies": result["anomalies"],
                    "detection_updated_at": datetime.now(timezone.utc),
                }},
            )
            agent_id = str(call.get("agent_id", ""))
            agent_socket = agent_sockets.get(agent_id)
            if agent_socket:
                await agent_socket.send_json({"type": "detection_update", "call_id": call_id, "result": result})
    except WebSocketDisconnect:
        pass
    except Exception as exc:
        await websocket.close(code=1011, reason=f"Detection error: {exc}")
