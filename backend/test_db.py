import asyncio
from datetime import datetime, timezone
from app.database.connection import client, db
from app.database.queries import insert_call_log, get_logs, get_metrics

async def main():
    print("Connecting to MongoDB Atlas...")
    try:
        # Ping the Atlas cluster
        await client.admin.command('ping')
        print("Connected to MongoDB Atlas successfully!")

        # Insert a sample log
        sample_id = f"CALL-ATLAS-{int(datetime.now().timestamp())}"
        await insert_call_log({
            "_id": sample_id,
            "id": sample_id,
            "caller_id": "+1 (555) 900-1122",
            "agent": "Desk #04 (Cloud Agent)",
            "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S"),
            "duration": "00:03:10",
            "risk_score": 96.4,
            "status": "Deepfake Blocked",
            "anomalies": ["Synthetic Mel-frequency peak", "Zero vocal tremor"],
            "created_at": datetime.now(timezone.utc)
        })
        print(f"Document inserted into Atlas: {sample_id}")

        # Query metrics
        metrics = await get_metrics()
        print("Live Atlas Metrics:", metrics)

    except Exception as e:
        print(f"Atlas Connection Error: {e}")
    finally:
        client.close()

if __name__ == "__main__":
    asyncio.run(main())