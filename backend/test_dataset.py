import argparse
import json
import os
from pathlib import Path

import miniaudio
import numpy as np
import torch
import torch.nn as nn
import torchaudio.functional as F_audio
import torchaudio.transforms as T
from dotenv import load_dotenv
from pymongo import MongoClient
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)

BACKEND_DIR = Path(__file__).resolve().parent
load_dotenv(BACKEND_DIR / ".env")
load_dotenv()

SAMPLE_RATE = 16000
DURATION_SECONDS = 3
TARGET_LENGTH = SAMPLE_RATE * DURATION_SECONDS
DEFAULT_THRESHOLD = 0.5

MONGO_DB_NAME = "voiceguard_db"
MONGO_COLLECTION_NAME = "dataset_samples"

DATASET_DIR = BACKEND_DIR / "dataset"
MODEL_PATH = BACKEND_DIR / "app" / "ml" / "saved_models" / "voice_model.pt"
AUDIO_EXTENSIONS = {".wav", ".flac", ".mp3", ".ogg", ".m4a", ".aac", ".webm"}

_AUDIO_CACHE: dict[str, np.ndarray] = {}


class AudioClassifier(nn.Module):
    def __init__(self):
        super().__init__()
        self.spectrogram = T.MelSpectrogram(
            sample_rate=SAMPLE_RATE,
            n_fft=512,
            hop_length=160,
            n_mels=64,
        )
        self.to_db = T.AmplitudeToDB(top_db=80.0)

        # 3 input channels: [Normalized Log-Mel, Delta, Delta-Delta]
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
        mean = spec.mean(dim=(-1, -2), keepdim=True)
        std = spec.std(dim=(-1, -2), keepdim=True).clamp_min(1e-5)
        spec = (spec - mean) / std

        delta1 = F_audio.compute_deltas(spec)
        delta2 = F_audio.compute_deltas(delta1)
        features_in = torch.stack([spec, delta1, delta2], dim=1)

        features = self.conv(features_in)
        logits = self.fc(features)
        return logits.squeeze(1)


def decode_full_audio(file_path: Path) -> np.ndarray:
    key = str(file_path.resolve())
    cached = _AUDIO_CACHE.get(key)
    if cached is not None:
        return cached

    decoded = miniaudio.decode_file(
        str(file_path),
        sample_rate=SAMPLE_RATE,
        nchannels=1,
        output_format=miniaudio.SampleFormat.SIGNED16,
    )
    samples = np.frombuffer(decoded.samples, dtype=np.int16).astype(np.float32) / 32768.0
    if samples.size == 0:
        raise ValueError(f"Empty audio file: {file_path}")

    if samples.size <= 2_000_000:
        _AUDIO_CACHE[key] = samples
    return samples


def extract_multi_windows(file_path: Path, num_windows: int = 5) -> torch.Tensor:
    """Extract evenly spaced 3-second windows for multi-window probability averaging."""
    samples = decode_full_audio(file_path)
    if len(samples) <= TARGET_LENGTH:
        padded = np.pad(samples, (0, TARGET_LENGTH - len(samples)), mode="constant")
        return torch.from_numpy(padded.copy()).float().unsqueeze(0)

    max_start = len(samples) - TARGET_LENGTH
    starts = np.linspace(0, max_start, num=num_windows, dtype=int)
    windows = [
        torch.from_numpy(samples[s : s + TARGET_LENGTH].copy()).float()
        for s in starts
    ]
    return torch.stack(windows, dim=0)


def _normalize_label(raw_label) -> int | None:
    if raw_label in (0, 0.0, "0", "real", "bonafide", "human", "verified_human"):
        return 0
    if raw_label in (1, 1.0, "1", "fake", "spoof", "deepfake", "deepfake_blocked"):
        return 1
    return None


def _resolve_audio_path(raw_path: str) -> Path | None:
    candidate = Path(raw_path)
    for path in (
        candidate,
        BACKEND_DIR / candidate,
        DATASET_DIR / candidate,
        BACKEND_DIR.parent / candidate,
    ):
        if path.exists() and path.is_file():
            return path.resolve()
    return None


