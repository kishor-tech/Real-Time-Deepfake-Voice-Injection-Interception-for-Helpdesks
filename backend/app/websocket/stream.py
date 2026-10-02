import asyncio
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from app.ml.detector import detector_engine

router = APIRouter(tags=["WebSocket Stream"])

@router.websocket("/ws/audio-stream")
async def audio_stream_endpoint(websocket: WebSocket):
    await websocket.accept()
    print("Client connected to real-time audio stream")
    
    try:
        while True:
            # Receive raw audio PCM bytes from browser / test harness
            audio_bytes = await websocket.receive_bytes()
            
            # Non-blocking CPU model inference
            analysis = await asyncio.to_thread(detector_engine.analyze_chunk, audio_bytes)
            
            response_payload = {
                "chunk_processed": True,
                "risk_score": analysis.get("risk_score", 0.0),
                "is_deepfake": analysis.get("is_deepfake", False),
                "status": analysis.get("status", "VERIFIED_HUMAN"),
                "anomalies": analysis.get("anomalies", [])
            }
            
            await websocket.send_json(response_payload)
            
    except WebSocketDisconnect:
        print("Client disconnected from audio stream")
    except Exception as e:
        print(f"Streaming error: {e}")
        await websocket.close(code=1011, reason="Stream processing error")