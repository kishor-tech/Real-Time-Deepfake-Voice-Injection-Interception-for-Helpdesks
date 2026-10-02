import os
import torch
import torch.nn as nn
from torch.utils.data import Dataset, DataLoader
import torchaudio
import torchaudio.transforms as T

# 1. Dataset Loader for ASVspoof 2019 LA
class ASVspoof2019Dataset(Dataset):
    def __init__(self, protocol_file, audio_dir, duration_sec=3, sample_rate=16000):
        self.audio_dir = audio_dir
        self.sample_rate = sample_rate
        self.target_length = duration_sec * sample_rate
        self.data_list = []

        if not os.path.exists(protocol_file):
            raise FileNotFoundError(f"Protocol file not found at: {protocol_file}")

        # Parse protocol file: speaker_id, file_name, system_id, key (bonafide/spoof)
        with open(protocol_file, 'r') as f:
            for line in f:
                parts = line.strip().split()
                if len(parts) >= 5:
                    file_name = parts[1]
                    key = parts[4]  # 'bonafide' or 'spoof'
                    label = 0 if key == 'bonafide' else 1  # 0 = Real, 1 = Deepfake
                    self.data_list.append((file_name, label))

    def __len__(self):
        return len(self.data_list)

    def __getitem__(self, idx):
        file_name, label = self.data_list[idx]
        file_path = os.path.join(self.audio_dir, f"{file_name}.flac")

        try:
            waveform, sr = torchaudio.load(file_path)
            
            # Resample if sample rate doesn't match
            if sr != self.sample_rate:
                resampler = T.Resample(sr, self.sample_rate)
                waveform = resampler(waveform)
                
            # Convert stereo to mono
            if waveform.shape[0] > 1:
                waveform = torch.mean(waveform, dim=0, keepdim=True)

            # Pad or truncate waveform to fixed length
            if waveform.shape[1] < self.target_length:
                padding = self.target_length - waveform.shape[1]
                waveform = torch.nn.functional.pad(waveform, (0, padding))
            else:
                waveform = waveform[:, :self.target_length]

            return waveform.squeeze(0), torch.tensor(label, dtype=torch.float32)

        except Exception as e:
            return torch.zeros(self.target_length), torch.tensor(label, dtype=torch.float32)

# 2. Audio Deepfake Classifier Model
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

# 3. Execution & Training Loop
def train():
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"Using device: {device}")

    # Paths updated to match your exact nested LA\\LA folder structure
    train_proto = os.path.join("dataset", "LA", "LA", "ASVspoof2019_LA_cm_protocols", "ASVspoof2019.LA.cm.train.trn.txt")
    train_audio = os.path.join("dataset", "LA", "LA", "ASVspoof2019_LA_train", "flac")

    dataset = ASVspoof2019Dataset(train_proto, train_audio)
    dataloader = DataLoader(dataset, batch_size=32, shuffle=True, num_workers=2)

    model = AudioClassifier().to(device)
    criterion = nn.BCELoss()
    optimizer = torch.optim.Adam(model.parameters(), lr=0.001)

    print(f"Loaded {len(dataset)} training samples. Starting training...")
    epochs = 3

    for epoch in range(epochs):
        model.train()
        total_loss = 0.0
        for i, (waveforms, labels) in enumerate(dataloader):
            waveforms, labels = waveforms.to(device), labels.to(device)
            
            optimizer.zero_grad()
            outputs = model(waveforms).squeeze()
            loss = criterion(outputs, labels)
            loss.backward()
            optimizer.step()

            total_loss += loss.item()
            if i % 100 == 0:
                print(f"Epoch [{epoch+1}/{epochs}], Step [{i}/{len(dataloader)}], Loss: {loss.item():.4f}")

    # Save trained weights for inference
    os.makedirs("app/ml/saved_models", exist_ok=True)
    save_path = "app/ml/saved_models/voice_model.pt"
    torch.save(model.state_dict(), save_path)
    print(f"Model successfully saved to {save_path}")

if __name__ == "__main__":
    train()