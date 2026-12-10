from pathlib import Path

import miniaudio
import numpy as np
import torch
import torch.nn as nn
import torchaudio.transforms as T
from torch.utils.data import DataLoader, Dataset, Subset, random_split

AUDIO_EXTS = {".flac", ".wav", ".mp3", ".m4a", ".ogg"}


def decode_audio_fixed(file_path: Path, sample_rate: int = 16000, target_length: int = 48000) -> torch.Tensor:
    decoded = miniaudio.decode_file(
        str(file_path),
        sample_rate=sample_rate,
        nchannels=1,
        output_format=miniaudio.SampleFormat.SIGNED16,
    )
    samples = np.frombuffer(decoded.samples, dtype=np.int16).astype(np.float32) / 32768.0
    if samples.size == 0:
        raise ValueError(f"Empty audio in {file_path}")

    if len(samples) > target_length:
        start = np.random.randint(0, len(samples) - target_length + 1)
        samples = samples[start : start + target_length]
    elif len(samples) < target_length:
        samples = np.pad(samples, (0, target_length - len(samples)))

    return torch.from_numpy(samples)


class CombinedVoiceDataset(Dataset):
    def __init__(self, items, duration_sec: int = 3, sample_rate: int = 16000, augment: bool = False):
        # items: list of (Path, label_float) where 0.0 = bonafide/real, 1.0 = spoof/fake
        self.items = items
        self.sample_rate = sample_rate
        self.target_length = duration_sec * sample_rate
        self.augment = augment

    def __len__(self):
        return len(self.items)

    def __getitem__(self, idx):
        file_path, label = self.items[idx]
        waveform = decode_audio_fixed(file_path, self.sample_rate, self.target_length)

        if self.augment:
            gain = float(np.random.uniform(0.7, 1.3))
            noise = torch.randn_like(waveform) * 0.003
            waveform = torch.clamp(waveform * gain + noise, -1.0, 1.0)

        return waveform, torch.tensor([label], dtype=torch.float32)


def collect_items(dataset_root: Path):
    items = []

    # 1. ASVspoof 2019 LA dev split
    dev_proto = dataset_root / "LA" / "LA" / "ASVspoof2019_LA_cm_protocols" / "ASVspoof2019.LA.cm.dev.trl.txt"
    dev_flac = dataset_root / "LA" / "LA" / "ASVspoof2019_LA_dev" / "flac"
    if dev_proto.exists() and dev_flac.exists():
        for line in dev_proto.read_text(encoding="utf-8").splitlines():
            parts = line.strip().split()
            if len(parts) >= 5:
                utt_id, key = parts[1], parts[4]
                flac_path = dev_flac / f"{utt_id}.flac"
                if key in ("bonafide", "spoof") and flac_path.exists():
                    items.append((flac_path, 1.0 if key == "spoof" else 0.0))

    # 2. Custom dataset/real (0.0) and dataset/fake (1.0)
    for folder_name, label in [("real", 0.0), ("fake", 1.0)]:
        folder = dataset_root / folder_name
        if folder.exists():
            for p in folder.rglob("*"):
                if p.is_file() and p.suffix.lower() in AUDIO_EXTS:
                    items.append((p, label))

    return items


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


def evaluate(model: nn.Module, loader: DataLoader, criterion: nn.Module, device: torch.device):
    model.eval()
    total_loss = 0.0
    correct = 0
    total = 0
    with torch.no_grad():
        for waveforms, labels in loader:
            waveforms, labels = waveforms.to(device), labels.to(device)
            outputs = model(waveforms)
            loss = criterion(outputs, labels)
            total_loss += loss.item() * len(labels)
            preds = (outputs >= 0.5).float()
            correct += (preds == labels).sum().item()
            total += len(labels)
    return total_loss / max(total, 1), (correct / max(total, 1)) * 100.0


def train():
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"Using device: {device}")

    dataset_root = Path("dataset")
    all_items = collect_items(dataset_root)
    if not all_items:
        raise FileNotFoundError(
            "No audio samples found under dataset/LA/LA/ASVspoof2019_LA_dev, dataset/real, or dataset/fake."
        )

    base_ds = CombinedVoiceDataset(all_items, augment=False)
    train_size = int(0.8 * len(base_ds))
    val_size = len(base_ds) - train_size
    train_split, val_split = random_split(range(len(base_ds)), [train_size, val_size])

    aug_ds = CombinedVoiceDataset(all_items, augment=True)
    train_subset = Subset(aug_ds, train_split.indices)
    val_subset = Subset(base_ds, val_split.indices)

    train_loader = DataLoader(train_subset, batch_size=32, shuffle=True, num_workers=0)
    dev_loader = DataLoader(val_subset, batch_size=32, shuffle=False, num_workers=0)

    model = AudioClassifier(sample_rate=16000).to(device)
    criterion = nn.BCELoss()
    optimizer = torch.optim.AdamW(model.parameters(), lr=1e-3, weight_decay=1e-4)

    print(f"Total samples: {len(all_items)} | Train: {len(train_subset)} | Val: {len(val_subset)}")
    epochs = 6
    best_val_loss = float("inf")

    save_dir = Path("app/ml/saved_models")
    save_dir.mkdir(parents=True, exist_ok=True)
    save_path = save_dir / "voice_model.pt"

    for epoch in range(epochs):
        model.train()
        running_loss = 0.0
        for i, (waveforms, labels) in enumerate(train_loader):
            waveforms, labels = waveforms.to(device), labels.to(device)

            optimizer.zero_grad()
            outputs = model(waveforms)
            loss = criterion(outputs, labels)
            loss.backward()
            optimizer.step()

            running_loss += loss.item()
            if i % 100 == 0:
                print(f"Epoch [{epoch + 1}/{epochs}], Step [{i}/{len(train_loader)}], Loss: {loss.item():.4f}")

        val_loss, val_acc = evaluate(model, dev_loader, criterion, device)
        print(
            f"Epoch [{epoch + 1}/{epochs}] Summary -> "
            f"avg_train_loss: {running_loss / max(len(train_loader), 1):.4f} | "
            f"val_loss: {val_loss:.4f} | val_acc: {val_acc:.2f}%"
        )

        if val_loss < best_val_loss:
            best_val_loss = val_loss
            torch.save(model.state_dict(), save_path)
            print(f"  -> Saved improved weights to {save_path}")


if __name__ == "__main__":
    train()
