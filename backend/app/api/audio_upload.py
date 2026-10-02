from fastapi import APIRouter, UploadFile, File, HTTPException
from typing import Dict, Any
from app.ml.detector import detector_engine

router = APIRouter(prefix="/api/audio", tags=["Manual Audio Analysis"])

@router.post("/analyze", response_model=Dict[str, Any])
async def analyze_audio_file(file: UploadFile = File(...)):
    if not file.filename.lower().endswith(('.wav', '.mp3', '.m4a', '.flac', '.ogg')):
        raise HTTPException(
            status_code=400, 
            detail="Unsupported audio format. Supported: WAV, MP3, M4A, FLAC, OGG."
        )

    try:
        audio_bytes = await file.read()
        if not audio_bytes:
            raise HTTPException(status_code=400, detail="Uploaded file is empty.")

        analysis = detector_engine.analyze_chunk(audio_bytes)

        return {
            "file_name": file.filename,
            "file_size_bytes": len(audio_bytes),
            "risk_score": analysis["risk_score"],
            "is_deepfake": analysis["is_deepfake"],
            "status": analysis["status"],
            "anomalies": analysis["anomalies"]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Audio processing failure: {str(e)}")