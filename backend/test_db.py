import asyncio
from datetime import datetime, timezone
from app.database.connection import db, client
from app.database.queries import insert_call_log, get_logs, get_metrics

async def test_database_pipeline():
    print("Testing MongoDB Connection...")
    
    try:
       
        await client.admin.command('ping')
        print("Connected to MongoDB successfully!")

       
        test_call_id = f"CALL-TEST-{int(datetime.now().timestamp())}"
        test_doc = {
            "_id": test_call_id,
            "id": test_call_id,
            "caller_id": "+1 (555) 019-9999",
            "agent": "Desk #01 (Test Runner)",
            "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S"),
            "duration": "00:01:15",
            "risk_score": 93.5,
            "status": "Deepfake Blocked",
            "attack_type": "Synthetic Audio Injection",
            "detection_result": {
                "risk_score": 93.5,
                "is_deepfake": True,
                "status": "Deepfake Blocked"
            },
            "anomalies": [
                "Unnatural vocal pitch stability",
                "High neural synthesis score"
            ],
            "created_at": datetime.now(timezone.utc)
        }

        print(f"\nInserting sample document: {test_call_id}...")
        await insert_call_log(test_doc)
        print("Document inserted successfully.")

      
        print("\nQuerying documents...")
        retrieved_logs = await get_logs(search="019-9999", status="ALL")
        print(f"Found {len(retrieved_logs)} document(s) matching search.")

        # 4. Fetch updated metrics
        print("\nFetching metrics...")
        metrics = await get_metrics()
        print("Database Metrics:", metrics)

        print("\nAll database operations verified successfully!")

    except Exception as e:
        print(f"\nDatabase Connection Failed: {e}")
        print("Make sure your MongoDB server is running (e.g., local MongoDB service or mongod).")
    finally:
        client.close()

if __name__ == "__main__":
    asyncio.run(test_database_pipeline())