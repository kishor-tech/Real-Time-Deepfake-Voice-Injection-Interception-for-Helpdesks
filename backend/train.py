# from pathlib import Path

# import miniaudio
# import numpy as np
# import torch
# import torch.nn as nn
# import torchaudio.transforms as T
# from torch.utils.data import DataLoader, Dataset, Subset, random_split

# AUDIO_EXTS = {".flac", ".wav", ".mp3", ".m4a", ".ogg"}


# def decode_audio_fixed(file_path: Path, sample_rate: int = 16000, target_length: int = 48000) -> torch.Tensor:
#     decoded = miniaudio.decode_file(
#         str(file_path),
#         sample_rate=sample_rate,
#         nchannels=1,
#         output_format=miniaudio.SampleFormat.SIGNED16,
#     )
#     samples = np.frombuffer(decoded.samples, dtype=np.int16).astype(np.float32) / 32768.0
#     if samples.size == 0:
#         raise ValueError(f"Empty audio in {file_path}")

#     if len(samples) > target_length:
#         start = np.random.randint(0, len(samples) - target_length + 1)
#         samples = samples[start : start + target_length]
#     elif len(samples) < target_length:
#         samples = np.pad(samples, (0, target_length - len(samples)))

#     return torch.from_numpy(samples)


# class CombinedVoiceDataset(Dataset):
#     def __init__(self, items, duration_sec: int = 3, sample_rate: int = 16000, augment: bool = False):
#         # items: list of (Path, label_float) where 0.0 = bonafide/real, 1.0 = spoof/fake
#         self.items = items
#         self.sample_rate = sample_rate
#         self.target_length = duration_sec * sample_rate
#         self.augment = augment

#     def __len__(self):
#         return len(self.items)

#     def __getitem__(self, idx):
#         file_path, label = self.items[idx]
#         waveform = decode_audio_fixed(file_path, self.sample_rate, self.target_length)

#         if self.augment:
#             gain = float(np.random.uniform(0.7, 1.3))
#             noise = torch.randn_like(waveform) * 0.003
#             waveform = torch.clamp(waveform * gain + noise, -1.0, 1.0)

#         return waveform, torch.tensor([label], dtype=torch.float32)


# def collect_items(dataset_root: Path):
#     items = []

#     # 1. ASVspoof 2019 LA dev split
#     dev_proto = dataset_root / "LA" / "LA" / "ASVspoof2019_LA_cm_protocols" / "ASVspoof2019.LA.cm.dev.trl.txt"
#     dev_flac = dataset_root / "LA" / "LA" / "ASVspoof2019_LA_dev" / "flac"
#     if dev_proto.exists() and dev_flac.exists():
#         for line in dev_proto.read_text(encoding="utf-8").splitlines():
#             parts = line.strip().split()
#             if len(parts) >= 5:
#                 utt_id, key = parts[1], parts[4]
#                 flac_path = dev_flac / f"{utt_id}.flac"
#                 if key in ("bonafide", "spoof") and flac_path.exists():
#                     items.append((flac_path, 1.0 if key == "spoof" else 0.0))

#     # 2. Custom dataset/real (0.0) and dataset/fake (1.0)
#     for folder_name, label in [("real", 0.0), ("fake", 1.0)]:
#         folder = dataset_root / folder_name
#         if folder.exists():
#             for p in folder.rglob("*"):
#                 if p.is_file() and p.suffix.lower() in AUDIO_EXTS:
#                     items.append((p, label))

#     return items


# class AudioClassifier(nn.Module):
#     def __init__(self, sample_rate: int = 16000):
#         super().__init__()
#         self.spectrogram = T.MelSpectrogram(
#             sample_rate=sample_rate,
#             n_fft=512,
#             hop_length=160,
#             n_mels=64,
#         )
#         self.to_db = T.AmplitudeToDB(top_db=80.0)
#         self.conv = nn.Sequential(
#             nn.Conv2d(1, 16, kernel_size=3, stride=1, padding=1),
#             nn.BatchNorm2d(16),
#             nn.ReLU(),
#             nn.MaxPool2d(2, 2),
#             nn.Conv2d(16, 32, kernel_size=3, stride=1, padding=1),
#             nn.BatchNorm2d(32),
#             nn.ReLU(),
#             nn.MaxPool2d(2, 2),
#             nn.Conv2d(32, 64, kernel_size=3, stride=1, padding=1),
#             nn.BatchNorm2d(64),
#             nn.ReLU(),
#             nn.AdaptiveAvgPool2d((1, 1)),
#         )
#         self.fc = nn.Sequential(
#             nn.Flatten(),
#             nn.Dropout(0.2),
#             nn.Linear(64, 1),
#         )

#     def forward(self, x: torch.Tensor) -> torch.Tensor:
#         spec = self.to_db(self.spectrogram(x)).unsqueeze(1)
#         mean = spec.mean(dim=(-1, -2), keepdim=True)
#         std = spec.std(dim=(-1, -2), keepdim=True).clamp_min(1e-5)
#         spec = (spec - mean) / std
#         features = self.conv(spec)
#         return torch.sigmoid(self.fc(features))


# def evaluate(model: nn.Module, loader: DataLoader, criterion: nn.Module, device: torch.device):
#     model.eval()
#     total_loss = 0.0
#     correct = 0
#     total = 0
#     with torch.no_grad():
#         for waveforms, labels in loader:
#             waveforms, labels = waveforms.to(device), labels.to(device)
#             outputs = model(waveforms)
#             loss = criterion(outputs, labels)
#             total_loss += loss.item() * len(labels)
#             preds = (outputs >= 0.5).float()
#             correct += (preds == labels).sum().item()
#             total += len(labels)
#     return total_loss / max(total, 1), (correct / max(total, 1)) * 100.0


# def train():
#     device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
#     print(f"Using device: {device}")

#     dataset_root = Path("dataset")
#     all_items = collect_items(dataset_root)
#     if not all_items:
#         raise FileNotFoundError(
#             "No audio samples found under dataset/LA/LA/ASVspoof2019_LA_dev, dataset/real, or dataset/fake."
#         )

#     base_ds = CombinedVoiceDataset(all_items, augment=False)
#     train_size = int(0.8 * len(base_ds))
#     val_size = len(base_ds) - train_size
#     train_split, val_split = random_split(range(len(base_ds)), [train_size, val_size])

#     aug_ds = CombinedVoiceDataset(all_items, augment=True)
#     train_subset = Subset(aug_ds, train_split.indices)
#     val_subset = Subset(base_ds, val_split.indices)

#     train_loader = DataLoader(train_subset, batch_size=32, shuffle=True, num_workers=0)
#     dev_loader = DataLoader(val_subset, batch_size=32, shuffle=False, num_workers=0)

#     model = AudioClassifier(sample_rate=16000).to(device)
#     criterion = nn.BCELoss()
#     optimizer = torch.optim.AdamW(model.parameters(), lr=1e-3, weight_decay=1e-4)

#     print(f"Total samples: {len(all_items)} | Train: {len(train_subset)} | Val: {len(val_subset)}")
#     epochs = 6
#     best_val_loss = float("inf")

#     save_dir = Path("app/ml/saved_models")
#     save_dir.mkdir(parents=True, exist_ok=True)
#     save_path = save_dir / "voice_model.pt"

#     for epoch in range(epochs):
#         model.train()
#         running_loss = 0.0
#         for i, (waveforms, labels) in enumerate(train_loader):
#             waveforms, labels = waveforms.to(device), labels.to(device)

#             optimizer.zero_grad()
#             outputs = model(waveforms)
#             loss = criterion(outputs, labels)
#             loss.backward()
#             optimizer.step()

#             running_loss += loss.item()
#             if i % 100 == 0:
#                 print(f"Epoch [{epoch + 1}/{epochs}], Step [{i}/{len(train_loader)}], Loss: {loss.item():.4f}")

#         val_loss, val_acc = evaluate(model, dev_loader, criterion, device)
#         print(
#             f"Epoch [{epoch + 1}/{epochs}] Summary -> "
#             f"avg_train_loss: {running_loss / max(len(train_loader), 1):.4f} | "
#             f"val_loss: {val_loss:.4f} | val_acc: {val_acc:.2f}%"
#         )

#         if val_loss < best_val_loss:
#             best_val_loss = val_loss
#             torch.save(model.state_dict(), save_path)
#             print(f"  -> Saved improved weights to {save_path}")


# if __name__ == "__main__":
#     train()

# 


# import argparse
# import json
# import os
# import random
# from pathlib import Path

# import miniaudio
# import numpy as np
# import torch
# import torch.nn as nn
# import torchaudio.functional as F_audio
# import torchaudio.transforms as T
# from dotenv import load_dotenv
# from pymongo import MongoClient
# from sklearn.metrics import (
#     accuracy_score,
#     classification_report,
#     confusion_matrix,
#     f1_score,
#     precision_score,
#     recall_score,
#     roc_auc_score,
#     roc_curve,
# )
# from sklearn.model_selection import GroupShuffleSplit
# from torch.utils.data import DataLoader, Dataset, Subset, WeightedRandomSampler

# BACKEND_DIR = Path(__file__).resolve().parent
# load_dotenv(BACKEND_DIR / ".env")
# load_dotenv()

# SEED = 42
# SAMPLE_RATE = 16000
# DURATION_SECONDS = 3
# TARGET_LENGTH = SAMPLE_RATE * DURATION_SECONDS
# MAX_CHUNKS_PER_FILE = 10

# BATCH_SIZE = 64
# EPOCHS = 6
# LEARNING_RATE = 0.001
# WEIGHT_DECAY = 0.0001
# THRESHOLD = 0.5

# MONGO_DB_NAME = "voiceguard_db"
# MONGO_COLLECTION_NAME = "dataset_samples"

