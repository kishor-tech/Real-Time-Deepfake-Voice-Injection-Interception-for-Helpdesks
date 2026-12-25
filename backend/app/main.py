from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import (
    call_logs,
    audio_upload,
    settings,
    auth,
    calls
)

from app.websocket import stream
from app.websocket import signaling

app = FastAPI(
    title="VoiceGuard AI - Backend API",
    version="1.0.0",
    description="Real-time Deepfake Voice Detection & Incident Analytics Server"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:5173",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# API Routes
app.include_router(auth.router)
app.include_router(call_logs.router)
app.include_router(audio_upload.router)
app.include_router(settings.router)
app.include_router(stream.router)
app.include_router(calls.router)
app.include_router(signaling.router)


@app.get("/")
def health_check():
    return {
        "status": "online",
        "service": "VoiceGuard AI Engine"
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True
    )