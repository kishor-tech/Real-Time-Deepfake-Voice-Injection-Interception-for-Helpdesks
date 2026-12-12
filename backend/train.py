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

import argparse
import json
import random
from pathlib import Path

import miniaudio
import numpy as np
import torch
import torch.nn as nn
import torchaudio.transforms as T

from torch.utils.data import Dataset, DataLoader, Subset
from sklearn.model_selection import train_test_split
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    roc_auc_score,
    confusion_matrix,
    classification_report,
    roc_curve,
)




SEED = 42
SAMPLE_RATE = 16000
DURATION_SECONDS = 3
TARGET_LENGTH = SAMPLE_RATE * DURATION_SECONDS

BATCH_SIZE = 32
EPOCHS = 15
LEARNING_RATE = 0.001
WEIGHT_DECAY = 0.0001
THRESHOLD = 0.5

DATASET_DIR = Path("dataset")

MODEL_DIR = Path("app/ml/saved_models")
MODEL_PATH = MODEL_DIR / "voice_model.pt"
METRICS_PATH = MODEL_DIR / "evaluation_metrics.json"

AUDIO_EXTENSIONS = {
    ".wav", ".flac", ".mp3", ".ogg",
    ".m4a", ".aac", ".webm"
}




def set_seed(seed=SEED):
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)

    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)




def decode_audio_fixed(
    file_path: Path,
    random_crop: bool = False,
) -> torch.Tensor:
    """
    Decode audio as mono 16 kHz float32.

    Training:
        Randomly crop long recordings.

    Validation / testing / prediction:
        Use deterministic center cropping.

    All waveforms are padded or cropped to exactly 3 seconds.
    """

    decoded = miniaudio.decode_file(
        str(file_path),
        sample_rate=SAMPLE_RATE,
        nchannels=1,
        output_format=miniaudio.SampleFormat.SIGNED16,
    )

    samples = (
        np.frombuffer(decoded.samples, dtype=np.int16)
        .astype(np.float32) / 32768.0
    )

    if samples.size == 0:
        raise ValueError(f"Empty audio file: {file_path}")

    if len(samples) > TARGET_LENGTH:

        max_start = len(samples) - TARGET_LENGTH

        if random_crop:
            start = np.random.randint(0, max_start + 1)
        else:
            start = max_start // 2

        samples = samples[start:start + TARGET_LENGTH]

    elif len(samples) < TARGET_LENGTH:

        padding = TARGET_LENGTH - len(samples)

        samples = np.pad(
            samples,
            (0, padding),
            mode="constant",
        )

    return torch.from_numpy(samples.copy()).float()



class CombinedVoiceDataset(Dataset):

    def __init__(self, items, augment=False):

        self.items = items
        self.augment = augment

    def __len__(self):
        return len(self.items)

    def __getitem__(self, index):

        audio_path, label = self.items[index]

        waveform = decode_audio_fixed(
            audio_path,
            random_crop=self.augment,
        )

        # Training-only augmentation
        if self.augment:

            gain = random.uniform(0.7, 1.3)
            waveform = waveform * gain

            noise = torch.randn_like(waveform) * 0.003
            waveform = waveform + noise

            waveform = torch.clamp(
                waveform,
                min=-1.0,
                max=1.0,
            )

        return (
            waveform,
            torch.tensor(label, dtype=torch.float32),
        )