# DATASET_DIR = BACKEND_DIR / "dataset"
# MODEL_DIR = BACKEND_DIR / "app" / "ml" / "saved_models"
# MODEL_PATH = MODEL_DIR / "voice_model.pt"
# METRICS_PATH = MODEL_DIR / "evaluation_metrics.json"

# AUDIO_EXTENSIONS = {".wav", ".flac", ".mp3", ".ogg", ".m4a", ".aac", ".webm"}


# def set_seed(seed: int = SEED):
#     random.seed(seed)
#     np.random.seed(seed)
#     torch.manual_seed(seed)
#     if torch.cuda.is_available():
#         torch.cuda.manual_seed_all(seed)

# _AUDIO_CACHE: dict[str, np.ndarray] = {}
# def decode_full_audio(file_path: Path) -> np.ndarray:
#     key = str(file_path.resolve())
#     cached = _AUDIO_CACHE.get(key)
#     if cached is not None:
#         return cached

#     decoded = miniaudio.decode_file(
#         str(file_path),
#         sample_rate=SAMPLE_RATE,
#         nchannels=1,
#         output_format=miniaudio.SampleFormat.SIGNED16,
#     )
#     samples = np.frombuffer(decoded.samples, dtype=np.int16).astype(np.float32) / 32768.0
#     if samples.size == 0:
#         raise ValueError(f"Empty audio file: {file_path}")

#     if samples.size <= 2_000_000:
#         _AUDIO_CACHE[key] = samples
#     return samples


# def extract_chunk(
#     file_path: Path,
#     start_sample: int | None = None,
#     random_crop: bool = False,
# ) -> torch.Tensor:
#     samples = decode_full_audio(file_path)

#     if len(samples) > TARGET_LENGTH:
#         max_start = len(samples) - TARGET_LENGTH
#         if start_sample is not None:
#             start = min(max(0, start_sample), max_start)
#         elif random_crop:
#             start = np.random.randint(0, max_start + 1)
#         else:
#             start = max_start // 2
#         samples = samples[start : start + TARGET_LENGTH]
#     elif len(samples) < TARGET_LENGTH:
#         samples = np.pad(samples, (0, TARGET_LENGTH - len(samples)), mode="constant")

#     return torch.from_numpy(samples.copy()).float()


# def extract_multi_windows(file_path: Path, num_windows: int = 5) -> torch.Tensor:
#     """Extract evenly spaced 3-second windows for reliable inference on short or long files."""
#     samples = decode_full_audio(file_path)
#     if len(samples) <= TARGET_LENGTH:
#         padded = np.pad(samples, (0, TARGET_LENGTH - len(samples)), mode="constant")
#         return torch.from_numpy(padded.copy()).float().unsqueeze(0)

#     max_start = len(samples) - TARGET_LENGTH
#     starts = np.linspace(0, max_start, num=num_windows, dtype=int)
#     windows = [
#         torch.from_numpy(samples[s : s + TARGET_LENGTH].copy()).float()
#         for s in starts
#     ]
#     return torch.stack(windows, dim=0)


# class CombinedVoiceDataset(Dataset):
#     def __init__(self, items, augment: bool = False):
#         self.items = items
#         self.augment = augment

#     def __len__(self):
#         return len(self.items)

#     def __getitem__(self, index):
#         audio_path, label, start_sample = self.items[index]
#         waveform = extract_chunk(
#             audio_path,
#             start_sample=start_sample,
#             random_crop=self.augment and start_sample is None,
#         )

#         if self.augment:
#             gain = random.uniform(0.7, 1.3)
#             waveform = waveform * gain
#             noise = torch.randn_like(waveform) * 0.003
#             waveform = torch.clamp(waveform + noise, min=-1.0, max=1.0)

#         return waveform, torch.tensor(label, dtype=torch.float32)


# def _normalize_label(raw_label) -> int | None:
#     if raw_label in (0, 0.0, "0", "real", "bonafide", "human", "verified_human"):
#         return 0
#     if raw_label in (1, 1.0, "1", "fake", "spoof", "deepfake", "deepfake_blocked"):
#         return 1
#     return None


# def _resolve_audio_path(raw_path: str) -> Path | None:
#     candidate = Path(raw_path)
#     for path in (
#         candidate,
#         BACKEND_DIR / candidate,
#         DATASET_DIR / candidate,
#         BACKEND_DIR.parent / candidate,
#     ):
#         if path.exists() and path.is_file():
#             return path.resolve()
#     return None


# def _expand_file_to_chunks(file_path: Path, label: int) -> list[tuple[Path, int, int | None]]:
#     """Split long audio files into multiple non-overlapping 3s chunks; keep short files as 1 item."""
#     try:
#         info = miniaudio.get_file_info(str(file_path))
#         sr = getattr(info, "sample_rate", SAMPLE_RATE) or SAMPLE_RATE
#         duration = getattr(info, "duration", 0) or 0
#         est_samples = int(duration * sr) if duration < 100000 else int(duration)
#     except Exception:
#         est_samples = TARGET_LENGTH

#     if est_samples < TARGET_LENGTH * 2:
#         return [(file_path, label, None)]

#     samples = decode_full_audio(file_path)
#     chunks = []
#     for start in range(0, len(samples) - TARGET_LENGTH + 1, TARGET_LENGTH):
#         seg = samples[start : start + TARGET_LENGTH]
#         rms = float(np.sqrt(np.mean(seg ** 2)))
#         if rms > 0.005:
#             chunks.append((file_path, label, start))
#         if len(chunks) >= MAX_CHUNKS_PER_FILE:
#             break

#     return chunks if chunks else [(file_path, label, None)]


# def collect_items(dataset_root: Path):
#     unique_files: dict[str, tuple[Path, int]] = {}
#     db_count = 0

#     mongo_uri = os.getenv("MONGODB_URI") or os.getenv("MONGO_URL")
#     if mongo_uri:
#         try:
#             client = MongoClient(mongo_uri, serverSelectionTimeoutMS=4000)
#             collection = client[MONGO_DB_NAME][MONGO_COLLECTION_NAME]
#             docs = list(collection.find({}, {"file_path": 1, "path": 1, "audio_path": 1, "target": 1, "label": 1}))
#             for doc in docs:
#                 raw_path = doc.get("file_path") or doc.get("path") or doc.get("audio_path")
#                 raw_label = doc.get("target") if doc.get("target") is not None else doc.get("label")
#                 label = _normalize_label(raw_label)
#                 if not raw_path or label is None:
#                     continue
#                 resolved = _resolve_audio_path(str(raw_path))
#                 if resolved and resolved.suffix.lower() in AUDIO_EXTENSIONS:
#                     unique_files[str(resolved)] = (resolved, label)
#                     db_count += 1
#             print(f"Loaded {db_count} valid records from {MONGO_DB_NAME}.{MONGO_COLLECTION_NAME}")
#         except Exception as exc:
#             print(f"Warning: Could not read from MongoDB ({exc}). Continuing with local dataset folders.")

#     for folder_name, label in [("real", 0), ("fake", 1)]:
#         folder = dataset_root / folder_name
#         if folder.exists():
#             for path in folder.rglob("*"):
#                 if path.is_file() and path.suffix.lower() in AUDIO_EXTENSIONS:
#                     resolved = path.resolve()
#                     unique_files[str(resolved)] = (resolved, label)

#     protocol_path = (
#         dataset_root / "LA" / "LA" / "ASVspoof2019_LA_cm_protocols" / "ASVspoof2019.LA.cm.dev.trl.txt"
#     )
#     audio_dir = dataset_root / "LA" / "LA" / "ASVspoof2019_LA_dev" / "flac"
#     if protocol_path.exists() and audio_dir.exists():
#         with open(protocol_path, "r", encoding="utf-8") as file:
#             for line in file:
#                 parts = line.strip().split()
#                 if len(parts) < 5:
#                     continue
#                 utterance_id = parts[1]
#                 label = _normalize_label(parts[-1].lower())
#                 if label is None:
#                     continue
#                 audio_path = audio_dir / f"{utterance_id}.flac"
#                 if audio_path.exists():
#                     resolved = audio_path.resolve()
#                     unique_files[str(resolved)] = (resolved, label)

#     if not unique_files:
#         raise RuntimeError("No audio files found. Check MongoDB dataset_samples and dataset/ folders.")

#     chunked_items: list[tuple[Path, int, int | None]] = []
#     for file_path, label in unique_files.values():
#         chunked_items.extend(_expand_file_to_chunks(file_path, label))

#     labels = [label for _, label, _ in chunked_items]
#     print("\nDataset information")
#     print("-------------------")
#     print(f"Unique audio files:  {len(unique_files)}")
#     print(f"Total 3s segments:   {len(chunked_items)}")
#     print(f"Real / Bonafide (0): {labels.count(0)}")
#     print(f"Fake / Spoof (1):    {labels.count(1)}")

#     if len(set(labels)) != 2:
#         raise RuntimeError("Both classes are required: real (0) and fake (1).")

#     return chunked_items


# class AudioClassifier(nn.Module):
#     def __init__(self):
#         super().__init__()
#         self.spectrogram = T.MelSpectrogram(
#             sample_rate=SAMPLE_RATE,
#             n_fft=512,
#             hop_length=160,
#             n_mels=64,
#         )
#         self.to_db = T.AmplitudeToDB(top_db=80.0)

#         # 3 input channels: [Normalized Log-Mel, Delta, Delta-Delta]
#         self.conv = nn.Sequential(
#             nn.Conv2d(3, 24, kernel_size=3, stride=1, padding=1),
#             nn.BatchNorm2d(24),
#             nn.ReLU(),
#             nn.MaxPool2d(2, 2),

