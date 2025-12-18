# WebSocket Real-Time Updates

This document describes the WebSocket functionality implemented for the Mini SDL Platform.

## Overview

The WebSocket server provides real-time updates for:
- Experiment status changes
- Experiment progress notifications  
- Error notifications
- Connection management

## WebSocket Endpoints

### Main WebSocket Endpoint
```
ws://localhost:8000/ws?client_id=<optional_client_id>
```

### Experiment-Specific WebSocket Endpoint
```
ws://localhost:8000/ws/experiment/{experiment_id}?client_id=<optional_client_id>
```

## Message Types

### 1. Connection Acknowledgment
Sent when a client connects successfully.
```json
{
  "type": "connection_ack",
  "timestamp": "2024-01-01T12:00:00Z",
  "data": {
    "status": "connected",
    "client_id": "client_123",
    "server_time": "2024-01-01T12:00:00Z"
  }
}
```

### 2. Experiment Status Updates
Sent when experiment status changes.
```json
{
  "type": "experiment_status",
  "timestamp": "2024-01-01T12:00:00Z",
  "experiment_id": "uuid-here",
  "data": {
    "experiment_id": "uuid-here",
    "status": "running",
    "old_status": "pending",
    "new_status": "running",
    "updated_at": "2024-01-01T12:00:00Z"
  }
}
```

### 3. Experiment Progress Updates
Sent during experiment execution.
```json
{
  "type": "experiment_progress",
  "timestamp": "2024-01-01T12:00:00Z",
  "experiment_id": "uuid-here",
  "data": {
    "experiment_id": "uuid-here",
    "progress_percentage": 75.5,
    "current_step": "Processing data",
    "estimated_completion": "2024-01-01T12:30:00Z"
  }
}
```

### 4. Error Notifications
Sent when errors occur.
```json
{
  "type": "error_notification",
  "timestamp": "2024-01-01T12:00:00Z",
  "experiment_id": "uuid-here",
  "data": {
    "error_message": "Simulation failed",
    "error_type": "simulation_error",
    "experiment_id": "uuid-here"
  }
}
```

### 5. Heartbeat
Sent periodically to maintain connections.
```json
{
  "type": "heartbeat",
  "timestamp": "2024-01-01T12:00:00Z",
  "data": {
    "server_time": "2024-01-01T12:00:00Z"
  }
}
```

## Client Messages

Clients can send messages to the server:

### Subscribe to Experiment
```json
{
  "type": "subscribe_experiment",
  "experiment_id": "uuid-here"
}
```

### Unsubscribe from Experiment
```json
{
  "type": "unsubscribe_experiment", 
  "experiment_id": "uuid-here"
}
```

### Ping
```json
{
  "type": "ping"
}
```

Server responds with:
```json
{
  "type": "pong",
  "timestamp": "2024-01-01T12:00:00Z"
}
```

## REST API Integration

### Update Experiment Progress
```http
POST /experiments/{experiment_id}/progress
Content-Type: application/json

{
  "progress_percentage": 75.5,
  "current_step": "Processing data",
  "estimated_completion": "2024-01-01T12:30:00Z",
  "additional_data": {}
}
```

### Report Experiment Error
```http
POST /experiments/{experiment_id}/error
Content-Type: application/json

{
  "error_message": "Simulation failed",
  "error_type": "simulation_error",
  "additional_data": {}
}
```

### Send Heartbeat
```http
POST /ws/heartbeat
```

### Get Connection Statistics
```http
GET /ws/stats
```

## Usage Examples

### JavaScript Client
```javascript
const ws = new WebSocket('ws://localhost:8000/ws?client_id=my_client');

ws.onopen = function(event) {
    console.log('Connected to WebSocket');
    
    // Subscribe to specific experiment
    ws.send(JSON.stringify({
        type: 'subscribe_experiment',
        experiment_id: 'your-experiment-id'
    }));
};

ws.onmessage = function(event) {
    const message = JSON.parse(event.data);
    
    switch(message.type) {
        case 'experiment_status':
            console.log('Status update:', message.data);
            break;
        case 'experiment_progress':
            console.log('Progress update:', message.data);
            break;
        case 'error_notification':
            console.error('Error:', message.data);
            break;
    }
};
```

### Python Client
```python
import asyncio
import websockets
import json

async def client():
    uri = "ws://localhost:8000/ws?client_id=python_client"
    
    async with websockets.connect(uri) as websocket:
        # Subscribe to experiment
        await websocket.send(json.dumps({
            "type": "subscribe_experiment",
            "experiment_id": "your-experiment-id"
        }))
        
        # Listen for messages
        async for message in websocket:
            data = json.loads(message)
            print(f"Received: {data['type']}")

asyncio.run(client())
```

## Requirements Fulfilled

- **7.1**: Display live progress updates through WebSocket connections ✓
- **7.2**: Reflect updates immediately ✓  
- **7.3**: Send real-time notifications for critical errors ✓
- **7.4**: Update progress indicators and estimated completion times ✓
- **7.5**: Safely stop execution and preserve partial results ✓