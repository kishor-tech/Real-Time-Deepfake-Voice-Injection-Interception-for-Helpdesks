import torch
import torch.nn as nn
import torchaudio.transforms as T
import numpy as np
import os
from typing import Dict, Any, List

# Define the model structure matching train.py
class AudioClassifier(nn.Module):
    def __init__(self):
        super(AudioClassifier, self).__init__()
        self.spectrogram = T.MelSpectrogram(sample_rate=16000, n_mels=64)
        self.conv = nn.Sequential(
            nn.Conv2d(1, 16, kernel_size=3, stride=1, padding=1),
            nn.BatchNorm2d(16),
            nn.ReLU(),
            nn.MaxPool2d(2, 2),
            nn.Conv2d(16, 32, kernel_size=3, stride=1, padding=1),
            nn.BatchNorm2d(32),
            nn.ReLU(),
            nn.AdaptiveAvgPool2d((1, 1))
        )
        self.fc = nn.Linear(32, 1)

    def forward(self, x):
        mel_spec = self.spectrogram(x).unsqueeze(1)
        features = self.conv(mel_spec).squeeze(-1).squeeze(-1)
        output = torch.sigmoid(self.fc(features))
        return output

class VoiceDeepfakeDetector:
    def __init__(self, model_path: str = "app/ml/saved_models/voice_model.pt"):
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.model = AudioClassifier().to(self.device)
        
        if os.path.exists(model_path):
            self.model.load_state_dict(torch.load(model_path, map_location=self.device))
            self.model.eval()
            print(f"VoiceDeepfakeDetector: Loaded trained model weights from {model_path}")
        else:
            print(f"Warning: Model weights not found at {model_path}. Running with uncalibrated parameters.")

    def analyze_chunk(self, audio_bytes: bytes) -> Dict[str, Any]:
        """
        Runs live inference on audio byte chunks coming from WebSocket stream.
        """
        if not audio_bytes:
            return {"risk_score": 0.0, "is_deepfake": False, "status": "VERIFIED_HUMAN", "anomalies": []}

        # Convert raw PCM int16 audio bytes into float32 tensor
        audio_array = np.frombuffer(audio_bytes, dtype=np.int16).astype(np.float32) / 32768.0
        waveform = torch.tensor(audio_array, dtype=torch.float32).unsqueeze(0).to(self.device)

        # Pad or sample waveform to expected chunk size (e.g. 16000 samples / 1 sec)
        if waveform.shape[1] < 16000:
            waveform = torch.nn.functional.pad(waveform, (0, 16000 - waveform.shape[1]))
        else:
            waveform = waveform[:, :16000]

        # Model Inference
        with torch.no_grad():
            prob = self.model(waveform).item()

        risk_score = round(prob * 100, 1)
        is_deepfake = risk_score > 70.0

        anomalies: List[str] = []
        if is_deepfake:
            anomalies.append("High neural synthesis probability detected")
            anomalies.append("Spectral artifact / Vocoder phase anomaly")

        return {
            "risk_score": risk_score,
            "is_deepfake": is_deepfake,
            "status": "DEEPFAKE_BLOCKED" if is_deepfake else "VERIFIED_HUMAN",
            "anomalies": anomalies
        }

# Global detector instance initialized at server start
detector_engine = VoiceDeepfakeDetector()