#             nn.Conv2d(24, 48, kernel_size=3, stride=1, padding=1),
#             nn.BatchNorm2d(48),
#             nn.ReLU(),
#             nn.MaxPool2d(2, 2),

#             nn.Conv2d(48, 96, kernel_size=3, stride=1, padding=1),
#             nn.BatchNorm2d(96),
#             nn.ReLU(),
#             nn.AdaptiveAvgPool2d((1, 1)),
#         )

#         self.fc = nn.Sequential(
#             nn.Flatten(),
#             nn.Dropout(0.3),
#             nn.Linear(96, 1),
#         )

#     def forward(self, waveform):
#         spec = self.to_db(self.spectrogram(waveform))
#         mean = spec.mean(dim=(-1, -2), keepdim=True)
#         std = spec.std(dim=(-1, -2), keepdim=True).clamp_min(1e-5)
#         spec = (spec - mean) / std

#         delta1 = F_audio.compute_deltas(spec)
#         delta2 = F_audio.compute_deltas(delta1)
#         features_in = torch.stack([spec, delta1, delta2], dim=1)

#         features = self.conv(features_in)
#         logits = self.fc(features)
#         return logits.squeeze(1)


# def split_dataset(items):
#     groups = [str(path) for path, _, _ in items]
#     indices = np.arange(len(items))

#     gss_test = GroupShuffleSplit(n_splits=1, test_size=0.20, random_state=SEED)
#     train_val_idx, test_idx = next(gss_test.split(indices, groups=groups))

#     train_val_groups = [groups[i] for i in train_val_idx]
#     gss_val = GroupShuffleSplit(n_splits=1, test_size=0.20, random_state=SEED)
#     rel_train_idx, rel_val_idx = next(gss_val.split(train_val_idx, groups=train_val_groups))

#     train_idx = train_val_idx[rel_train_idx]
#     val_idx = train_val_idx[rel_val_idx]

#     print("\nData split (grouped by source file)")
#     print("-----------------------------------")
#     print(f"Training segments:   {len(train_idx)}")
#     print(f"Validation segments: {len(val_idx)}")
#     print(f"Testing segments:    {len(test_idx)}")

#     return train_idx, val_idx, test_idx


# def build_balanced_sampler(items, train_idx) -> WeightedRandomSampler:
#     train_labels = [items[i][1] for i in train_idx]
#     class_counts = np.bincount(train_labels, minlength=2).clip(min=1)
#     class_weights = 1.0 / class_counts
#     sample_weights = torch.DoubleTensor([class_weights[lbl] for lbl in train_labels])
#     return WeightedRandomSampler(
#         weights=sample_weights,
#         num_samples=len(sample_weights),
#         replacement=True,
#     )


# def calculate_metrics(labels, probabilities, threshold=THRESHOLD):
#     labels = np.asarray(labels).astype(int)
#     probabilities = np.asarray(probabilities)
#     predictions = (probabilities >= threshold).astype(int)

#     tn, fp, fn, tp = confusion_matrix(labels, predictions, labels=[0, 1]).ravel()
#     accuracy = accuracy_score(labels, predictions)
#     precision = precision_score(labels, predictions, zero_division=0)
#     recall = recall_score(labels, predictions, zero_division=0)
#     f1 = f1_score(labels, predictions, zero_division=0)

#     false_positive_rate = fp / (fp + tn) if (fp + tn) else 0.0
#     false_negative_rate = fn / (fn + tp) if (fn + tp) else 0.0
#     specificity = tn / (tn + fp) if (tn + fp) else 0.0

#     try:
#         roc_auc = roc_auc_score(labels, probabilities)
#     except ValueError:
#         roc_auc = None

#     eer = None
#     if len(np.unique(labels)) == 2:
#         fpr, tpr, _ = roc_curve(labels, probabilities)
#         fnr = 1.0 - tpr
#         eer_index = np.nanargmin(np.abs(fpr - fnr))
#         eer = float((fpr[eer_index] + fnr[eer_index]) / 2.0)

#     return {
#         "accuracy": float(accuracy),
#         "precision": float(precision),
#         "recall": float(recall),
#         "f1_score": float(f1),
#         "roc_auc": float(roc_auc) if roc_auc is not None else None,
#         "eer_approx": eer,
#         "specificity": float(specificity),
#         "false_positive_rate": float(false_positive_rate),
#         "false_negative_rate": float(false_negative_rate),
#         "true_negative": int(tn),
#         "false_positive": int(fp),
#         "false_negative": int(fn),
#         "true_positive": int(tp),
#     }


# def evaluate_model(model, loader, criterion, device):
#     model.eval()
#     total_loss = 0.0
#     all_labels = []
#     all_probabilities = []

#     with torch.no_grad():
#         for waveforms, labels in loader:
#             waveforms = waveforms.to(device)
#             labels = labels.to(device)
#             logits = model(waveforms)
#             loss = criterion(logits, labels)
#             probabilities = torch.sigmoid(logits)

#             total_loss += loss.item() * len(labels)
#             all_labels.extend(labels.cpu().numpy().tolist())
#             all_probabilities.extend(probabilities.cpu().numpy().tolist())

#     average_loss = total_loss / len(loader.dataset)
#     metrics = calculate_metrics(all_labels, all_probabilities)
#     return average_loss, metrics


# def train():
#     set_seed()
#     device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
#     print(f"\nUsing device: {device}")

#     MODEL_DIR.mkdir(parents=True, exist_ok=True)

#     items = collect_items(DATASET_DIR)
#     train_idx, val_idx, test_idx = split_dataset(items)

#     train_dataset = CombinedVoiceDataset(items, augment=True)
#     eval_dataset = CombinedVoiceDataset(items, augment=False)

#     train_sampler = build_balanced_sampler(items, train_idx)

#     train_loader = DataLoader(
#         Subset(train_dataset, train_idx),
#         batch_size=BATCH_SIZE,
#         sampler=train_sampler,
#         num_workers=0,
#     )
#     val_loader = DataLoader(
#         Subset(eval_dataset, val_idx),
#         batch_size=BATCH_SIZE,
#         shuffle=False,
#         num_workers=0,
#     )
#     test_loader = DataLoader(
#         Subset(eval_dataset, test_idx),
#         batch_size=BATCH_SIZE,
#         shuffle=False,
#         num_workers=0,
#     )

#     model = AudioClassifier().to(device)
#     criterion = nn.BCEWithLogitsLoss()
#     optimizer = torch.optim.AdamW(
#         model.parameters(),
#         lr=LEARNING_RATE,
#         weight_decay=WEIGHT_DECAY,
#     )

#     best_val_loss = float("inf")

#     for epoch in range(EPOCHS):
#         model.train()
#         running_loss = 0.0
        
#         for step, (waveforms, labels) in enumerate(train_loader):
#             waveforms = waveforms.to(device)
#             labels = labels.to(device)

#             optimizer.zero_grad()
#             logits = model(waveforms)
#             loss = criterion(logits, labels)
#             loss.backward()
#             optimizer.step()

#             running_loss += loss.item() * len(labels)
#             if step % 25 == 0:
#                 print(
#                     f"  Epoch [{epoch + 1}/{EPOCHS}] Step [{step}/{len(train_loader)}] "
#                     f"Loss: {loss.item():.4f}",
#                     flush=True,
#                 )

#         train_loss = running_loss / len(train_loader.dataset)
#         val_loss, val_metrics = evaluate_model(model, val_loader, criterion, device)

#         print(
#             f"\nEpoch [{epoch + 1}/{EPOCHS}]"
#             f"\nTrain loss: {train_loss:.4f}"
#             f"\nVal loss:   {val_loss:.4f}"
#             f"\nVal accuracy: {val_metrics['accuracy']:.4f}"
#             f"\nVal precision: {val_metrics['precision']:.4f}"
#             f"\nVal recall: {val_metrics['recall']:.4f}"
#             f"\nVal F1: {val_metrics['f1_score']:.4f}"
#             f"\nVal FPR: {val_metrics['false_positive_rate']:.4f}"
#         )

#         if val_loss < best_val_loss:
#             best_val_loss = val_loss
#             checkpoint = {
#                 "model_state_dict": model.state_dict(),
#                 "sample_rate": SAMPLE_RATE,
#                 "duration_seconds": DURATION_SECONDS,
#                 "threshold": THRESHOLD,
#                 "in_channels": 3,
#                 "labels": {"0": "REAL", "1": "FAKE"},
#             }
#             torch.save(checkpoint, MODEL_PATH)
#             print("Best model saved.")

#     print("\nLoading best model for final test evaluation...")
#     checkpoint = torch.load(MODEL_PATH, map_location=device)
#     model.load_state_dict(checkpoint["model_state_dict"])

#     test_loss, test_metrics = evaluate_model(model, test_loader, criterion, device)
#     test_metrics["test_loss"] = float(test_loss)
#     test_metrics["threshold"] = THRESHOLD

#     print("\n========== FINAL TEST RESULTS ==========")
#     for name, value in test_metrics.items():
#         print(f"{name}: {value}")

#     with open(METRICS_PATH, "w", encoding="utf-8") as file:
#         json.dump(test_metrics, file, indent=4)

#     print(f"\nMetrics saved to: {METRICS_PATH}")

#     all_labels = []
#     all_probabilities = []
#     model.eval()

#     with torch.no_grad():
#         for waveforms, labels in test_loader:
#             logits = model(waveforms.to(device))
#             probabilities = torch.sigmoid(logits)
#             all_labels.extend(labels.numpy().tolist())
#             all_probabilities.extend(probabilities.cpu().numpy().tolist())

#     predictions = (np.array(all_probabilities) >= THRESHOLD).astype(int)

