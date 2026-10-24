
import os
from pathlib import Path

from dotenv import load_dotenv
from pymongo import MongoClient, UpdateOne
from pymongo.errors import PyMongoError

# --------------------------------------------------
# Configuration
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent
DATASET_DIR = BASE_DIR / "dataset"

# Load environment variables from backend/.env
load_dotenv(BASE_DIR / ".env")

MONGODB_URI = os.getenv("MONGODB_URI")
DATABASE_NAME = os.getenv("DATABASE_NAME", "voiceguard_db")
COLLECTION_NAME = "voice_dataset"

BATCH_SIZE = 500

# File extensions to include. Add more if required.
SUPPORTED_EXTENSIONS = {
    ".wav",
    ".mp3",
    ".flac",
    ".ogg",
    ".m4a",
    ".aac",
    ".webm",
    ".mp4",
}


# --------------------------------------------------
# Dataset helpers
# --------------------------------------------------

def get_label(relative_path: Path) -> str:
    """
    Infer a label from folder names.

    Examples:
        fake/audio.wav -> fake
        real/audio.wav -> real
        LA/audio.wav   -> unlabeled

    LA is not automatically treated as real or fake.
    """
    parts = [part.lower() for part in relative_path.parts]

    if "fake" in parts:
        return "fake"

    if "real" in parts:
        return "real"

    return "unlabeled"


def create_document(file_path: Path) -> dict:
    """Create metadata for one dataset file."""

    relative_path = file_path.relative_to(DATASET_DIR)
    stat = file_path.stat()

    return {
        "relative_path": relative_path.as_posix(),
        "filename": file_path.name,
        "extension": file_path.suffix.lower(),
        "size_bytes": stat.st_size,
        "label": get_label(relative_path),
        "dataset": "VoiceGuard AI",
    }


# --------------------------------------------------
# MongoDB import
# --------------------------------------------------

def main():
    if not MONGODB_URI:
        raise ValueError(
            "MONGODB_URI is missing or empty in backend/.env"
        )

    if not DATASET_DIR.is_dir():
        raise FileNotFoundError(
            f"Dataset directory not found: {DATASET_DIR}"
        )

    client = None

    try:
        print("Connecting to MongoDB Atlas...")

        client = MongoClient(
            MONGODB_URI,
            serverSelectionTimeoutMS=15000,
            connectTimeoutMS=15000,
        )

        # Verify connection before importing anything.
        client.admin.command("ping")
        print("MongoDB Atlas connection successful!")

        db = client[DATABASE_NAME]
        collection = db[COLLECTION_NAME]

        # Prevent duplicate documents for the same relative path.
        collection.create_index(
            "relative_path",
            unique=True,
        )

        operations = []
        scanned = 0
        skipped = 0
        inserted_or_updated = 0

        for file_path in DATASET_DIR.rglob("*"):
            if not file_path.is_file():
                continue

            # Ignore unsupported formats and files such as .DS_Store.
            if file_path.suffix.lower() not in SUPPORTED_EXTENSIONS:
                skipped += 1
                continue

            try:
                document = create_document(file_path)

                operations.append(
                    UpdateOne(
                        {"relative_path": document["relative_path"]},
                        {"$set": document},
                        upsert=True,
                    )
                )

                scanned += 1

            except OSError as exc:
                print(f"Skipping unreadable file {file_path}: {exc}")
                skipped += 1
                continue

            if len(operations) >= BATCH_SIZE:
                result = collection.bulk_write(
                    operations,
                    ordered=False,
                )

                inserted_or_updated += (
                    result.upserted_count + result.modified_count
                )

                print(
                    f"Processed {scanned} supported files..."
                )

                operations.clear()

        # Process the remaining documents.
        if operations:
            result = collection.bulk_write(
                operations,
                ordered=False,
            )

            inserted_or_updated += (
                result.upserted_count + result.modified_count
            )

        print("\n========== IMPORT SUMMARY ==========")
        print(f"Database: {DATABASE_NAME}")
        print(f"Collection: {COLLECTION_NAME}")
        print(f"Supported files scanned: {scanned}")
        print(f"New or updated documents: {inserted_or_updated}")
        print(f"Skipped files: {skipped}")
        print(
            "Total documents in collection:",
            collection.count_documents({}),
        )
        print("Import completed successfully.")

    except PyMongoError as exc:
        print("\nMongoDB operation failed.")
        print(f"Error: {exc}")
        print(
            "Check your Atlas IP access list, connection URI, "
            "credentials, and network/TLS connectivity."
        )

    finally:
        if client is not None:
            client.close()


if __name__ == "__main__":
    main()