def collect_dataset_files(dataset_root: Path, max_asvspoof: int | None = None) -> list[tuple[Path, int, str]]:
    """Collect unique labeled files from MongoDB, local real/fake folders, and ASVspoof 2019 LA dev."""
    unique_files: dict[str, tuple[Path, int, str]] = {}

    mongo_uri = os.getenv("MONGODB_URI") or os.getenv("MONGO_URL")
    if mongo_uri:
        try:
            client = MongoClient(mongo_uri, serverSelectionTimeoutMS=4000)
            collection = client[MONGO_DB_NAME][MONGO_COLLECTION_NAME]
            docs = list(collection.find({}, {"file_path": 1, "path": 1, "audio_path": 1, "target": 1, "label": 1}))
            for doc in docs:
                raw_path = doc.get("file_path") or doc.get("path") or doc.get("audio_path")
                raw_label = doc.get("target") if doc.get("target") is not None else doc.get("label")
                label = _normalize_label(raw_label)
                if not raw_path or label is None:
                    continue
                resolved = _resolve_audio_path(str(raw_path))
                if resolved and resolved.suffix.lower() in AUDIO_EXTENSIONS:
                    unique_files[str(resolved)] = (resolved, label, "mongodb")
        except Exception as exc:
            print(f"Warning: MongoDB skipped ({exc}).", flush=True)

    for folder_name, label in [("real", 0), ("fake", 1)]:
        folder = dataset_root / folder_name
        if folder.exists():
            for path in sorted(folder.rglob("*")):
                if path.is_file() and path.suffix.lower() in AUDIO_EXTENSIONS:
                    resolved = path.resolve()
                    if str(resolved) not in unique_files:
                        unique_files[str(resolved)] = (resolved, label, f"local_{folder_name}")

    protocol_path = (
        dataset_root / "LA" / "LA" / "ASVspoof2019_LA_cm_protocols" / "ASVspoof2019.LA.cm.dev.trl.txt"
    )
    audio_dir = dataset_root / "LA" / "LA" / "ASVspoof2019_LA_dev" / "flac"
    if protocol_path.exists() and audio_dir.exists():
        asv_count = 0
        with open(protocol_path, "r", encoding="utf-8") as file:
            for line in file:
                if max_asvspoof is not None and asv_count >= max_asvspoof:
                    break
                parts = line.strip().split()
                if len(parts) < 5:
                    continue
                utterance_id = parts[1]
                label = _normalize_label(parts[-1].lower())
                if label is None:
                    continue
                audio_path = audio_dir / f"{utterance_id}.flac"
                if audio_path.exists():
                    resolved = audio_path.resolve()
                    if str(resolved) not in unique_files:
                        unique_files[str(resolved)] = (resolved, label, "asvspoof_dev")
                        asv_count += 1

    return list(unique_files.values())


def load_checkpoint(device: torch.device, model_path: Path = MODEL_PATH):
    if not model_path.exists():
        raise FileNotFoundError(f"Trained model not found: {model_path}")
    checkpoint = torch.load(model_path, map_location=device)
    model = AudioClassifier().to(device)
    model.load_state_dict(checkpoint["model_state_dict"])
    model.eval()
    threshold = float(checkpoint.get("threshold", DEFAULT_THRESHOLD))
    return model, threshold


def predict_single_file(file_path: Path, model: nn.Module, threshold: float, device: torch.device, num_windows: int = 5) -> dict:
    windows = extract_multi_windows(file_path, num_windows=num_windows).to(device)
    with torch.no_grad():
        logits = model(windows)
        win_probs = torch.sigmoid(logits).cpu().numpy()
    fake_prob = float(np.mean(win_probs))
    real_prob = 1.0 - fake_prob
    pred_label = 1 if fake_prob >= threshold else 0
    return {
        "file": str(file_path),
        "name": file_path.name,
        "prediction": "FAKE" if pred_label == 1 else "REAL",
        "pred_label": pred_label,
        "fake_probability": round(fake_prob, 6),
        "real_probability": round(real_prob, 6),
        "window_probs": [round(float(p), 4) for p in win_probs],
        "threshold": threshold,
    }


