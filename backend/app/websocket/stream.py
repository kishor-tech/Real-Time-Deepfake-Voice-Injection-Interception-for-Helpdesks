from fastapi import APIRouter, WebSocket, WebSocketDisconnect
import json
import random
import asyncio

router = APIRouter(tags=["WebSocket Stream"])

@router.websocket("/ws/audio-stream")
async def audio_stream_endpoint(websocket: WebSocket):
    await websocket.accept()
    print("Client connected to real-time audio stream")
    
    try:
        while True:
            # Receive audio byte chunks or base64 payloads
            data = await websocket.receive_bytes()
            
            # Simulated ML inference pipeline response
            # In production: pass `data` to your `app/ml/detector.py` model
            risk_score = round(random.uniform(5.0, 95.0), 1)
            is_deepfake = risk_score > 75.0
            
            response_payload = {
                "chunk_processed": True,
                "risk_score": risk_score,
                "is_deepfake": is_deepfake,
                "status": "ALERT_BLOCK" if is_deepfake else "CLEAR"
            }
            
            await websocket.send_text(json.dumps(response_payload))
            await asyncio.sleep(0.1)
            
    except WebSocketDisconnect:
        print("Client disconnected from audio stream")