#     print("\nClassification report:")
#     print(
#         classification_report(
#             all_labels,
#             predictions,
#             labels=[0, 1],
#             target_names=["REAL", "FAKE"],
#             zero_division=0,
#         )
#     )

#     print("\nTraining completed.")
#     print(f"Model: {MODEL_PATH}")


# def predict_audio(audio_path):
#     audio_path = Path(audio_path)
#     if not audio_path.exists():
#         raise FileNotFoundError(f"Audio file not found: {audio_path}")

#     device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
#     if not MODEL_PATH.exists():
#         raise FileNotFoundError(f"Trained model not found: {MODEL_PATH}. Run training first.")

#     checkpoint = torch.load(MODEL_PATH, map_location=device)
#     model = AudioClassifier().to(device)
#     model.load_state_dict(checkpoint["model_state_dict"])
#     model.eval()

#     windows = extract_multi_windows(audio_path, num_windows=5).to(device)

#     with torch.no_grad():
#         logits = model(windows)
#         fake_probability = torch.sigmoid(logits).mean().item()

#     real_probability = 1.0 - fake_probability
#     threshold = float(checkpoint.get("threshold", THRESHOLD))
#     prediction = "FAKE / SPOOF" if fake_probability >= threshold else "REAL / BONAFIDE"

#     print("\n========== VOICEGUARD PREDICTION ==========")
#     print(f"Audio file: {audio_path}")
#     print(f"Prediction: {prediction}")
#     print(f"Fake probability: {fake_probability * 100:.2f}%")
#     print(f"Real probability: {real_probability * 100:.2f}%")
#     print(f"Decision threshold: {threshold:.2f}")

#     return {
#         "filename": str(audio_path),
#         "prediction": prediction,
#         "fake_probability": round(fake_probability, 6),
#         "real_probability": round(real_probability, 6),
#         "threshold": threshold,
#     }


# if __name__ == "__main__":
#     parser = argparse.ArgumentParser(description="VoiceGuard AI audio deepfake detection")
#     parser.add_argument("--mode", choices=["train", "predict"], default="train")
#     parser.add_argument("--audio", type=str, default=None)
#     args = parser.parse_args()

#     if args.mode == "train":
#         train()
#     elif args.mode == "predict":
#         if not args.audio:
#             parser.error("--audio is required when mode is predict")
#         result = predict_audio(args.audio)
#         print("\nPrediction JSON:")
#         print(json.dumps(result, indent=4))

# import argparse
# import json
# import os
# import random
# from pathlib import Path

# import miniaudio
# import numpy as np
# import torch
# import torch.nn as nn
# import torchaudio.functional as F_audio
# import torchaudio.transforms as T
# from dotenv import load_dotenv
# from pymongo import MongoClient
# from sklearn.metrics import (
#     accuracy_score,
#     classification_report,
#     confusion_matrix,
#     f1_score,
#     precision_score,
#     recall_score,
#     roc_auc_score,
#     roc_curve,
# )
# from sklearn.model_selection import GroupShuffleSplit
# from torch.utils.data import DataLoader, Dataset, Subset, WeightedRandomSampler

# BACKEND_DIR = Path(__file__).resolve().parent
# load_dotenv(BACKEND_DIR / ".env")
# load_dotenv()

# SEED = 42
# SAMPLE_RATE = 16000
# DURATION_SECONDS = 3
# TARGET_LENGTH = SAMPLE_RATE * DURATION_SECONDS

# MAX_REAL_CHUNKS_PER_FILE = 12
# MAX_FAKE_CHUNKS_PER_FILE = 6
# MAX_ASVSPOOF_FILES = 1500

# BATCH_SIZE = 64
# EPOCHS = 6
# LEARNING_RATE = 0.001
# WEIGHT_DECAY = 0.0001
# POS_WEIGHT = 0.65
# THRESHOLD = 0.5

# MONGO_DB_NAME = "voiceguard_db"
# MONGO_COLLECTION_NAME = "dataset_samples"

# DATASET_DIR = BACKEND_DIR / "dataset"
# MODEL_DIR = BACKEND_DIR / "app" / "ml" / "saved_models"
# MODEL_PATH = MODEL_DIR / "voice_model.pt"
# METRICS_PATH = MODEL_DIR / "evaluation_metrics.json"

# AUDIO_EXTENSIONS = {".wav", ".flac", ".mp3", ".ogg", ".m4a", ".aac", ".webm"}

# _AUDIO_CACHE: dict[str, np.ndarray] = {}


# def set_seed(seed: int = SEED):
#     random.seed(seed)
#     np.random.seed(seed)
#     torch.manual_seed(seed)
#     if torch.cuda.is_available():
#         torch.cuda.manual_seed_all(seed)


# def decode_full_audio(file_path: Path) -> np.ndarray:
#     key = str(file_path.resolve())
#     cached = _AUDIO_CACHE.get(key)
#     if cached is not None:
#         return cached

#     decoded = miniaudio.decode_file(
#         str(file_path),
#         sample_rate=SAMPLE_RATE,
#         nchannels=1,
#         output_format=miniaudio.SampleFormat.SIGNED16,
#     )
#     samples = np.frombuffer(decoded.samples, dtype=np.int16).astype(np.float32) / 32768.0
#     if samples.size == 0:
#         raise ValueError(f"Empty audio file: {file_path}")

#     if samples.size <= 2_000_000:
#         _AUDIO_CACHE[key] = samples
#     return samples


# def extract_chunk(
#     file_path: Path,
#     start_sample: int | None = None,
#     random_crop: bool = False,
# ) -> torch.Tensor:
#     samples = decode_full_audio(file_path)

#     if len(samples) > TARGET_LENGTH:
#         max_start = len(samples) - TARGET_LENGTH
#         if start_sample is not None:
#             start = min(max(0, start_sample), max_start)
#         elif random_crop:
#             start = np.random.randint(0, max_start + 1)
#         else:
#             start = max_start // 2
#         samples = samples[start : start + TARGET_LENGTH]
#     elif len(samples) < TARGET_LENGTH:
#         samples = np.pad(samples, (0, TARGET_LENGTH - len(samples)), mode="constant")

#     return torch.from_numpy(samples.copy()).float()


# def extract_multi_windows(file_path: Path, num_windows: int = 5) -> torch.Tensor:
#     """Extract evenly spaced 3-second windows for reliable inference on short or long files."""
#     samples = decode_full_audio(file_path)
#     if len(samples) <= TARGET_LENGTH:
#         padded = np.pad(samples, (0, TARGET_LENGTH - len(samples)), mode="constant")
#         return torch.from_numpy(padded.copy()).float().unsqueeze(0)

#     max_start = len(samples) - TARGET_LENGTH
#     starts = np.linspace(0, max_start, num=num_windows, dtype=int)
#     windows = [
#         torch.from_numpy(samples[s : s + TARGET_LENGTH].copy()).float()
#         for s in starts
#     ]
#     return torch.stack(windows, dim=0)


# class CombinedVoiceDataset(Dataset):
#     def __init__(self, items, augment: bool = False):
#         self.items = items
#         self.augment = augment

#     def __len__(self):
#         return len(self.items)

#     def __getitem__(self, index):
#         audio_path, label, start_sample = self.items[index]
#         waveform = extract_chunk(
#             audio_path,
#             start_sample=start_sample,
#             random_crop=self.augment and start_sample is None,
#         )

#         if self.augment:
#             gain = random.uniform(0.7, 1.3)
#             waveform = waveform * gain
#             noise = torch.randn_like(waveform) * 0.003
#             waveform = torch.clamp(waveform + noise, min=-1.0, max=1.0)

#         return waveform, torch.tensor(label, dtype=torch.float32)


# def _normalize_label(raw_label) -> int | None:
#     if raw_label in (0, 0.0, "0", "real", "bonafide", "human", "verified_human"):
#         return 0
#     if raw_label in (1, 1.0, "1", "fake", "spoof", "deepfake", "deepfake_blocked"):
#         return 1
#     return None


# def _resolve_audio_path(raw_path: str) -> Path | None:
#     candidate = Path(raw_path)
#     for path in (
#         candidate,
#         BACKEND_DIR / candidate,
#         DATASET_DIR / candidate,
#         BACKEND_DIR.parent / candidate,
#     ):
#         if path.exists() and path.is_file():
#             return path.resolve()
#     return None


# def _expand_file_to_chunks(file_path: Path, label: int) -> list[tuple[Path, int, int | None]]:
#     """Split long audio files into balanced 3s chunks; keep short files as 1 item."""
#     max_chunks = MAX_REAL_CHUNKS_PER_FILE if label == 0 else MAX_FAKE_CHUNKS_PER_FILE
#     try:
#         info = miniaudio.get_file_info(str(file_path))
#         sr = getattr(info, "sample_rate", SAMPLE_RATE) or SAMPLE_RATE
#         duration = getattr(info, "duration", 0) or 0
#         est_samples = int(duration * sr) if duration < 100000 else int(duration)
#     except Exception:
#         est_samples = TARGET_LENGTH

#     if est_samples < TARGET_LENGTH * 2:
#         return [(file_path, label, None)]

#     samples = decode_full_audio(file_path)
#     chunks = []
#     for start in range(0, len(samples) - TARGET_LENGTH + 1, TARGET_LENGTH):
#         seg = samples[start : start + TARGET_LENGTH]
#         rms = float(np.sqrt(np.mean(seg ** 2)))
#         if rms > 0.005:
#             chunks.append((file_path, label, start))
#         if len(chunks) >= max_chunks:
#             break

#     return chunks if chunks else [(file_path, label, None)]


# def collect_items(dataset_root: Path):
#     unique_files: dict[str, tuple[Path, int, str]] = {}
#     source_counts = {"real_folder": 0, "fake_folder": 0, "mongodb": 0, "asvspoof_dev": 0}