def main():
    parser = argparse.ArgumentParser(description="Evaluate VoiceGuard AI model on dataset or audio files")
    parser.add_argument("--audio", type=str, default=None, help="Test a single audio file (e.g., biden-to-*.wav)")
    parser.add_argument("--folder", type=str, default=None, help="Test all audio files in a folder")
    parser.add_argument("--threshold", type=float, default=None, help="Override decision threshold")
    parser.add_argument("--windows", type=int, default=5, help="Number of 3s windows per file")
    parser.add_argument("--max-files", type=int, default=None, help="Cap total dataset files evaluated")
    args = parser.parse_args()

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model, ckpt_threshold = load_checkpoint(device)
    threshold = args.threshold if args.threshold is not None else ckpt_threshold

    print(f"Loaded model: {MODEL_PATH}")
    print(f"Device: {device} | Threshold: {threshold:.4f} | Windows: {args.windows}\n", flush=True)

    if args.audio:
        target = Path(args.audio)
        if not target.exists():
            raise FileNotFoundError(f"Audio file not found: {target}")
        result = predict_single_file(target.resolve(), model, threshold, device, num_windows=args.windows)
        print(json.dumps(result, indent=2))
        return

    if args.folder:
        folder = Path(args.folder)
        if not folder.exists():
            raise FileNotFoundError(f"Folder not found: {folder}")
        audio_files = [
            p.resolve() for p in sorted(folder.rglob("*"))
            if p.is_file() and p.suffix.lower() in AUDIO_EXTENSIONS
        ]
        if args.max_files is not None:
            audio_files = audio_files[: args.max_files]
        for f in audio_files:
            res = predict_single_file(f, model, threshold, device, num_windows=args.windows)
            print(f"{res['prediction']:4s} | fake={res['fake_probability']:.4f} | {res['name']}", flush=True)
        return

    dataset_items = collect_dataset_files(DATASET_DIR)
    if args.max_files is not None:
        dataset_items = dataset_items[: args.max_files]

    if not dataset_items:
        print("No labeled dataset files found.")
        return

    y_true, y_pred, y_prob = [], [], []
    custom_results = []

    for idx, (path, true_label, source) in enumerate(dataset_items, start=1):
        res = predict_single_file(path, model, threshold, device, num_windows=args.windows)
        y_true.append(true_label)
        y_pred.append(res["pred_label"])
        y_prob.append(res["fake_probability"])

        if source != "asvspoof_dev":
            custom_results.append((true_label, source, res))

        if idx % 100 == 0 or idx == len(dataset_items):
            print(f"Evaluated [{idx}/{len(dataset_items)}] files...", flush=True)

    if custom_results:
        print("\n=== Custom / Local Samples ===")
        for true_label, source, res in custom_results:
            actual = "FAKE" if true_label == 1 else "REAL"
            status = "MATCH" if res["pred_label"] == true_label else "MISMATCH"
            print(
                f"[{status:8s}] true={actual:4s} pred={res['prediction']:4s} "
                f"fake={res['fake_probability']:.4f} ({source}) | {res['name']}"
            )

    y_true_arr = np.asarray(y_true, dtype=int)
    y_pred_arr = np.asarray(y_pred, dtype=int)
    y_prob_arr = np.asarray(y_prob, dtype=float)

    tn, fp, fn, tp = confusion_matrix(y_true_arr, y_pred_arr, labels=[0, 1]).ravel()
    fpr_val = fp / (fp + tn) if (fp + tn) else 0.0
    fnr_val = fn / (fn + tp) if (fn + tp) else 0.0
    roc_auc = roc_auc_score(y_true_arr, y_prob_arr) if len(np.unique(y_true_arr)) == 2 else None

    eer = None
    if len(np.unique(y_true_arr)) == 2:
        fpr_curve, tpr_curve, _ = roc_curve(y_true_arr, y_prob_arr)
        fnr_curve = 1.0 - tpr_curve
        eer_idx = int(np.nanargmin(np.abs(fpr_curve - fnr_curve)))
        eer = float((fpr_curve[eer_idx] + fnr_curve[eer_idx]) / 2.0)

    print("\n=== Dataset Evaluation Summary ===")
    print(f"Total files:  {len(y_true_arr)}")
    print(f"Accuracy:     {accuracy_score(y_true_arr, y_pred_arr):.4f}")
    print(f"Precision:    {precision_score(y_true_arr, y_pred_arr, zero_division=0):.4f}")
    print(f"Recall:       {recall_score(y_true_arr, y_pred_arr, zero_division=0):.4f}")
    print(f"F1 Score:     {f1_score(y_true_arr, y_pred_arr, zero_division=0):.4f}")
    print(f"FPR:          {fpr_val:.4f} (TN={tn}, FP={fp})")
    print(f"FNR:          {fnr_val:.4f} (FN={fn}, TP={tp})")
    if roc_auc is not None:
        print(f"ROC AUC:      {roc_auc:.4f}")
    if eer is not None:
        print(f"EER (approx): {eer:.4f}")

    print("\nClassification Report:")
    print(classification_report(y_true_arr, y_pred_arr, labels=[0, 1], target_names=["REAL", "FAKE"], zero_division=0))


if __name__ == "__main__":
    main()