def collect_items(dataset_root: Path):

    items = []

   

    real_dir = dataset_root / "real"

    if real_dir.exists():

        for path in real_dir.rglob("*"):

            if path.is_file() and path.suffix.lower() in AUDIO_EXTENSIONS:
                items.append((path, 0))

   

    fake_dir = dataset_root / "fake"

    if fake_dir.exists():

        for path in fake_dir.rglob("*"):

            if path.is_file() and path.suffix.lower() in AUDIO_EXTENSIONS:
                items.append((path, 1))

   

    protocol_path = (
        dataset_root
        / "LA"
        / "LA"
        / "ASVspoof2019_LA_cm_protocols"
        / "ASVspoof2019.LA.cm.dev.trl.txt"
    )

    audio_dir = (
        dataset_root
        / "LA"
        / "LA"
        / "ASVspoof2019_LA_dev"
        / "flac"
    )

    if protocol_path.exists() and audio_dir.exists():

        with open(protocol_path, "r", encoding="utf-8") as file:

            for line in file:

                parts = line.strip().split()

                if len(parts) < 5:
                    continue

                utterance_id = parts[1]
                label_text = parts[-1].lower()

                if label_text == "bonafide":
                    label = 0

                elif label_text == "spoof":
                    label = 1

                else:
                    continue

                audio_path = audio_dir / f"{utterance_id}.flac"

                if audio_path.exists():
                    items.append((audio_path, label))

    

    unique_items = {}
    for path, label in items:
        unique_items[str(path.resolve())] = (path, label)

    items = list(unique_items.values())

    if not items:
        raise RuntimeError(
            "No audio files found. Check DATASET_DIR and folder structure."
        )

    labels = [label for _, label in items]

    print("\nDataset information")
    print("-------------------")
    print(f"Total audio files: {len(items)}")
    print(f"Real files: {labels.count(0)}")
    print(f"Fake files: {labels.count(1)}")

    if len(set(labels)) != 2:
        raise RuntimeError(
            "Both classes are required: real (0) and fake (1)."
        )

    return items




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

        self.conv = nn.Sequential(

            # Block 1
            nn.Conv2d(
                1, 16,
                kernel_size=3,
                stride=1,
                padding=1,
            ),
            nn.BatchNorm2d(16),
            nn.ReLU(),
            nn.MaxPool2d(2, 2),

            # Block 2
            nn.Conv2d(
                16, 32,
                kernel_size=3,
                stride=1,
                padding=1,
            ),
            nn.BatchNorm2d(32),
            nn.ReLU(),
            nn.MaxPool2d(2, 2),

            # Block 3
            nn.Conv2d(
                32, 64,
                kernel_size=3,
                stride=1,
                padding=1,
            ),
            nn.BatchNorm2d(64),
            nn.ReLU(),

            nn.AdaptiveAvgPool2d((1, 1)),
        )

        self.fc = nn.Sequential(
            nn.Flatten(),
            nn.Dropout(0.2),
            nn.Linear(64, 1),
        )

    def forward(self, waveform):

        # Input: [batch, 48000]
        spec = self.spectrogram(waveform)

        # Convert to decibels
        spec = self.to_db(spec)

        # Shape: [batch, 1, 64, time]
        spec = spec.unsqueeze(1)

        # Normalize each recording's spectrogram
        mean = spec.mean(
            dim=(-1, -2),
            keepdim=True,
        )

        std = spec.std(
            dim=(-1, -2),
            keepdim=True,
        ).clamp_min(1e-5)

        spec = (spec - mean) / std

        features = self.conv(spec)

        # Return raw logits, not probabilities
        logits = self.fc(features)

        return logits.squeeze(1)




def split_dataset(items):

    labels = [label for _, label in items]
    indices = np.arange(len(items))

    # 80% development pool, 20% final test set
    train_val_idx, test_idx = train_test_split(
        indices,
        test_size=0.20,
        random_state=SEED,
        stratify=labels,
    )

    train_val_labels = [
        labels[i] for i in train_val_idx
    ]

    # Split remaining 80% into 64% train and 16% validation
    train_idx, val_idx = train_test_split(
        train_val_idx,
        test_size=0.20,
        random_state=SEED,
        stratify=train_val_labels,
    )

    print("\nData split")
    print("----------")
    print(f"Training:   {len(train_idx)}")
    print(f"Validation: {len(val_idx)}")
    print(f"Testing:    {len(test_idx)}")

    return train_idx, val_idx, test_idx




