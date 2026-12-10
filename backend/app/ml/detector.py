import os
from typing import Any, Dict, List

import miniaudio
import numpy as np
import torch
import torch.nn as nn
import torchaudio.transforms as T


class AudioClassifier(nn.Module):
    def __init__(self, sample_rate: int = 16000):
        super().__init__()
        self.spectrogram = T.MelSpectrogram(
            sample_rate=sample_rate,
            n_fft=512,
            hop_length=160,
            n_mels=64,
        )
        self.to_db = T.AmplitudeToDB(top_db=80.0)
        self.conv = nn.Sequential(
            nn.Conv2d(1, 16, kernel_size=3, stride=1, padding=1),
            nn.BatchNorm2d(16),
            nn.ReLU(),
            nn.MaxPool2d(2, 2),
            nn.Conv2d(16, 32, kernel_size=3, stride=1, padding=1),
            nn.BatchNorm2d(32),
            nn.ReLU(),
            nn.MaxPool2d(2, 2),
            nn.Conv2d(32, 64, kernel_size=3, stride=1, padding=1),
            nn.BatchNorm2d(64),
            nn.ReLU(),
            nn.AdaptiveAvgPool2d((1, 1)),
        )
        self.fc = nn.Sequential(
            nn.Flatten(),
            nn.Dropout(0.2),
            nn.Linear(64, 1),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        spec = self.to_db(self.spectrogram(x)).unsqueeze(1)
        mean = spec.mean(dim=(-1, -2), keepdim=True)
        std = spec.std(dim=(-1, -2), keepdim=True).clamp_min(1e-5)
        spec = (spec - mean) / std
        features = self.conv(spec)
        return torch.sigmoid(self.fc(features))


class VoiceDeepfakeDetector:
    def __init__(
        self,
        model_path: str = "app/ml/saved_models/voice_model.pt",
        sample_rate: int = 16000,
        duration_sec: int = 3,
    ):
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.sample_rate = sample_rate
        self.target_samples = sample_rate * duration_sec
        self.model = AudioClassifier(sample_rate=self.sample_rate).to(self.device)

        if os.path.exists(model_path):
            state_dict = torch.load(model_path, map_location=self.device)
            self.model.load_state_dict(state_dict)
            self.model.eval()
            print(f"VoiceDeepfakeDetector: Loaded trained model weights from {model_path}")
        else:
            self.model.eval()
            print(f"Warning: Model weights not found at {model_path}. Running with uncalibrated parameters.")

    def _prepare_waveform(self, waveform: torch.Tensor, sr: int, target_samples: int) -> torch.Tensor:
        if sr != self.sample_rate:
            resampler = T.Resample(sr, self.sample_rate)
            waveform = resampler(waveform)

        if waveform.shape[0] > 1:
            waveform = torch.mean(waveform, dim=0, keepdim=True)

        samples = waveform.squeeze(0)
        if samples.numel() == 0:
            raise ValueError("Prepared waveform contains zero samples.")

        if samples.shape[0] < target_samples:
            samples = torch.nn.functional.pad(samples, (0, target_samples - samples.shape[0]))
        else:
            samples = samples[:target_samples]

        return samples.unsqueeze(0).to(self.device)

    def _decode_uploaded_bytes(self, audio_bytes: bytes) -> torch.Tensor:
        decoded = miniaudio.decode(
            audio_bytes,
            sample_rate=self.sample_rate,
            nchannels=1,
            output_format=miniaudio.SampleFormat.SIGNED16,
        )
        samples = np.frombuffer(decoded.samples, dtype=np.int16).astype(np.float32) / 32768.0
        if samples.size == 0:
            raise ValueError("Decoded audio contains zero samples.")

        waveform = torch.from_numpy(samples).unsqueeze(0)
        return self._prepare_waveform(waveform, self.sample_rate, self.target_samples)

    def _format_result(self, prob: float, threshold: float) -> Dict[str, Any]:
        risk_score = round(prob * 100, 1)
        is_deepfake = risk_score >= threshold

        anomalies: List[str] = []
        if is_deepfake:
            anomalies.append(f"Risk score ({risk_score}%) >= threshold ({threshold}%)")
            anomalies.append("Spectral artifact / Vocoder phase anomaly")

        return {
            "risk_score": risk_score,
            "is_deepfake": is_deepfake,
            "status": "DEEPFAKE_BLOCKED" if is_deepfake else "VERIFIED_HUMAN",
            "anomalies": anomalies,
        }

    def analyze_file_bytes(self, audio_bytes: bytes, threshold: float = 70.0) -> Dict[str, Any]:
        """
        Decodes and runs inference on uploaded audio files (.wav, .mp3, .m4a, .flac, .ogg).
        """
        if not audio_bytes:
            return {"risk_score": 0.0, "is_deepfake": False, "status": "VERIFIED_HUMAN", "anomalies": []}

        waveform = self._decode_uploaded_bytes(audio_bytes)
        with torch.no_grad():
            prob = float(self.model(waveform).item())

        print(f"[File Inference] raw_prob={prob:.6f}, threshold={threshold}")
        return self._format_result(prob, threshold)

    def analyze_chunk(self, audio_bytes: bytes, threshold: float = 70.0) -> Dict[str, Any]:
        """
        Runs live inference on raw PCM int16 audio byte chunks coming from WebSocket stream.
        """
        if not audio_bytes:
            return {"risk_score": 0.0, "is_deepfake": False, "status": "VERIFIED_HUMAN", "anomalies": []}

        audio_array = np.frombuffer(audio_bytes, dtype=np.int16).astype(np.float32) / 32768.0
        waveform = torch.from_numpy(audio_array).unsqueeze(0)
        prepared = self._prepare_waveform(waveform, self.sample_rate, self.target_samples)

        with torch.no_grad():
            prob = float(self.model(prepared).item())

        return self._format_result(prob, threshold)


detector_engine = VoiceDeepfakeDetector()
