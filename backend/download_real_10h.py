from pathlib import Path
import io
import re
import sys

import soundfile as sf
from datasets import load_dataset, Audio


# ==========================================
# CONFIGURATION
# ==========================================

OUTPUT_DIR = (
    Path(__file__).parent
    / "dataset"
    / "real"
    / "librispeech"
)

TARGET_NEW_HOURS = 10
TARGET_NEW_SECONDS = TARGET_NEW_HOURS * 60 * 60

DATASET_NAME = "openslr/librispeech_asr"
DATASET_CONFIG = "all"
DATASET_SPLIT = "train.clean.100"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# ==========================================
# DOWNLOAD COUNTERS
# ==========================================

new_seconds = 0.0
saved_files = 0
skipped_files = 0
failed_files = 0


# ==========================================
# LOAD DATASET WITHOUT TORCHCODEC
# ==========================================

print("=" * 55)
print("VOICEGUARD AI - LIBRISPEECH REAL AUDIO DOWNLOADER")
print("=" * 55)

print("\nLoading LibriSpeech dataset...")

try:
    dataset = load_dataset(
        DATASET_NAME,
        DATASET_CONFIG,
        split=DATASET_SPLIT,
        streaming=True
    )

    # Prevent automatic audio decoding through TorchCodec
    dataset = dataset.cast_column(
        "audio",
        Audio(decode=False)
    )

except Exception as e:
    print("\nDataset loading failed:")
    print(e)
    sys.exit(1)


# ==========================================
# DOWNLOAD NEW RECORDINGS
# ==========================================

print("\nStarting download...")
print(f"Target: {TARGET_NEW_HOURS} new hours")
print(f"Output: {OUTPUT_DIR}\n")

for item in dataset:

    record_id = str(item["id"])

    safe_id = re.sub(
        r"[^a-zA-Z0-9_-]",
        "_",
        record_id
    )

    output_path = OUTPUT_DIR / f"{safe_id}.wav"

    # Skip recordings already downloaded
    if output_path.exists():
        skipped_files += 1
        continue

    try:
        audio = item["audio"]

        # Read original audio bytes without TorchCodec
        if audio.get("bytes") is not None:

            samples, sample_rate = sf.read(
                io.BytesIO(audio["bytes"]),
                dtype="float32"
            )

        elif audio.get("path") is not None:

            samples, sample_rate = sf.read(
                audio["path"],
                dtype="float32"
            )

        else:
            print(f"Skipping: no audio data for {record_id}")
            failed_files += 1
            continue

        # LibriSpeech is expected to be 16 kHz
        if sample_rate != 16000:
            print(
                f"Skipping {record_id}: "
                f"unexpected sample rate {sample_rate}"
            )
            failed_files += 1
            continue

        # Save complete recording
        sf.write(
            str(output_path),
            samples,
            sample_rate,
            subtype="PCM_16"
        )

        duration = len(samples) / sample_rate

        new_seconds += duration
        saved_files += 1

        print(
            f"Saved: {record_id} | "
            f"{duration:.1f} sec | "
            f"New total: {new_seconds / 3600:.2f} hours"
        )

        # Stop after approximately 10 NEW hours
        if new_seconds >= TARGET_NEW_SECONDS:
            break

    except Exception as e:
        failed_files += 1
        print(f"Failed: {record_id} | {e}")


# ==========================================
# FINAL REPORT
# ==========================================

print("\n" + "=" * 55)
print("DOWNLOAD SUMMARY")
print("=" * 55)

print(f"New recordings saved: {saved_files}")
print(f"Existing recordings skipped: {skipped_files}")
print(f"Failed recordings: {failed_files}")
print(f"New audio downloaded: {new_seconds / 3600:.2f} hours")

print(f"\nSaved location:\n{OUTPUT_DIR}")

if new_seconds >= TARGET_NEW_SECONDS:
    print("\nSUCCESS: Approximately 10 new hours downloaded.")

elif saved_files == 0:
    print("\nNo new recordings were downloaded.")
    print("The selected dataset split may be exhausted.")

else:
    print("\nWARNING: Dataset ended before reaching 10 new hours.")

print("=" * 55)
