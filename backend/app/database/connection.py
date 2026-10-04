import os
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv

load_dotenv()

MONGO_URL = os.getenv("MONGO_URL", "mongodb://localhost:27017")
DATABASE_NAME = os.getenv("DATABASE_NAME", "voiceguard_db")

client = AsyncIOMotorClient(MONGO_URL)
db = client[DATABASE_NAME]

def get_call_logs_collection():
    return db["call_logs"]

def get_settings_collection():
    return db["system_settings"]