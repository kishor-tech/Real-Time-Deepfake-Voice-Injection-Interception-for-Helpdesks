
import asyncio
from getpass import getpass

from passlib.context import CryptContext

from app.database.connection import client, db


# ---------------------------------------
# Configuration
# ---------------------------------------

COLLECTION_NAME = "auth_users"

pwd_context = CryptContext(
    schemes=["bcrypt"],
    deprecated="auto"
)


# ---------------------------------------
# Database Initialization
# ---------------------------------------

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

    # -----------------------------------
    # Create Initial Agent
    # -----------------------------------

    print("\nCreate Initial Agent Account")

    name = input("Agent name: ").strip()
    email = input("Agent email: ").strip().lower()
    password = getpass("Agent password: ")
    confirm_password = getpass("Confirm password: ")

    if not name or not email or not password:
        print("[ERROR] All fields are required.")
        return

    if password != confirm_password:
        print("[ERROR] Passwords do not match.")
        return

    if len(password) < 8 or len(password) > 72:
        print("[ERROR] Password must contain 8-72 characters.")
        return

    existing_agent = await users.find_one({
        "email": email
    })

    if existing_agent:
        print("[INFO] An account with this email already exists.")
        print("[INFO] No existing account was modified.")
        return

    agent = {
        "name": name,
        "email": email,
        "password": pwd_context.hash(password),
        "role": "agent",
        "is_active": True
    }

    result = await users.insert_one(agent)

    print("\n[SUCCESS] Agent account created!")
    print(f"Agent ID: {result.inserted_id}")
    print(f"Agent Email: {email}")
    print("Role: agent")
    print("Password: securely hashed")


# ---------------------------------------
# Main
# ---------------------------------------

if __name__ == "__main__":

    try:
        asyncio.run(create_auth_database())

    except Exception as error:
        print(f"\n[ERROR] Database initialization failed: {error}")

    finally:
        client.close()
