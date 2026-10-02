import asyncio
import websockets
import json

async def test_audio_stream():
    uri = "ws://127.0.0.1:8000/ws/audio-stream"
    print(f"Connecting to {uri}...")
    
    try:
        async with websockets.connect(uri) as websocket:
            print("Successfully connected to WebSocket endpoint!")
            
            # Simulate 1 second of dummy PCM audio bytes (16000 samples * 2 bytes/sample)
            dummy_pcm_audio = bytes([0] * 32000)
            
            # Send audio bytes to backend
            await websocket.send(dummy_pcm_audio)
            print("Sent audio chunk to server.")
            
            # Receive ML detection result
            response = await websocket.recv()
            data = json.loads(response)
            print("\n--- Model Output ---")
            print(json.dumps(data, indent=2))
            
    except Exception as e:
        print(f"Connection failed: {e}")

if __name__ == "__main__":
    asyncio.run(test_audio_stream())