#     # 1. Local real/ and fake/ folders first
#     for folder_name, label, tag in [
#         ("real", 0, "real_folder"),
#         ("fake", 1, "fake_folder"),
#     ]:
#         folder = dataset_root / folder_name
#         if folder.exists():
#             for path in sorted(folder.rglob("*")):
#                 if path.is_file() and path.suffix.lower() in AUDIO_EXTENSIONS:
#                     resolved = path.resolve()
#                     key = str(resolved)
#                     if key not in unique_files:
#                         unique_files[key] = (resolved, label, tag)
#                         source_counts[tag] += 1

#     # 2. MongoDB records next
#     mongo_uri = os.getenv("MONGODB_URI") or os.getenv("MONGO_URL")
#     if mongo_uri:
#         try:
#             client = MongoClient(mongo_uri, serverSelectionTimeoutMS=4000)
#             collection = client[MONGO_DB_NAME][MONGO_COLLECTION_NAME]
#             docs = list(
#                 collection.find({}, {"file_path": 1, "path": 1, "audio_path": 1, "target": 1, "label": 1})
#             )
#             for doc in docs:
#                 raw_path = doc.get("file_path") or doc.get("path") or doc.get("audio_path")
#                 raw_label = doc.get("target") if doc.get("target") is not None else doc.get("label")
#                 label = _normalize_label(raw_label)
#                 if not raw_path or label is None:
#                     continue
#                 resolved = _resolve_audio_path(str(raw_path))
#                 if resolved and resolved.suffix.lower() in AUDIO_EXTENSIONS:
#                     key = str(resolved)
#                     if key not in unique_files:
#                         unique_files[key] = (resolved, label, "mongodb")
#                         source_counts["mongodb"] += 1
#             print(f"Loaded {source_counts['mongodb']} valid records from {MONGO_DB_NAME}.{MONGO_COLLECTION_NAME}")
#         except Exception as exc:
#             print(f"Warning: Could not read from MongoDB ({exc}). Continuing with local dataset folders.")

#     # 3. ASVspoof 2019 LA dev split (capped so local real/fake and custom samples aren't swamped)
#     protocol_path = (
#         dataset_root / "LA" / "LA" / "ASVspoof2019_LA_cm_protocols" / "ASVspoof2019.LA.cm.dev.trl.txt"
#     )
#     audio_dir = dataset_root / "LA" / "LA" / "ASVspoof2019_LA_dev" / "flac"
#     if protocol_path.exists() and audio_dir.exists():
#         with open(protocol_path, "r", encoding="utf-8") as file:
#             for line in file:
#                 if source_counts["asvspoof_dev"] >= MAX_ASVSPOOF_FILES:
#                     break
#                 parts = line.strip().split()
#                 if len(parts) < 5:
#                     continue
#                 utterance_id = parts[1]
#                 label = _normalize_label(parts[-1].lower())
#                 if label is None:
#                     continue
#                 audio_path = audio_dir / f"{utterance_id}.flac"
#                 if audio_path.exists():
#                     resolved = audio_path.resolve()
#                     key = str(resolved)
#                     if key not in unique_files:
#                         unique_files[key] = (resolved, label, "asvspoof_dev")
#                         source_counts["asvspoof_dev"] += 1

#     if not unique_files:
#         raise RuntimeError("No audio files found. Check dataset/real, dataset/fake, MongoDB, and ASVspoof paths.")

#     chunked_items: list[tuple[Path, int, int | None]] = []
#     for file_path, label, _ in unique_files.values():
#         chunked_items.extend(_expand_file_to_chunks(file_path, label))

#     labels = [label for _, label, _ in chunked_items]
#     print("\nDataset information")
#     print("-------------------")
#     print(f"Source counts:       {source_counts}")
#     print(f"Unique audio files:  {len(unique_files)}")
#     print(f"Total 3s segments:   {len(chunked_items)}")
#     print(f"Real / Bonafide (0): {labels.count(0)}")
#     print(f"Fake / Spoof (1):    {labels.count(1)}")

#     if len(set(labels)) != 2:
#         raise RuntimeError("Both classes are required: real (0) and fake (1).")

#     return chunked_items


# class AudioClassifier(nn.Module):
#     def __init__(self):
#         super().__init__()
#         self.spectrogram = T.MelSpectrogram(
#             sample_rate=SAMPLE_RATE,
#             n_fft=512,
#             hop_length=160,
#             n_mels=64,
#         )
#         self.to_db = T.AmplitudeToDB(top_db=80.0)

#         # 3 input channels: [Per-bin Normalized Log-Mel, Delta, Delta-Delta]
#         self.conv = nn.Sequential(
#             nn.Conv2d(3, 24, kernel_size=3, stride=1, padding=1),
#             nn.BatchNorm2d(24),
#             nn.ReLU(),
#             nn.MaxPool2d(2, 2),

#             nn.Conv2d(24, 48, kernel_size=3, stride=1, padding=1),
#             nn.BatchNorm2d(48),
#             nn.ReLU(),
#             nn.MaxPool2d(2, 2),

#             nn.Conv2d(48, 96, kernel_size=3, stride=1, padding=1),
#             nn.BatchNorm2d(96),
#             nn.ReLU(),
#             nn.AdaptiveAvgPool2d((1, 1)),
#         )

#         self.fc = nn.Sequential(
#             nn.Flatten(),
#             nn.Dropout(0.3),
#             nn.Linear(96, 1),
#         )

#     def forward(self, waveform):
#         spec = self.to_db(self.spectrogram(waveform))  # [batch, 64, time]
#         mean = spec.mean(dim=-1, keepdim=True)
#         std = spec.std(dim=-1, keepdim=True).clamp_min(1e-5)
#         spec = (spec - mean) / std

#         delta1 = F_audio.compute_deltas(spec)
#         delta2 = F_audio.compute_deltas(delta1)
#         features_in = torch.stack([spec, delta1, delta2], dim=1)

#         features = self.conv(features_in)
#         logits = self.fc(features)
#         return logits.squeeze(1)


# def split_dataset(items):
#     groups = [str(path) for path, _, _ in items]
#     indices = np.arange(len(items))

#     gss_test = GroupShuffleSplit(n_splits=1, test_size=0.20, random_state=SEED)
#     train_val_idx, test_idx = next(gss_test.split(indices, groups=groups))

#     train_val_groups = [groups[i] for i in train_val_idx]
#     gss_val = GroupShuffleSplit(n_splits=1, test_size=0.20, random_state=SEED)
#     rel_train_idx, rel_val_idx = next(gss_val.split(train_val_idx, groups=train_val_groups))

#     train_idx = train_val_idx[rel_train_idx]
#     val_idx = train_val_idx[rel_val_idx]

#     print("\nData split (grouped by source file)")
#     print("-----------------------------------")
#     print(f"Training segments:   {len(train_idx)}")
#     print(f"Validation segments: {len(val_idx)}")
#     print(f"Testing segments:    {len(test_idx)}")

#     return train_idx, val_idx, test_idx


# def build_balanced_sampler(items, train_idx) -> WeightedRandomSampler:
#     train_labels = [items[i][1] for i in train_idx]
#     class_counts = np.bincount(train_labels, minlength=2).clip(min=1)
#     class_weights = 1.0 / class_counts
#     sample_weights = torch.DoubleTensor([class_weights[lbl] for lbl in train_labels])
#     return WeightedRandomSampler(
#         weights=sample_weights,
#         num_samples=len(sample_weights),
#         replacement=True,
#     )


# def calculate_metrics(labels, probabilities, threshold=THRESHOLD):
#     labels = np.asarray(labels).astype(int)
#     probabilities = np.asarray(probabilities)
#     predictions = (probabilities >= threshold).astype(int)

#     tn, fp, fn, tp = confusion_matrix(labels, predictions, labels=[0, 1]).ravel()
#     accuracy = accuracy_score(labels, predictions)
#     precision = precision_score(labels, predictions, zero_division=0)
#     recall = recall_score(labels, predictions, zero_division=0)
#     f1 = f1_score(labels, predictions, zero_division=0)

#     false_positive_rate = fp / (fp + tn) if (fp + tn) else 0.0
#     false_negative_rate = fn / (fn + tp) if (fn + tp) else 0.0
#     specificity = tn / (tn + fp) if (tn + fp) else 0.0

#     try:
#         roc_auc = roc_auc_score(labels, probabilities)
#     except ValueError:
#         roc_auc = None

#     eer = None
#     if len(np.unique(labels)) == 2:
#         fpr, tpr, _ = roc_curve(labels, probabilities)
#         fnr = 1.0 - tpr
#         eer_index = np.nanargmin(np.abs(fpr - fnr))
#         eer = float((fpr[eer_index] + fnr[eer_index]) / 2.0)

#     return {
#         "accuracy": float(accuracy),
#         "precision": float(precision),
#         "recall": float(recall),
#         "f1_score": float(f1),
#         "roc_auc": float(roc_auc) if roc_auc is not None else None,
#         "eer_approx": eer,
#         "specificity": float(specificity),
#         "false_positive_rate": float(false_positive_rate),
#         "false_negative_rate": float(false_negative_rate),
#         "true_negative": int(tn),
#         "false_positive": int(fp),
#         "false_negative": int(fn),
#         "true_positive": int(tp),
#     }


# def evaluate_model(model, loader, criterion, device, threshold=THRESHOLD):
#     model.eval()
#     total_loss = 0.0
#     all_labels = []
#     all_probabilities = []

#     with torch.no_grad():
#         for waveforms, labels in loader:
#             waveforms = waveforms.to(device)
#             labels = labels.to(device)
#             logits = model(waveforms)
#             loss = criterion(logits, labels)
#             probabilities = torch.sigmoid(logits)