def calculate_metrics(labels, probabilities, threshold=THRESHOLD):

    labels = np.asarray(labels).astype(int)
    probabilities = np.asarray(probabilities)

    predictions = (
        probabilities >= threshold
    ).astype(int)

    tn, fp, fn, tp = confusion_matrix(
        labels,
        predictions,
        labels=[0, 1],
    ).ravel()

    accuracy = accuracy_score(labels, predictions)

    precision = precision_score(
        labels,
        predictions,
        zero_division=0,
    )

    recall = recall_score(
        labels,
        predictions,
        zero_division=0,
    )

    f1 = f1_score(
        labels,
        predictions,
        zero_division=0,
    )

    false_positive_rate = (
        fp / (fp + tn) if (fp + tn) else 0.0
    )

    false_negative_rate = (
        fn / (fn + tp) if (fn + tp) else 0.0
    )

    specificity = (
        tn / (tn + fp) if (tn + fp) else 0.0
    )

    try:
        roc_auc = roc_auc_score(labels, probabilities)
    except ValueError:
        roc_auc = None

    eer = None

    if len(np.unique(labels)) == 2:

        fpr, tpr, _ = roc_curve(labels, probabilities)

        fnr = 1.0 - tpr

        eer_index = np.nanargmin(
            np.abs(fpr - fnr)
        )

        eer = float(
            (fpr[eer_index] + fnr[eer_index]) / 2.0
        )

    return {
        "accuracy": float(accuracy),
        "precision": float(precision),
        "recall": float(recall),
        "f1_score": float(f1),
        "roc_auc": (
            float(roc_auc) if roc_auc is not None else None
        ),
        "eer_approx": eer,
        "specificity": float(specificity),
        "false_positive_rate": float(false_positive_rate),
        "false_negative_rate": float(false_negative_rate),
        "true_negative": int(tn),
        "false_positive": int(fp),
        "false_negative": int(fn),
        "true_positive": int(tp),
    }




def evaluate_model(model, loader, criterion, device):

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

            all_labels.extend(
                labels.cpu().numpy().tolist()
            )

            all_probabilities.extend(
                probabilities.cpu().numpy().tolist()
            )

    average_loss = total_loss / len(loader.dataset)

    metrics = calculate_metrics(
        all_labels,
        all_probabilities,
    )

    return average_loss, metrics




