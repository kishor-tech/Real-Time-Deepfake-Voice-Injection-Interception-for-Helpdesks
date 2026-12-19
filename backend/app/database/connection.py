
import os
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

MONGO_URL = os.getenv("MONGODB_URI")

if not MONGO_URL:
    raise ValueError("MONGODB_URI is not set in .env")

# Connect to the Atlas cluster
client = AsyncIOMotorClient(
    MONGO_URL,
    serverSelectionTimeoutMS=15000
)

# ------------------------------------------
# Database 1: VoiceGuard application data
# ------------------------------------------
DATABASE_NAME = "voiceguard_db"
db = client[DATABASE_NAME]

# Existing collection functions (preserved)
def get_call_logs_collection():
    return db["call_logs"]


def get_settings_collection():
    return db["system_settings"]


def get_voice_dataset_collection():
    return db["voice_dataset"]


# ------------------------------------------
# Database 2: MongoDB sample data
# ------------------------------------------
SAMPLE_DATABASE_NAME = "sample_mflix"
sample_db = client[SAMPLE_DATABASE_NAME]


def get_theaters_collection():
    return sample_db["theaters"]


def get_movies_collection():
    return sample_db["movies"]


def get_users_collection():
    return sample_db["users"]


def get_comments_collection():
    return sample_db["comments"]


def get_sessions_collection():
    return sample_db["sessions"]


def get_embedded_movies_collection():
    return sample_db["embedded_movies"]

def get_auth_users_collection():
    return db["auth_users"]