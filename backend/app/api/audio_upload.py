import asyncio
from typing import Any, Dict, List, Tuple

import miniaudio
import numpy as np
from fastapi import APIRouter, File, HTTPException, UploadFile

from app.api.settings import current_settings
from app.ml.detector import detector_engine

router = APIRouter(prefix="/api/audio", tags=["Manual Audio Analysis"])

ALLOWED_EXTENSIONS = (".wav", ".mp3", ".m4a", ".flac", ".ogg")
TARGET_SR = 16000
TARGET_SAMPLES = TARGET_SR * 3  # 3 seconds at 16kHz


def evaluate_against_threshold(risk_score: float, threshold: float) -> Tuple[bool, str, List[str]]:
    is_deepfake = risk_score >= threshold
    status = "DEEPFAKE_BLOCKED" if is_deepfake else "VERIFIED_HUMAN"
    anomalies: List[str] = []
    if is_deepfake:
        anomalies.append(f"Risk score ({risk_score}%) met or exceeded threshold ({threshold}%)")
        anomalies.append("Spectral artifact / Vocoder phase anomaly")
    return is_deepfake, status, anomalies


def _decode_file_to_pcm_chunk(audio_bytes: bytes) -> bytes:
    decoded = miniaudio.decode(
        audio_bytes,
        sample_rate=TARGET_SR,
        nchannels=1,
        output_format=miniaudio.SampleFormat.SIGNED16,
    )

    samples = np.frombuffer(decoded.samples, dtype=np.int16).astype(np.float32) / 32768.0
    if samples.size == 0:
        raise ValueError("Decoded audio contains zero samples.")

    # Trim to 3 seconds first so long files (like 14s clips) process quickly
    samples = samples[:TARGET_SAMPLES]

    peak = float(np.max(np.abs(samples)))
    if peak > 1e-6:
        samples = samples / peak

    if samples.shape[0] < TARGET_SAMPLES:
        samples = np.pad(samples, (0, TARGET_SAMPLES - samples.shape[0]))

    pcm_int16 = (np.clip(samples, -1.0, 1.0) * 32767.0).astype(np.int16)
    return pcm_int16.tobytes()


def _run_analysis(audio_bytes: bytes, threshold: float) -> Dict[str, Any]:
    pcm_chunk = _decode_file_to_pcm_chunk(audio_bytes)
    analysis = detector_engine.analyze_chunk(pcm_chunk)
    risk_score = round(float(analysis.get("risk_score", 0.0)), 1)
    is_deepfake, status, anomalies = evaluate_against_threshold(risk_score, threshold)
    return {
        "risk_score": risk_score,
        "is_deepfake": is_deepfake,
        "status": status,
        "anomalies": anomalies,
    }


@router.post("/analyze", response_model=Dict[str, Any])
async def analyze_audio_file(file: UploadFile = File(...)):
    filename = file.filename or ""
    if not filename.lower().endswith(ALLOWED_EXTENSIONS):
        raise HTTPException(
            status_code=400,
            detail="Unsupported audio format. Supported: WAV, MP3, M4A, FLAC, OGG.",
        )

    try:
        audio_bytes = await file.read()
        if not audio_bytes:
            raise HTTPException(status_code=400, detail="Uploaded file is empty.")

        threshold = float(current_settings.sensitivity_threshold)
        result = await asyncio.to_thread(_run_analysis, audio_bytes, threshold)

        return {
            "file_name": filename,
            "file_size_bytes": len(audio_bytes),
            "risk_score": result["risk_score"],
            "sensitivity_threshold": threshold,
            "is_deepfake": result["is_deepfake"],
            "status": result["status"],
            "anomalies": result["anomalies"],
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Audio processing failure: {type(e).__name__}: {e}")