def train():

    set_seed()

    device = torch.device(
        "cuda" if torch.cuda.is_available() else "cpu"
    )

    print(f"\nUsing device: {device}")

    MODEL_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    items = collect_items(DATASET_DIR)

    train_idx, val_idx, test_idx = split_dataset(items)

    # Separate dataset objects ensure augmentation is used
    # only for training.
    train_dataset = CombinedVoiceDataset(
        items,
        augment=True,
    )

    eval_dataset = CombinedVoiceDataset(
        items,
        augment=False,
    )

    train_loader = DataLoader(
        Subset(train_dataset, train_idx),
        batch_size=BATCH_SIZE,
        shuffle=True,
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

    criterion = nn.BCEWithLogitsLoss()

    optimizer = torch.optim.AdamW(
        model.parameters(),
        lr=LEARNING_RATE,
        weight_decay=WEIGHT_DECAY,
    )

    best_val_loss = float("inf")

    

    for epoch in range(EPOCHS):

        model.train()

        running_loss = 0.0

        for waveforms, labels in train_loader:

            waveforms = waveforms.to(device)
            labels = labels.to(device)

            optimizer.zero_grad()

            logits = model(waveforms)

            loss = criterion(logits, labels)

            loss.backward()

            optimizer.step()

            running_loss += loss.item() * len(labels)

        train_loss = (
            running_loss / len(train_loader.dataset)
        )

        val_loss, val_metrics = evaluate_model(
            model,
            val_loader,
            criterion,
            device,
        )

        print(
            f"\nEpoch [{epoch + 1}/{EPOCHS}]"
            f"\nTrain loss: {train_loss:.4f}"
            f"\nVal loss:   {val_loss:.4f}"
            f"\nVal accuracy: {val_metrics['accuracy']:.4f}"
            f"\nVal precision: {val_metrics['precision']:.4f}"
            f"\nVal recall: {val_metrics['recall']:.4f}"
            f"\nVal F1: {val_metrics['f1_score']:.4f}"
        )

        # Save best validation model
        if val_loss < best_val_loss:

            best_val_loss = val_loss

            checkpoint = {
                "model_state_dict": model.state_dict(),
                "sample_rate": SAMPLE_RATE,
                "duration_seconds": DURATION_SECONDS,
                "threshold": THRESHOLD,
                "labels": {
                    "0": "REAL",
                    "1": "FAKE",
                },
            }

            torch.save(
                checkpoint,
                MODEL_PATH,
            )

            print("Best model saved.")

   

    print("\nLoading best model for final test evaluation...")

    checkpoint = torch.load(
        MODEL_PATH,
        map_location=device,
    )

    model.load_state_dict(
        checkpoint["model_state_dict"]
    )

    test_loss, test_metrics = evaluate_model(
        model,
        test_loader,
        criterion,
        device,
    )

    test_metrics["test_loss"] = float(test_loss)
    test_metrics["threshold"] = THRESHOLD

    print("\n========== FINAL TEST RESULTS ==========")

    for name, value in test_metrics.items():
        print(f"{name}: {value}")

    # Save metrics to JSON
    with open(
        METRICS_PATH,
        "w",
        encoding="utf-8",
    ) as file:

        json.dump(
            test_metrics,
            file,
            indent=4,
        )

    print(f"\nMetrics saved to: {METRICS_PATH}")

    # Detailed report
    all_labels = []
    all_probabilities = []

    model.eval()

    with torch.no_grad():

        for waveforms, labels in test_loader:

            logits = model(
                waveforms.to(device)
            )

            probabilities = torch.sigmoid(logits)

            all_labels.extend(
                labels.numpy().tolist()
            )

            all_probabilities.extend(
                probabilities.cpu().numpy().tolist()
            )

    predictions = (
        np.array(all_probabilities) >= THRESHOLD
    ).astype(int)

    print("\nClassification report:")

    print(
        classification_report(
            all_labels,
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
        raise FileNotFoundError(
            f"Audio file not found: {audio_path}"
        )

    device = torch.device(
        "cuda" if torch.cuda.is_available() else "cpu"
    )

    if not MODEL_PATH.exists():
        raise FileNotFoundError(
            f"Trained model not found: {MODEL_PATH}. "
            "Run training first."
        )

    checkpoint = torch.load(
        MODEL_PATH,
        map_location=device,
    )

    model = AudioClassifier().to(device)

    model.load_state_dict(
        checkpoint["model_state_dict"]
    )

    model.eval()

    waveform = decode_audio_fixed(
        audio_path,
        random_crop=False,
    )

    # Shape: [1, 48000]
    waveform = waveform.unsqueeze(0).to(device)

    with torch.no_grad():

        logit = model(waveform)

        fake_probability = torch.sigmoid(logit).item()

    real_probability = 1.0 - fake_probability

    threshold = float(
        checkpoint.get("threshold", THRESHOLD)
    )

    prediction = (
        "FAKE / SPOOF"
        if fake_probability >= threshold
        else "REAL / BONAFIDE"
    )

    print("\n========== VOICEGUARD PREDICTION ==========")

    print(f"Audio file: {audio_path}")
    print(f"Prediction: {prediction}")

    print(
        f"Fake probability: {fake_probability * 100:.2f}%"
    )

    print(
        f"Real probability: {real_probability * 100:.2f}%"
    )

    print(f"Decision threshold: {threshold:.2f}")

    return {
        "filename": str(audio_path),
        "prediction": prediction,
        "fake_probability": round(fake_probability, 6),
        "real_probability": round(real_probability, 6),
        "threshold": threshold,
    }



if __name__ == "__main__":

    parser = argparse.ArgumentParser(
        description="VoiceGuard AI audio deepfake detection"
    )

    parser.add_argument(
        "--mode",
        choices=["train", "predict"],
        default="train",
        help="Choose training or prediction",
    )

    parser.add_argument(
        "--audio",
        type=str,
        default=None,
        help="Audio file path for prediction",
    )

    args = parser.parse_args()

    if args.mode == "train":

        train()

    elif args.mode == "predict":

        if not args.audio:
            parser.error(
                "--audio is required when mode is predict"
            )

        result = predict_audio(args.audio)

        print("\nPrediction JSON:")
        print(json.dumps(result, indent=4))
#working model