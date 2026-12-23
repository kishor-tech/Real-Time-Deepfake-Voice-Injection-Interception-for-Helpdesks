
import asyncio
import sys
import os


PROJECT_ROOT = os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)
sys.path.insert(0, PROJECT_ROOT)

from app.database.connection import client, db
from passlib.context import CryptContext



COLLECTION_NAME = "auth_users"

pwd_context = CryptContext(
    schemes=["bcrypt"],
    deprecated="auto"
)


AGENT_NAME = "Agent1"
AGENT_EMAIL = "agent1@gmail.com"
AGENT_PASSWORD = os.getenv("INITIAL_AGENT_PASSWORD")



async def create_auth_database():

    print("\nVoiceGuard AI - Authentication DB Setup")
    print("---------------------------------------")

    users = db[COLLECTION_NAME]

    # Create unique email index
    await users.create_index(
        "email",
        unique=True,
        name="unique_email_index"
    )

    print("[OK] Authentication collection initialized")
    print("[OK] Unique email index created")

    if not AGENT_PASSWORD:
        raise ValueError(
            "Set INITIAL_AGENT_PASSWORD in your environment."
        )

    if len(AGENT_PASSWORD.encode("utf-8")) > 72:
        raise ValueError("Password must not exceed 72 UTF-8 bytes.")

    # Check existing agent
    existing_agent = await users.find_one({
        "email": AGENT_EMAIL
    })

    if existing_agent:
        print("[INFO] Agent account already exists.")
        return

    # Create agent
    agent = {
        "name": AGENT_NAME,
        "email": AGENT_EMAIL,
        "password": pwd_context.hash(AGENT_PASSWORD),
        "role": "agent",
        "is_active": True
    }

    await users.insert_one(agent)

    print("[SUCCESS] Initial Agent account created!")
    print(f"Agent: {AGENT_NAME}")
    print(f"Email: {AGENT_EMAIL}")
    print("Password: Securely hashed")



async def main():

    try:
        await create_auth_database()

    except Exception as error:
        print(f"[ERROR] Database initialization failed: {error}")

    finally:
        client.close()


if __name__ == "__main__":
    asyncio.run(main())
