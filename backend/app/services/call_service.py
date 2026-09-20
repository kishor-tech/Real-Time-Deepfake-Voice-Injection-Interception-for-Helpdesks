from typing import List, Optional

# Mock database records
MOCK_CALL_LOGS = [
    {
        "id": "CALL-2026-8901",
        "caller_id": "+1 (555) 019-2834",
        "timestamp": "2026-09-04 14:32:10",
        "duration": "00:02:14",
        "agent": "Desk #04 (Alex M.)",
        "risk_score": 94.2,
        "status": "Deepfake Blocked",
        "attack_type": "AI Voice Clone (TTS)",
        "anomalies": ["Unnatural vocal pitch stability", "Digital software routing signature"]
    },
    {
        "id": "CALL-2026-8902",
        "caller_id": "+1 (555) 234-5678",
        "timestamp": "2026-09-04 14:15:22",
        "duration": "00:05:40",
        "agent": "Desk #02 (Sarah K.)",
        "risk_score": 3.1,
        "status": "Verified Human",
        "attack_type": "None",
        "anomalies": []
    },
    {
        "id": "CALL-2026-8903",
        "caller_id": "+1 (555) 987-6543",
        "timestamp": "2026-09-04 13:50:04",
        "duration": "00:01:05",
        "agent": "Desk #01 (John D.)",
        "risk_score": 68.5,
        "status": "Suspicious",
        "attack_type": "Voice Conversion (RVC)",
        "anomalies": ["Moderate pitch frequency jitter"]
    }
]

def fetch_call_logs(search: str = "", status: str = "ALL") -> List[dict]:
    results = []
    for log in MOCK_CALL_LOGS:
        matches_search = (
            search.lower() in log["caller_id"].lower() or 
            search.lower() in log["id"].lower()
        )
        
        if not matches_search:
            continue
            
        if status == "ALL":
            results.append(log)
        elif status == "DEEPFAKE" and log["status"] == "Deepfake Blocked":
            results.append(log)
        elif status == "VERIFIED" and log["status"] == "Verified Human":
            results.append(log)
        elif status == "SUSPICIOUS" and log["status"] == "Suspicious":
            results.append(log)
            
    return results

def fetch_metrics() -> dict:
    return {
        "total_calls": len(MOCK_CALL_LOGS),
        "deepfakes_blocked": sum(1 for l in MOCK_CALL_LOGS if l["status"] == "Deepfake Blocked"),
        "verified_human": sum(1 for l in MOCK_CALL_LOGS if l["status"] == "Verified Human"),
        "suspicious": sum(1 for l in MOCK_CALL_LOGS if l["status"] == "Suspicious")
    }

def fetch_call_by_id(call_id: str) -> Optional[dict]:
    return next((log for log in MOCK_CALL_LOGS if log["id"] == call_id), None)