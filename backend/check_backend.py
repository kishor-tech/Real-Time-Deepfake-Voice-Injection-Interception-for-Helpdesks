import asyncio
import json
import httpx
import websockets

BASE_URL = "http://127.0.0.1:8000"
WS_URL = "ws://127.0.0.1:8000/ws/audio-stream"

async def check_all():
    print("=" * 55)
    print("🚀 STARTING VOICEGUARD AI BACKEND HEALTH CHECK")
    print("=" * 55)

    async with httpx.AsyncClient(base_url=BASE_URL, timeout=10.0) as client:
        # 1. Health check
        try:
            res = await client.get("/")
            assert res.status_code == 200
            print(" [PASS] 1. Root / Health Endpoint: Online")
        except Exception as e:
            print(f" [FAIL] 1. Root Endpoint: {e}")

      
        try:
            res = await client.get("/api/call-logs")
            assert res.status_code == 200
            print(f" [PASS] 2. Call Logs API: Responded (Total records: {len(res.json())})")
        except Exception as e:
            print(f" [FAIL] 2. Call Logs API: {e}")

      
        try:
            res = await client.get("/api/call-logs/metrics")
            assert res.status_code == 200
            metrics = res.json()
            print(f" [PASS] 3. Call Metrics API: Scanned: {metrics.get('total_calls', 0)}, Deepfakes: {metrics.get('deepfakes_blocked', 0)}")
        except Exception as e:
            print(f"❌\ [FAIL] 3. Call Metrics API: {e}")

      
        try:
            res = await client.get("/api/settings")
            assert res.status_code == 200
            settings_data = res.json()
            print(f" [PASS] 4. Settings API: Sensitivity @ {settings_data.get('sensitivity_threshold')}%")
        except Exception as e:
            print(f" [FAIL] 4. Settings API: {e}")

       
        try:
            # Generate a 1-second dummy PCM audio payload (16000 samples * 2 bytes)
            dummy_wav_bytes = b"\x00" * 32000
            files = {"file": ("test_sample.wav", dummy_wav_bytes, "audio/wav")}
            res = await client.post("/api/audio/analyze", files=files)
            assert res.status_code == 200
            result = res.json()
            print(f" [PASS] 5. Audio Upload API: Risk Score: {result.get('risk_score')}%, Status: {result.get('status')}")
        except Exception as e:
            print(f" [FAIL] 5. Audio Upload API: {e}")

    
    try:
        async with websockets.connect(WS_URL) as ws:
            dummy_pcm = b"\x00" * 32000
            await ws.send(dummy_pcm)
            response = await asyncio.wait_for(ws.recv(), timeout=5.0)
            ws_data = json.loads(response)
            print(f" [PASS] 6. WebSocket Live Stream: Inferred Risk: {ws_data.get('risk_score')}%, Status: {ws_data.get('status')}")
    except Exception as e:
        print(f" [FAIL] 6. WebSocket Live Stream: {e}")

    print("=" * 55)
    print("BACKEND VERIFICATION COMPLETE")
    print("=" * 55)

if __name__ == "__main__":
    asyncio.run(check_all())