#             total_loss += loss.item() * len(labels)
#             all_labels.extend(labels.cpu().numpy().tolist())
#             all_probabilities.extend(probabilities.cpu().numpy().tolist())

#     average_loss = total_loss / len(loader.dataset)
#     metrics = calculate_metrics(all_labels, all_probabilities, threshold=threshold)
#     return average_loss, metrics


# def collect_probabilities(model, loader, device):
#     model.eval()
#     all_labels = []
#     all_probabilities = []

#     with torch.no_grad():
#         for waveforms, labels in loader:
#             logits = model(waveforms.to(device))
#             probabilities = torch.sigmoid(logits)
#             all_labels.extend(labels.cpu().numpy().tolist())
#             all_probabilities.extend(probabilities.cpu().numpy().tolist())

#     return np.asarray(all_labels, dtype=int), np.asarray(all_probabilities, dtype=float)


# def find_best_threshold(labels, probabilities):
#     if len(np.unique(labels)) < 2:
#         return THRESHOLD

#     fpr, tpr, thresholds = roc_curve(labels, probabilities)
#     best_idx = int(np.nanargmax(tpr - fpr))
#     best_thresh = float(thresholds[best_idx])
#     return best_thresh if 0.05 <= best_thresh <= 0.95 else THRESHOLD


# def train():
#     set_seed()
#     device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
#     print(f"\nUsing device: {device}")

#     MODEL_DIR.mkdir(parents=True, exist_ok=True)

#     items = collect_items(DATASET_DIR)
#     train_idx, val_idx, test_idx = split_dataset(items)

#     train_dataset = CombinedVoiceDataset(items, augment=True)
#     eval_dataset = CombinedVoiceDataset(items, augment=False)

#     train_sampler = build_balanced_sampler(items, train_idx)

#     train_loader = DataLoader(
#         Subset(train_dataset, train_idx),
#         batch_size=BATCH_SIZE,
#         sampler=train_sampler,
#         num_workers=0,
#     )
#     val_loader = DataLoader(
#         Subset(eval_dataset, val_idx),
#         batch_size=BATCH_SIZE,
#         shuffle=False,
#         num_workers=0,
#     )
#     test_loader = DataLoader(
#         Subset(eval_dataset, test_idx),
#         batch_size=BATCH_SIZE,
#         shuffle=False,
#         num_workers=0,
#     )

#     model = AudioClassifier().to(device)
#     pos_weight = torch.tensor([POS_WEIGHT], device=device)
#     criterion = nn.BCEWithLogitsLoss(pos_weight=pos_weight)
#     optimizer = torch.optim.AdamW(
#         model.parameters(),
#         lr=LEARNING_RATE,
#         weight_decay=WEIGHT_DECAY,
#     )

#     best_val_loss = float("inf")

#     for epoch in range(EPOCHS):
#         model.train()
#         running_loss = 0.0

#         for step, (waveforms, labels) in enumerate(train_loader):
#             waveforms = waveforms.to(device)
#             labels = labels.to(device)

#             optimizer.zero_grad()
#             logits = model(waveforms)
#             loss = criterion(logits, labels)
#             loss.backward()
#             optimizer.step()

#             running_loss += loss.item() * len(labels)
#             if step % 25 == 0:
#                 print(
#                     f"  Epoch [{epoch + 1}/{EPOCHS}] Step [{step}/{len(train_loader)}] "
#                     f"Loss: {loss.item():.4f}",
#                     flush=True,
#                 )

#         train_loss = running_loss / len(train_loader.dataset)
#         val_loss, val_metrics = evaluate_model(model, val_loader, criterion, device, threshold=THRESHOLD)

#         print(
#             f"\nEpoch [{epoch + 1}/{EPOCHS}]"
#             f"\nTrain loss: {train_loss:.4f}"
#             f"\nVal loss:   {val_loss:.4f}"
#             f"\nVal accuracy: {val_metrics['accuracy']:.4f}"
#             f"\nVal precision: {val_metrics['precision']:.4f}"
#             f"\nVal recall: {val_metrics['recall']:.4f}"
#             f"\nVal F1: {val_metrics['f1_score']:.4f}"
#             f"\nVal FPR: {val_metrics['false_positive_rate']:.4f}"
#         )

#         if val_loss < best_val_loss:
#             best_val_loss = val_loss
#             checkpoint = {
#                 "model_state_dict": model.state_dict(),
#                 "sample_rate": SAMPLE_RATE,
#                 "duration_seconds": DURATION_SECONDS,
#                 "threshold": THRESHOLD,
#                 "in_channels": 3,
#                 "labels": {"0": "REAL", "1": "FAKE"},
#             }
#             torch.save(checkpoint, MODEL_PATH)
#             print("Best model saved.")

#     print("\nLoading best model for threshold tuning and final test evaluation...")
#     checkpoint = torch.load(MODEL_PATH, map_location=device)
#     model.load_state_dict(checkpoint["model_state_dict"])

#     val_labels, val_probs = collect_probabilities(model, val_loader, device)
#     best_threshold = find_best_threshold(val_labels, val_probs)
#     print(f"Tuned validation threshold: {best_threshold:.4f}")

#     checkpoint["threshold"] = best_threshold
#     torch.save(checkpoint, MODEL_PATH)

#     test_loss, _ = evaluate_model(model, test_loader, criterion, device, threshold=best_threshold)
#     test_labels, test_probs = collect_probabilities(model, test_loader, device)
#     test_metrics = calculate_metrics(test_labels, test_probs, threshold=best_threshold)
#     test_metrics["test_loss"] = float(test_loss)
#     test_metrics["threshold"] = best_threshold

#     print("\n========== FINAL TEST RESULTS ==========")
#     for name, value in test_metrics.items():
#         print(f"{name}: {value}")

#     with open(METRICS_PATH, "w", encoding="utf-8") as file:
#         json.dump(test_metrics, file, indent=4)

#     print(f"\nMetrics saved to: {METRICS_PATH}")

#     predictions = (test_probs >= best_threshold).astype(int)
#     print("\nClassification report:")
#     print(
#         classification_report(
#             test_labels,
#             predictions,
#             labels=[0, 1],
#             target_names=["REAL", "FAKE"],
#             zero_division=0,
#         )
#     )

#     print("\nTraining completed.")
#     print(f"Model: {MODEL_PATH}")


# def predict_audio(audio_path):
#     audio_path = Path(audio_path)
#     if not audio_path.exists():
#         raise FileNotFoundError(f"Audio file not found: {audio_path}")

#     device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
#     if not MODEL_PATH.exists():
#         raise FileNotFoundError(f"Trained model not found: {MODEL_PATH}. Run training first.")

#     checkpoint = torch.load(MODEL_PATH, map_location=device)
#     model = AudioClassifier().to(device)
#     model.load_state_dict(checkpoint["model_state_dict"])
#     model.eval()

#     windows = extract_multi_windows(audio_path, num_windows=5).to(device)

#     with torch.no_grad():
#         logits = model(windows)
#         fake_probability = torch.sigmoid(logits).mean().item()

#     real_probability = 1.0 - fake_probability
#     threshold = float(checkpoint.get("threshold", THRESHOLD))
#     prediction = "FAKE / SPOOF" if fake_probability >= threshold else "REAL / BONAFIDE"

#     print("\n========== VOICEGUARD PREDICTION ==========")
#     print(f"Audio file: {audio_path}")
#     print(f"Prediction: {prediction}")
#     print(f"Fake probability: {fake_probability * 100:.2f}%")
#     print(f"Real probability: {real_probability * 100:.2f}%")
#     print(f"Decision threshold: {threshold:.2f}")

#     return {
#         "filename": str(audio_path),
#         "prediction": prediction,
#         "fake_probability": round(fake_probability, 6),
#         "real_probability": round(real_probability, 6),
#         "threshold": threshold,
#     }


# if __name__ == "__main__":
#     parser = argparse.ArgumentParser(description="VoiceGuard AI audio deepfake detection")
#     parser.add_argument("--mode", choices=["train", "predict"], default="train")
#     parser.add_argument("--audio", type=str, default=None)
#     args = parser.parse_args()

#     if args.mode == "train":
#         train()
#     elif args.mode == "predict":
#         if not args.audio:
#             parser.error("--audio is required when mode is predict")
#         result = predict_audio(args.audio)
#         print("\nPrediction JSON:")
#         print(json.dumps(result, indent=4))


import argparse
import json
import os
import random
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
from sklearn.model_selection import GroupShuffleSplit
from torch.utils.data import DataLoader, Dataset, Subset, WeightedRandomSampler

BACKEND_DIR = Path(__file__).resolve().parent
load_dotenv(BACKEND_DIR / ".env")
load_dotenv()

SEED = 42
SAMPLE_RATE = 16000
DURATION_SECONDS = 3
TARGET_LENGTH = SAMPLE_RATE * DURATION_SECONDS

MAX_REAL_CHUNKS_PER_FILE = 12
MAX_FAKE_CHUNKS_PER_FILE = 6
MAX_ASVSPOOF_FILES = 3500

BATCH_SIZE = 64
EPOCHS = 15
LEARNING_RATE = 0.001
WEIGHT_DECAY = 0.0001
POS_WEIGHT = 1.0
MAX_TARGET_FNR = 0.08  # Catch at least 92% of deepfakes on validation set
THRESHOLD = 0.5

MONGO_DB_NAME = "voiceguard_db"
MONGO_COLLECTION_NAME = "dataset_samples"

DATASET_DIR = BACKEND_DIR / "dataset"
MODEL_DIR = BACKEND_DIR / "app" / "ml" / "saved_models"
MODEL_PATH = MODEL_DIR / "voice_model.pt"
METRICS_PATH = MODEL_DIR / "evaluation_metrics.json"

