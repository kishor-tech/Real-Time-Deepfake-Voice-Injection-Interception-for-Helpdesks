from fastapi import APIRouter, UploadFile, File, HTTPException
from typing import Dict, Any
from app.ml.detector import detector_engine

router = APIRouter(prefix="/api/audio", tags=["Manual Audio Analysis"])

@router.post("/analyze", response_model=Dict[str, Any])
async def analyze_audio_file(file: UploadFile = File(...)):
    # Validate file type
    if not file.filename.endswith(('.wav', '.mp3', '.m4a', '.flac')):
        raise HTTPException(
            status_code=400, 
            detail="Unsupported file format. Please upload a WAV or MP3 audio file."
        )

    try:
        # Read uploaded binary audio content
        audio_bytes = await file.read()
        
        if len(audio_bytes) == 0:
            raise HTTPException(status_code=400, detail="Uploaded audio file is empty.")

        # Run feature extraction and inference via detector engine
        analysis_result = detector_engine.analyze_chunk(audio_bytes)

        return {
            "file_name": file.filename,
            "file_size_bytes": len(audio_bytes),
            "risk_score": analysis_result["risk_score"],
            "is_deepfake": analysis_result["is_deepfake"],
            "status": analysis_result["status"],
            "anomalies": analysis_result["anomalies"]
        }

    except Exception as e:
        raise HTTPException(
            status_code=500, 
            detail=f"An error occurred while processing the audio: {str(e)}"
        )