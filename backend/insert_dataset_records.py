import os
from datetime import datetime, timezone
from pathlib import Path

import miniaudio
from pymongo import MongoClient, UpdateOne

from pathlib import Path
from dotenv import load_dotenv

AUDIO_EXTS = {".wav", ".mp3", ".flac", ".m4a", ".ogg"}

env_path = Path(__file__).resolve().parent / ".env"
if env_path.exists():
    load_dotenv(env_path)
else:
    load_dotenv()

def get_audio_info(file_path: Path):
    info = miniaudio.get_file_info(str(file_path))
    sr = getattr(info, "sample_rate", 16000) or 16000
    channels = getattr(info, "nchannels", 1) or 1
    duration_frames = getattr(info, "duration", 0)
    # miniaudio get_file_info duration is often in seconds or frames depending on format
    duration_sec = round(float(duration_frames), 3) if duration_frames else 0.0
    return sr, channels, duration_sec


def main():
    mongo_uri = os.getenv("MONGODB_URI") or os.getenv("MONGO_URL")
    if not mongo_uri:
        raise RuntimeError("Set MONGODB_URI or MONGO_URL in your environment or .env before running.")

    client = MongoClient(mongo_uri)
    db = client["voiceguard_db"]
    collection = db["dataset_samples"]

    backend_dir = Path(__file__).resolve().parent
    dataset_root = backend_dir / "dataset"

    operations = []
    for folder_name, label_str, label_num in [
        ("real", "real", 0),
        ("fake", "fake", 1),
    ]:
        folder = dataset_root / folder_name
        if not folder.exists():
            continue

        for file_path in sorted(folder.rglob("*")):
            if not (file_path.is_file() and file_path.suffix.lower() in AUDIO_EXTS):
                continue

            rel_path = file_path.relative_to(backend_dir).as_posix()
            sr, channels, duration_sec = get_audio_info(file_path)

            doc = {
                "file_name": file_path.name,
                "file_path": rel_path,
                "file_size_bytes": file_path.stat().st_size,
                "format": file_path.suffix.lower().lstrip("."),
                "label": label_str,          # "real" or "fake"
                "target": label_num,         # 0 = real/bonafide, 1 = fake/spoof
                "source": "custom_dataset",
                "sample_rate": sr,
                "channels": channels,
                "duration_sec": duration_sec,
                "updated_at": datetime.now(timezone.utc),
            }

            operations.append(
                UpdateOne(
                    {"file_path": rel_path},
                    {
                        "$set": doc,
                        "$setOnInsert": {"created_at": datetime.now(timezone.utc)},
                    },
                    upsert=True,
                )
            )

    if operations:
        result = collection.bulk_write(operations, ordered=False)
        print(
            f"Synced {len(operations)} files to voiceguard_db.dataset_samples | "
            f"upserted={result.upserted_count}, modified={result.modified_count}"
        )
    else:
        print("No new audio files found under dataset/real or dataset/fake.")


if __name__ == "__main__":
    main()
