import os
from typing import Any, Dict, List

import miniaudio
import numpy as np
import torch
import torch.nn as nn
import torchaudio.functional as F_audio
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

        # 3 input channels: [Per-bin Normalized Log-Mel, Delta, Delta-Delta]
        self.conv = nn.Sequential(
            nn.Conv2d(3, 24, kernel_size=3, stride=1, padding=1),
            nn.BatchNorm2d(24),
            nn.ReLU(),
            nn.MaxPool2d(2, 2),

            nn.Conv2d(24, 48, kernel_size=3, stride=1, padding=1),
            nn.BatchNorm2d(48),
            nn.ReLU(),
            nn.MaxPool2d(2, 2),

            nn.Conv2d(48, 96, kernel_size=3, stride=1, padding=1),
            nn.BatchNorm2d(96),
            nn.ReLU(),
            nn.AdaptiveAvgPool2d((1, 1)),
        )

        self.fc = nn.Sequential(
            nn.Flatten(),
            nn.Dropout(0.3),
            nn.Linear(96, 1),
        )

    def forward(self, waveform):
        spec = self.to_db(self.spectrogram(waveform))
        mean = spec.mean(dim=-1, keepdim=True)
        std = spec.std(dim=-1, keepdim=True).clamp_min(1e-5)
        spec = (spec - mean) / std

        delta1 = F_audio.compute_deltas(spec)
        delta2 = F_audio.compute_deltas(delta1)
        features_in = torch.stack([spec, delta1, delta2], dim=1)

        features = self.conv(features_in)
        logits = self.fc(features)
        return logits.squeeze(1)


class VoiceDeepfakeDetector:

    def __init__(
        self,
        model_path: str = "app/ml/saved_models/voice_model.pt",
        sample_rate: int = 16000,
        duration_sec: int = 3,
    ):
        self.device = torch.device(
            "cuda" if torch.cuda.is_available() else "cpu"
        )

        self.sample_rate = sample_rate
        self.target_samples = sample_rate * duration_sec

        self.threshold = 70.0

        self.model = AudioClassifier(
            sample_rate=self.sample_rate
        ).to(self.device)

        if os.path.exists(model_path):

            checkpoint = torch.load(
                model_path,
                map_location=self.device,
                weights_only=False,
            )

            # Support both checkpoint formats:
            # 1. {"model_state_dict": ..., "threshold": ...}
            # 2. A plain model state dictionary.
            if (
                isinstance(checkpoint, dict)
                and "model_state_dict" in checkpoint
            ):
                state_dict = checkpoint["model_state_dict"]

                saved_threshold = checkpoint.get("threshold")

                if saved_threshold is not None:
                    # Training checkpoint threshold is a probability.
                    self.threshold = float(saved_threshold) * 100.0

            else:
                state_dict = checkpoint

            self.model.load_state_dict(state_dict)
            self.model.eval()

            print(
                f"VoiceDeepfakeDetector: Loaded trained model "
                f"weights from {model_path}"
            )

            print(
                f"Using detection threshold: {self.threshold}%"
            )

        else:
            self.model.eval()

            print(
                f"WARNING: Model weights not found at {model_path}. "
                "Detector is using untrained parameters."
            )

    def _prepare_waveform(
        self,
        waveform: torch.Tensor,
        sr: int,
        target_samples: int,
    ) -> torch.Tensor:

        if sr != self.sample_rate:
            resampler = T.Resample(
                orig_freq=sr,
                new_freq=self.sample_rate,
            )
            waveform = resampler(waveform)

        if waveform.shape[0] > 1:
            waveform = torch.mean(
                waveform,
                dim=0,
                keepdim=True,
            )

        samples = waveform.squeeze(0)

        if samples.numel() == 0:
            raise ValueError(
                "Prepared waveform contains zero samples."
            )

        if samples.shape[0] < target_samples:
            samples = torch.nn.functional.pad(
                samples,
                (0, target_samples - samples.shape[0]),
            )
        else:
            samples = samples[:target_samples]

        return samples.unsqueeze(0).to(self.device)

    def _decode_uploaded_bytes(
        self,
        audio_bytes: bytes,
    ) -> torch.Tensor:

        decoded = miniaudio.decode(
            audio_bytes,
            sample_rate=self.sample_rate,
            nchannels=1,
            output_format=miniaudio.SampleFormat.SIGNED16,
        )

        samples = (
            np.frombuffer(
                decoded.samples,
                dtype=np.int16,
            ).astype(np.float32) / 32768.0
        )

        if samples.size == 0:
            raise ValueError(
                "Decoded audio contains zero samples."
            )

        waveform = torch.from_numpy(
            samples
        ).unsqueeze(0)

        return self._prepare_waveform(
            waveform,
            self.sample_rate,
            self.target_samples,
        )

    def _format_result(
        self,
        prob: float,
        threshold: float,
    ) -> Dict[str, Any]:

        risk_score = round(prob * 100, 1)

        is_deepfake = risk_score >= threshold

        anomalies: List[str] = []

        if is_deepfake:
            anomalies.append(
                f"Risk score ({risk_score}%) >= "
                f"threshold ({threshold}%)"
            )

            anomalies.append(
                "Potential synthetic voice characteristics detected"
            )

        return {
            "risk_score": risk_score,
            "is_deepfake": is_deepfake,
            "status": (
                "DEEPFAKE_BLOCKED"
                if is_deepfake
                else "VERIFIED_HUMAN"
            ),
            "anomalies": anomalies,
        }

    def analyze_file_bytes(
        self,
        audio_bytes: bytes,
        threshold: float = None,
    ) -> Dict[str, Any]:

        """
        Analyze uploaded audio files.
        """

        if not audio_bytes:
            raise ValueError("Uploaded audio is empty.")

        if threshold is None:
            threshold = self.threshold

        waveform = self._decode_uploaded_bytes(
            audio_bytes
        )

        with torch.no_grad():

            logits = self.model(waveform)

            prob = float(
                torch.sigmoid(logits).item()
            )

        print(
            f"[File Inference] raw_probability={prob:.6f}, "
            f"threshold={threshold}"
        )

        return self._format_result(
            prob,
            threshold,
        )

    def analyze_chunk(
        self,
        audio_bytes: bytes,
        threshold: float = None,
    ) -> Dict[str, Any]:

        """
        Analyze raw PCM int16 audio chunks from WebSocket.
        """

        if not audio_bytes:
            raise ValueError("Audio chunk is empty.")

        if threshold is None:
            threshold = self.threshold

        if len(audio_bytes) % 2 != 0:
            raise ValueError(
                "Invalid PCM audio chunk: byte length must be even."
            )

        audio_array = (
            np.frombuffer(
                audio_bytes,
                dtype=np.int16,
            ).astype(np.float32) / 32768.0
        )

        waveform = torch.from_numpy(
            audio_array
        ).unsqueeze(0)

        prepared = self._prepare_waveform(
            waveform,
            self.sample_rate,
            self.target_samples,
        )

        with torch.no_grad():

            logits = self.model(prepared)

            prob = float(
                torch.sigmoid(logits).item()
            )

        return self._format_result(
            prob,
            threshold,
        )


# Initialize detector
detector_engine = VoiceDeepfakeDetector()
