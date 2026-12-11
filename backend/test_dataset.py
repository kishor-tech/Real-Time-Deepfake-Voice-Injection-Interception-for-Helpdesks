
from pathlib import Path
import subprocess
import sys
import json
import re

import matplotlib.pyplot as plt
from sklearn.metrics import (
    confusion_matrix,
    ConfusionMatrixDisplay,
    classification_report,
    accuracy_score
)

PROTOCOL = Path(
    "dataset/LA/LA/ASVspoof2019_LA_cm_protocols/"
    "ASVspoof2019.LA.cm.dev.trl.txt"
)

AUDIO_DIR = Path(
    "dataset/LA/LA/ASVspoof2019_LA_dev/flac"
)

LIMIT = 20

# 0 = REAL, 1 = FAKE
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

y_true = []
y_pred = []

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
            continue

        # Extract JSON from prediction output
        match = re.search(
            r"Prediction JSON:\s*(\{.*?\})",
            result.stdout,
            re.DOTALL
        )

        if not match:
            print("Could not extract prediction JSON")
            print(result.stdout)
            continue

        try:
            prediction_data = json.loads(match.group(1))

            predicted_label = (
                1 if prediction_data["prediction"] == "FAKE / SPOOF"
                else 0
            )

            actual_numeric = 1 if actual_label == "spoof" else 0

            y_true.append(actual_numeric)
            y_pred.append(predicted_label)

            print("Actual:", actual_label.upper())
            print("Predicted:", prediction_data["prediction"])
            print("Real probability:", f'{prediction_data["real_probability"] * 100:.2f}%')
            print(
                "Fake probability:",
                f'{prediction_data["fake_probability"] * 100:.2f}%'
            )

        except (json.JSONDecodeError, KeyError) as e:
            print("Prediction parsing error:", e)

# Evaluation
if not y_true:
    raise RuntimeError("No valid predictions were collected.")

cm = confusion_matrix(y_true, y_pred, labels=[0, 1])

print("\n========== EVALUATION RESULTS ==========")
print("Total evaluated:", len(y_true))
print(f"Accuracy: {accuracy_score(y_true, y_pred) * 100:.2f}%")

print("\nClassification Report:")
print(
    classification_report(
        y_true,
        y_pred,
        labels=[0, 1],
        target_names=["REAL", "FAKE"],
        zero_division=0
    )
)

print("Confusion Matrix:")
print(cm)

# Plot confusion matrix
disp = ConfusionMatrixDisplay(
    confusion_matrix=cm,
    display_labels=["REAL", "FAKE"]
)

disp.plot(cmap="Blues", values_format="d")
plt.title("VoiceGuard AI - Confusion Matrix")
plt.xlabel("Predicted Label")
plt.ylabel("Actual Label")
plt.tight_layout()

# Save result
output_path = Path("confusion_matrix.png")
plt.savefig(output_path, dpi=300, bbox_inches="tight")

print(f"\nConfusion matrix saved to: {output_path}")

plt.show()
