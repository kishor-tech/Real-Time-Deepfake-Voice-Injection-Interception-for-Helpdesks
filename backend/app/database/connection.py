import os
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv

load_dotenv()

load_dotenv()

MONGO_URL = os.getenv("MONGODB_URI")

if not MONGO_URL:
    raise ValueError("MONGODB_URI is not set in .env")

DATABASE_NAME = "voiceguard_db"

client = AsyncIOMotorClient(MONGO_URL)
db = client[DATABASE_NAME]


def get_call_logs_collection():
    return db["call_logs"]


def get_settings_collection():
    return db["system_settings"]