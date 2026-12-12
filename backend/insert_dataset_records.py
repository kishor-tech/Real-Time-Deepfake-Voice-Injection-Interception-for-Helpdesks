
import os
from datetime import datetime, timezone
from pathlib import Path

import miniaudio
from dotenv import load_dotenv
from pymongo import MongoClient, UpdateOne


AUDIO_EXTS = {".wav", ".mp3", ".flac", ".m4a", ".ogg"}

# Load backend .env file.
env_path = Path(__file__).resolve().parent / ".env"

if env_path.exists():
    load_dotenv(env_path)
else:
    load_dotenv()


def get_audio_info(file_path: Path):
    """
    Decode an audio file and return:
    sample rate, number of channels, duration in seconds.

    Returns (None, None, None) if the file cannot be decoded.
    """

    try:
        decoded = miniaudio.decode_file(
            str(file_path),
            output_format=miniaudio.SampleFormat.FLOAT32,
        )

        sample_rate = decoded.sample_rate
        channels = decoded.nchannels

        if not sample_rate or not channels:
            raise ValueError("Invalid sample rate or channel count.")

        # FLOAT32 samples use 4 bytes per sample.
        total_samples = len(decoded.samples) // 4

        total_frames = total_samples // channels

        duration_sec = round(
            total_frames / sample_rate,
            3,
        )

        if duration_sec <= 0:
            raise ValueError("Audio duration is zero.")

        return sample_rate, channels, duration_sec

    except Exception as error:
        print(f"\nSkipping unreadable audio file:")
        print(f"File: {file_path}")
        print(f"Reason: {error}")

        return None, None, None


def main():

    mongo_uri = (
        os.getenv("MONGODB_URI")
        or os.getenv("MONGO_URL")
    )

    if not mongo_uri:
        raise RuntimeError(
            "Set MONGODB_URI or MONGO_URL in your "
            "environment or .env before running."
        )

    client = MongoClient(
        mongo_uri,
        serverSelectionTimeoutMS=10000,
    )

    try:
        # Verify MongoDB connection before processing.
        client.admin.command("ping")
        print("MongoDB connected successfully.")

        db = client["voiceguard_db"]
        collection = db["dataset_samples"]

        backend_dir = Path(__file__).resolve().parent
        dataset_root = backend_dir / "dataset"

        operations = []

        processed_count = 0
        skipped_count = 0

        for folder_name, label_str, label_num in [
            ("real", "real", 0),
            ("fake", "fake", 1),
        ]:

            folder = dataset_root / folder_name

            if not folder.exists():
                print(f"Dataset folder not found: {folder}")
                continue

            print(f"\nProcessing {label_str} audio files...")

            for file_path in sorted(folder.rglob("*")):

                if not file_path.is_file():
                    continue

                if file_path.suffix.lower() not in AUDIO_EXTS:
                    continue

                # Read audio information.
                sr, channels, duration_sec = get_audio_info(
                    file_path
                )

                # Skip corrupted or unsupported audio.
                if sr is None:
                    skipped_count += 1
                    continue

                rel_path = file_path.relative_to(
                    backend_dir
                ).as_posix()

                now = datetime.now(timezone.utc)

                doc = {
                    "file_name": file_path.name,
                    "file_path": rel_path,
                    "file_size_bytes": file_path.stat().st_size,
                    "format": file_path.suffix.lower().lstrip("."),
                    "label": label_str,
                    "target": label_num,
                    "source": "custom_dataset",
                    "sample_rate": sr,
                    "channels": channels,
                    "duration_sec": duration_sec,
                    "updated_at": now,
                }

                operations.append(
                    UpdateOne(
                        {"file_path": rel_path},
                        {
                            "$set": doc,
                            "$setOnInsert": {
                                "created_at": now
                            },
                        },
                        upsert=True,
                    )
                )

                processed_count += 1

                print(
                    f"Added: {file_path.name} | "
                    f"{sr} Hz | "
                    f"{channels} channel(s) | "
                    f"{duration_sec} seconds | "
                    f"Label: {label_str}"
                )

        # Insert or update MongoDB records.
        if operations:

            result = collection.bulk_write(
                operations,
                ordered=False,
            )

            print("\n========== DATASET SYNC COMPLETE ==========")

            print(f"Processed audio files: {processed_count}")
            print(f"Skipped audio files: {skipped_count}")

            print(
                f"Upserted records: {result.upserted_count}"
            )

            print(
                f"Modified records: {result.modified_count}"
            )

            print(
                "Collection: voiceguard_db.dataset_samples"
            )

        else:
            print(
                "\nNo readable audio files found under "
                "dataset/real or dataset/fake."
            )

            print(f"Skipped audio files: {skipped_count}")

    finally:
        client.close()
        print("\nMongoDB connection closed.")


if __name__ == "__main__":
    main()
