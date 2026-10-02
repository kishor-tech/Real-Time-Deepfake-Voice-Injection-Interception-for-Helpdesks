from fastapi import APIRouter, WebSocket, WebSocketDisconnect
import json
from app.ml.detector import detector_engine

router = APIRouter(tags=["WebSocket Stream"])

@router.websocket("/ws/audio-stream")
async def audio_stream_endpoint(websocket: WebSocket):
    await websocket.accept()
    print("Client connected to real-time audio stream")
    
    try:
        while True:
            # Receive raw audio bytes stream from frontend / WebRTC
            audio_bytes = await websocket.receive_bytes()
            
            # Pass raw byte stream directly to VoiceDeepfakeDetector
            analysis = detector_engine.analyze_chunk(audio_bytes)
            
            # Structure response payload for UI alerts
            response_payload = {
                "chunk_processed": True,
                "risk_score": analysis["risk_score"],
                "is_deepfake": analysis["is_deepfake"],
                "status": analysis["status"],
                "anomalies": analysis["anomalies"]
            }
            
            await websocket.send_text(json.dumps(response_payload))
            
    except WebSocketDisconnect:
        print("Client disconnected from audio stream")