AUDIO_EXTENSIONS = {".wav", ".flac", ".mp3", ".ogg", ".m4a", ".aac", ".webm"}

_AUDIO_CACHE: dict[str, np.ndarray] = {}


def set_seed(seed: int = SEED):
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)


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


def extract_chunk(
    file_path: Path,
    start_sample: int | None = None,
    random_crop: bool = False,
) -> torch.Tensor:
    samples = decode_full_audio(file_path)

    if len(samples) > TARGET_LENGTH:
        max_start = len(samples) - TARGET_LENGTH
        if start_sample is not None:
            start = min(max(0, start_sample), max_start)
        elif random_crop:
            start = np.random.randint(0, max_start + 1)
        else:
            start = max_start // 2
        samples = samples[start : start + TARGET_LENGTH]
    elif len(samples) < TARGET_LENGTH:
        samples = np.pad(samples, (0, TARGET_LENGTH - len(samples)), mode="constant")

    return torch.from_numpy(samples.copy()).float()


def extract_multi_windows(file_path: Path, num_windows: int = 5) -> torch.Tensor:
    """Extract evenly spaced 3-second windows for reliable inference on short or long files."""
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


class CombinedVoiceDataset(Dataset):
    def __init__(self, items, augment: bool = False):
        self.items = items
        self.augment = augment

    def __len__(self):
        return len(self.items)

    def __getitem__(self, index):
        audio_path, label, start_sample = self.items[index]
        waveform = extract_chunk(
            audio_path,
            start_sample=start_sample,
            random_crop=self.augment and start_sample is None,
        )

        if self.augment:
            gain = random.uniform(0.7, 1.3)
            waveform = waveform * gain
            noise = torch.randn_like(waveform) * 0.003
            waveform = torch.clamp(waveform + noise, min=-1.0, max=1.0)

        return waveform, torch.tensor(label, dtype=torch.float32)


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


def _expand_file_to_chunks(file_path: Path, label: int) -> list[tuple[Path, int, int | None]]:
    """Split long audio files into balanced 3s chunks; keep short files as 1 item."""
    max_chunks = MAX_REAL_CHUNKS_PER_FILE if label == 0 else MAX_FAKE_CHUNKS_PER_FILE
    try:
        info = miniaudio.get_file_info(str(file_path))
        sr = getattr(info, "sample_rate", SAMPLE_RATE) or SAMPLE_RATE
        duration = getattr(info, "duration", 0) or 0
        est_samples = int(duration * sr) if duration < 100000 else int(duration)
    except Exception:
        est_samples = TARGET_LENGTH

    if est_samples < TARGET_LENGTH * 2:
        return [(file_path, label, None)]

    samples = decode_full_audio(file_path)
    chunks = []
    for start in range(0, len(samples) - TARGET_LENGTH + 1, TARGET_LENGTH):
        seg = samples[start : start + TARGET_LENGTH]
        rms = float(np.sqrt(np.mean(seg ** 2)))
        if rms > 0.005:
            chunks.append((file_path, label, start))
        if len(chunks) >= max_chunks:
            break

    return chunks if chunks else [(file_path, label, None)]


def collect_items(dataset_root: Path):
    unique_files: dict[str, tuple[Path, int, str]] = {}
    source_counts = {"real_folder": 0, "fake_folder": 0, "mongodb": 0, "asvspoof_dev": 0}

    # 1. Local real/ and fake/ folders first
    for folder_name, label, tag in [
        ("real", 0, "real_folder"),
        ("fake", 1, "fake_folder"),
    ]:
        folder = dataset_root / folder_name
        if folder.exists():
            for path in sorted(folder.rglob("*")):
                if path.is_file() and path.suffix.lower() in AUDIO_EXTENSIONS:
                    resolved = path.resolve()
                    key = str(resolved)
                    if key not in unique_files:
                        unique_files[key] = (resolved, label, tag)
                        source_counts[tag] += 1

    # 2. MongoDB records next
    mongo_uri = os.getenv("MONGODB_URI") or os.getenv("MONGO_URL")
    if mongo_uri:
        try:
            client = MongoClient(mongo_uri, serverSelectionTimeoutMS=4000)
            collection = client[MONGO_DB_NAME][MONGO_COLLECTION_NAME]
            docs = list(
                collection.find({}, {"file_path": 1, "path": 1, "audio_path": 1, "target": 1, "label": 1})
            )
            for doc in docs:
                raw_path = doc.get("file_path") or doc.get("path") or doc.get("audio_path")
                raw_label = doc.get("target") if doc.get("target") is not None else doc.get("label")
                label = _normalize_label(raw_label)
                if not raw_path or label is None:
                    continue
                resolved = _resolve_audio_path(str(raw_path))
                if resolved and resolved.suffix.lower() in AUDIO_EXTENSIONS:
                    key = str(resolved)
                    if key not in unique_files:
                        unique_files[key] = (resolved, label, "mongodb")
                        source_counts["mongodb"] += 1
            print(f"Loaded {source_counts['mongodb']} valid records from {MONGO_DB_NAME}.{MONGO_COLLECTION_NAME}")
        except Exception as exc:
            print(f"Warning: Could not read from MongoDB ({exc}). Continuing with local dataset folders.")

    # 3. ASVspoof 2019 LA dev split
    protocol_path = (
        dataset_root / "LA" / "LA" / "ASVspoof2019_LA_cm_protocols" / "ASVspoof2019.LA.cm.dev.trl.txt"
    )
    audio_dir = dataset_root / "LA" / "LA" / "ASVspoof2019_LA_dev" / "flac"
    if protocol_path.exists() and audio_dir.exists():
        with open(protocol_path, "r", encoding="utf-8") as file:
            for line in file:
                if source_counts["asvspoof_dev"] >= MAX_ASVSPOOF_FILES:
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
                    key = str(resolved)
                    if key not in unique_files:
                        unique_files[key] = (resolved, label, "asvspoof_dev")
                        source_counts["asvspoof_dev"] += 1

    if not unique_files:
        raise RuntimeError("No audio files found. Check dataset/real, dataset/fake, MongoDB, and ASVspoof paths.")

    chunked_items: list[tuple[Path, int, int | None]] = []
    for file_path, label, _ in unique_files.values():
        chunked_items.extend(_expand_file_to_chunks(file_path, label))

    labels = [label for _, label, _ in chunked_items]
    print("\nDataset information")
    print("-------------------")
    print(f"Source counts:       {source_counts}")
    print(f"Unique audio files:  {len(unique_files)}")
    print(f"Total 3s segments:   {len(chunked_items)}")
    print(f"Real / Bonafide (0): {labels.count(0)}")
    print(f"Fake / Spoof (1):    {labels.count(1)}")

    if len(set(labels)) != 2:
        raise RuntimeError("Both classes are required: real (0) and fake (1).")

    return chunked_items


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
        spec = self.to_db(self.spectrogram(waveform))  # [batch, 64, time]
        mean = spec.mean(dim=-1, keepdim=True)
        std = spec.std(dim=-1, keepdim=True).clamp_min(1e-5)
        spec = (spec - mean) / std

        delta1 = F_audio.compute_deltas(spec)
        delta2 = F_audio.compute_deltas(delta1)
        features_in = torch.stack([spec, delta1, delta2], dim=1)

        features = self.conv(features_in)
        logits = self.fc(features)
        return logits.squeeze(1)


def split_dataset(items):
    groups = [str(path) for path, _, _ in items]
    indices = np.arange(len(items))

    gss_test = GroupShuffleSplit(n_splits=1, test_size=0.20, random_state=SEED)
    train_val_idx, test_idx = next(gss_test.split(indices, groups=groups))

    train_val_groups = [groups[i] for i in train_val_idx]
    gss_val = GroupShuffleSplit(n_splits=1, test_size=0.20, random_state=SEED)
    rel_train_idx, rel_val_idx = next(gss_val.split(train_val_idx, groups=train_val_groups))

    train_idx = train_val_idx[rel_train_idx]
    val_idx = train_val_idx[rel_val_idx]

    print("\nData split (grouped by source file)")
    print("-----------------------------------")
    print(f"Training segments:   {len(train_idx)}")
    print(f"Validation segments: {len(val_idx)}")
    print(f"Testing segments:    {len(test_idx)}")

    return train_idx, val_idx, test_idx


def build_balanced_sampler(items, train_idx) -> WeightedRandomSampler:
    train_labels = [items[i][1] for i in train_idx]
    class_counts = np.bincount(train_labels, minlength=2).clip(min=1)
    class_weights = 1.0 / class_counts
    sample_weights = torch.DoubleTensor([class_weights[lbl] for lbl in train_labels])
    return WeightedRandomSampler(
        weights=sample_weights,
        num_samples=len(sample_weights),
        replacement=True,
    )


def calculate_metrics(labels, probabilities, threshold=THRESHOLD):
    labels = np.asarray(labels).astype(int)
    probabilities = np.asarray(probabilities)
    predictions = (probabilities >= threshold).astype(int)

    tn, fp, fn, tp = confusion_matrix(labels, predictions, labels=[0, 1]).ravel()
    accuracy = accuracy_score(labels, predictions)
    precision = precision_score(labels, predictions, zero_division=0)
    recall = recall_score(labels, predictions, zero_division=0)
    f1 = f1_score(labels, predictions, zero_division=0)

    false_positive_rate = fp / (fp + tn) if (fp + tn) else 0.0
    false_negative_rate = fn / (fn + tp) if (fn + tp) else 0.0
    specificity = tn / (tn + fp) if (tn + fp) else 0.0

    try:
        roc_auc = roc_auc_score(labels, probabilities)
    except ValueError:
        roc_auc = None

    eer = None
    if len(np.unique(labels)) == 2:
        fpr, tpr, _ = roc_curve(labels, probabilities)
        fnr = 1.0 - tpr
        eer_index = np.nanargmin(np.abs(fpr - fnr))
        eer = float((fpr[eer_index] + fnr[eer_index]) / 2.0)

    return {
        "accuracy": float(accuracy),
        "precision": float(precision),
        "recall": float(recall),
        "f1_score": float(f1),
        "roc_auc": float(roc_auc) if roc_auc is not None else None,
        "eer_approx": eer,
        "specificity": float(specificity),
        "false_positive_rate": float(false_positive_rate),
        "false_negative_rate": float(false_negative_rate),
        "true_negative": int(tn),
        "false_positive": int(fp),
        "false_negative": int(fn),
        "true_positive": int(tp),
    }


