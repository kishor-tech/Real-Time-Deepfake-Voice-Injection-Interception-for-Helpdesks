
from pathlib import Path
import subprocess
import sys

PROTOCOL = Path(
    "dataset/LA/LA/ASVspoof2019_LA_cm_protocols/"
    "ASVspoof2019.LA.cm.dev.trl.txt"
)

AUDIO_DIR = Path(
    "dataset/LA/LA/ASVspoof2019_LA_dev/flac"
)

LIMIT = 20

samples = {"bonafide": [], "spoof": []}

with open(PROTOCOL, encoding="utf-8") as f:
    for line in f:
        parts = line.split()

        if len(parts) < 5:
            continue

        audio_id = parts[1]
        label = parts[-1].lower()

        if label in samples and len(samples[label]) < LIMIT:
            audio_path = AUDIO_DIR / f"{audio_id}.flac"

            if audio_path.exists():
                samples[label].append(audio_path)

print("Selected samples:")
print("Genuine:", len(samples["bonafide"]))
print("Spoof:", len(samples["spoof"]))

for actual_label, paths in samples.items():
    for audio_path in paths:
        print(f"\nTesting: {audio_path.name}")

        result = subprocess.run(
            [
                sys.executable,
                "train.py",
                "--mode", "predict",
                "--audio", str(audio_path),
            ],
            capture_output=True,
            text=True,
        )

        if result.returncode != 0:
            print("ERROR:", result.stderr)
        else:
            print(result.stdout)
