"""
Simple WebSocket test script to verify WebSocket connectivity.
"""

import asyncio
import websockets
import json

async def test_websocket():
    """Test WebSocket connection to the backend."""
    uri = "ws://localhost:8000/ws"
    
    try:
        print(f"Connecting to {uri}...")
        async with websockets.connect(uri) as websocket:
            print("✓ WebSocket connected successfully!")
            
            # Wait for connection acknowledgment
            message = await websocket.recv()
            data = json.loads(message)
            print(f"✓ Received acknowledgment: {data}")
            
            # Send a ping message
            ping_message = json.dumps({"type": "ping"})
            await websocket.send(ping_message)
            print("✓ Sent ping message")
            
            # Wait for pong response
            response = await websocket.recv()
            pong_data = json.loads(response)
            print(f"✓ Received pong: {pong_data}")
            
            print("\n✅ WebSocket connection test PASSED!")
            
    except Exception as e:
        print(f"\n❌ WebSocket connection test FAILED: {e}")
        return False
    
    return True

if __name__ == "__main__":
    asyncio.run(test_websocket())