def evaluate_model(model, loader, criterion, device, threshold=THRESHOLD):
    model.eval()
    total_loss = 0.0
    all_labels = []
    all_probabilities = []

    with torch.no_grad():
        for waveforms, labels in loader:
            waveforms = waveforms.to(device)
            labels = labels.to(device)
            logits = model(waveforms)
            loss = criterion(logits, labels)
            probabilities = torch.sigmoid(logits)

            total_loss += loss.item() * len(labels)
            all_labels.extend(labels.cpu().numpy().tolist())
            all_probabilities.extend(probabilities.cpu().numpy().tolist())

    average_loss = total_loss / len(loader.dataset)
    metrics = calculate_metrics(all_labels, all_probabilities, threshold=threshold)
    return average_loss, metrics


def collect_probabilities(model, loader, device):
    model.eval()
    all_labels = []
    all_probabilities = []

    with torch.no_grad():
        for waveforms, labels in loader:
            logits = model(waveforms.to(device))
            probabilities = torch.sigmoid(logits)
            all_labels.extend(labels.cpu().numpy().tolist())
            all_probabilities.extend(probabilities.cpu().numpy().tolist())

    return np.asarray(all_labels, dtype=int), np.asarray(all_probabilities, dtype=float)


def find_best_threshold(labels, probabilities, max_fnr: float = MAX_TARGET_FNR):
    """Pick the highest threshold that keeps FNR <= max_fnr (minimizing false alarms on real callers)."""
    if len(np.unique(labels)) < 2:
        return THRESHOLD

    fpr, tpr, thresholds = roc_curve(labels, probabilities)
    fnr = 1.0 - tpr

    valid_mask = (fnr <= max_fnr) & np.isfinite(thresholds)
    if np.any(valid_mask):
        # Among thresholds meeting the security recall floor, pick the one with lowest FPR
        valid_indices = np.where(valid_mask)[0]
        best_idx = valid_indices[int(np.argmin(fpr[valid_indices]))]
    else:
        best_idx = int(np.nanargmax(tpr - fpr))

    best_thresh = float(thresholds[best_idx])
    return float(np.clip(best_thresh, 0.05, 0.95))


def train():
    set_seed()
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"\nUsing device: {device}")

    MODEL_DIR.mkdir(parents=True, exist_ok=True)

    items = collect_items(DATASET_DIR)
    train_idx, val_idx, test_idx = split_dataset(items)

    train_dataset = CombinedVoiceDataset(items, augment=True)
    eval_dataset = CombinedVoiceDataset(items, augment=False)

    train_sampler = build_balanced_sampler(items, train_idx)

    train_loader = DataLoader(
        Subset(train_dataset, train_idx),
        batch_size=BATCH_SIZE,
        sampler=train_sampler,
        num_workers=0,
    )
    val_loader = DataLoader(
        Subset(eval_dataset, val_idx),
        batch_size=BATCH_SIZE,
        shuffle=False,
        num_workers=0,
    )
    test_loader = DataLoader(
        Subset(eval_dataset, test_idx),
        batch_size=BATCH_SIZE,
        shuffle=False,
        num_workers=0,
    )

    model = AudioClassifier().to(device)
    pos_weight = torch.tensor([POS_WEIGHT], device=device)
    criterion = nn.BCEWithLogitsLoss(pos_weight=pos_weight)
    optimizer = torch.optim.AdamW(
        model.parameters(),
        lr=LEARNING_RATE,
        weight_decay=WEIGHT_DECAY,
    )

    best_val_auc = -1.0

    for epoch in range(EPOCHS):
        model.train()
        running_loss = 0.0

        for step, (waveforms, labels) in enumerate(train_loader):
            waveforms = waveforms.to(device)
            labels = labels.to(device)

            optimizer.zero_grad()
            logits = model(waveforms)
            loss = criterion(logits, labels)
            loss.backward()
            optimizer.step()

            running_loss += loss.item() * len(labels)
            if step % 25 == 0:
                print(
                    f"  Epoch [{epoch + 1}/{EPOCHS}] Step [{step}/{len(train_loader)}] "
                    f"Loss: {loss.item():.4f}",
                    flush=True,
                )

        train_loss = running_loss / len(train_loader.dataset)
        val_loss, val_metrics = evaluate_model(model, val_loader, criterion, device, threshold=THRESHOLD)
        val_auc = val_metrics["roc_auc"] if val_metrics["roc_auc"] is not None else 0.0

        print(
            f"\nEpoch [{epoch + 1}/{EPOCHS}]"
            f"\nTrain loss: {train_loss:.4f}"
            f"\nVal loss:   {val_loss:.4f}"
            f"\nVal AUC:    {val_auc:.4f}"
            f"\nVal accuracy: {val_metrics['accuracy']:.4f}"
            f"\nVal precision: {val_metrics['precision']:.4f}"
            f"\nVal recall: {val_metrics['recall']:.4f}"
            f"\nVal F1: {val_metrics['f1_score']:.4f}"
            f"\nVal FPR: {val_metrics['false_positive_rate']:.4f}"
        )

        if val_auc > best_val_auc:
            best_val_auc = val_auc
            checkpoint = {
                "model_state_dict": model.state_dict(),
                "sample_rate": SAMPLE_RATE,
                "duration_seconds": DURATION_SECONDS,
                "threshold": THRESHOLD,
                "in_channels": 3,
                "labels": {"0": "REAL", "1": "FAKE"},
            }
            torch.save(checkpoint, MODEL_PATH)
            print(f"Best model saved (Val AUC: {best_val_auc:.4f}).")

    print("\nLoading best model for threshold tuning and final test evaluation...")
    checkpoint = torch.load(MODEL_PATH, map_location=device)
    model.load_state_dict(checkpoint["model_state_dict"])

    val_labels, val_probs = collect_probabilities(model, val_loader, device)
    best_threshold = find_best_threshold(val_labels, val_probs, max_fnr=MAX_TARGET_FNR)
    print(f"Tuned validation threshold (target FNR <= {MAX_TARGET_FNR:.2f}): {best_threshold:.4f}")

    checkpoint["threshold"] = best_threshold
    torch.save(checkpoint, MODEL_PATH)

    test_loss, _ = evaluate_model(model, test_loader, criterion, device, threshold=best_threshold)
    test_labels, test_probs = collect_probabilities(model, test_loader, device)
    test_metrics = calculate_metrics(test_labels, test_probs, threshold=best_threshold)
    test_metrics["test_loss"] = float(test_loss)
    test_metrics["threshold"] = best_threshold

    print("\n========== FINAL TEST RESULTS ==========")
    for name, value in test_metrics.items():
        print(f"{name}: {value}")

    with open(METRICS_PATH, "w", encoding="utf-8") as file:
        json.dump(test_metrics, file, indent=4)

    print(f"\nMetrics saved to: {METRICS_PATH}")

    predictions = (test_probs >= best_threshold).astype(int)
    print("\nClassification report:")
    print(
        classification_report(
            test_labels,
            predictions,
            labels=[0, 1],
            target_names=["REAL", "FAKE"],
            zero_division=0,
        )
    )

    print("\nTraining completed.")
    print(f"Model: {MODEL_PATH}")


def predict_audio(audio_path):
    audio_path = Path(audio_path)
    if not audio_path.exists():
        raise FileNotFoundError(f"Audio file not found: {audio_path}")

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    if not MODEL_PATH.exists():
        raise FileNotFoundError(f"Trained model not found: {MODEL_PATH}. Run training first.")

    checkpoint = torch.load(MODEL_PATH, map_location=device)
    model = AudioClassifier().to(device)
    model.load_state_dict(checkpoint["model_state_dict"])
    model.eval()

    windows = extract_multi_windows(audio_path, num_windows=5).to(device)

    with torch.no_grad():
        logits = model(windows)
        fake_probability = torch.sigmoid(logits).mean().item()

    real_probability = 1.0 - fake_probability
    threshold = float(checkpoint.get("threshold", THRESHOLD))
    prediction = "FAKE / SPOOF" if fake_probability >= threshold else "REAL / BONAFIDE"

    print("\n========== VOICEGUARD PREDICTION ==========")
    print(f"Audio file: {audio_path}")
    print(f"Prediction: {prediction}")
    print(f"Fake probability: {fake_probability * 100:.2f}%")
    print(f"Real probability: {real_probability * 100:.2f}%")
    print(f"Decision threshold: {threshold:.2f}")

    return {
        "filename": str(audio_path),
        "prediction": prediction,
        "fake_probability": round(fake_probability, 6),
        "real_probability": round(real_probability, 6),
        "threshold": threshold,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="VoiceGuard AI audio deepfake detection")
    parser.add_argument("--mode", choices=["train", "predict"], default="train")
    parser.add_argument("--audio", type=str, default=None)
    args = parser.parse_args()

    if args.mode == "train":
        train()
    elif args.mode == "predict":
        if not args.audio:
            parser.error("--audio is required when mode is predict")
        result = predict_audio(args.audio)
        print("\nPrediction JSON:")
        print(json.dumps(result, indent=4))
#working model