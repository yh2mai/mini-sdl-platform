"""
WebSocket connection manager for real-time updates in the Mini SDL Platform.

Handles WebSocket connections, broadcasting experiment status updates,
progress notifications, and error notifications to connected clients.

Requirements: 7.1, 7.2, 7.3
"""

import json
import logging
from datetime import datetime
from typing import Dict, List, Set, Any, Optional
from uuid import UUID
from enum import Enum

from fastapi import WebSocket, WebSocketDisconnect
from pydantic import BaseModel

# Configure logging
logger = logging.getLogger(__name__)

class MessageType(str, Enum):
    """Types of WebSocket messages."""
    EXPERIMENT_STATUS = "experiment_status"
    EXPERIMENT_PROGRESS = "experiment_progress"
    ERROR_NOTIFICATION = "error_notification"
    CONNECTION_ACK = "connection_ack"
    HEARTBEAT = "heartbeat"

class WebSocketMessage(BaseModel):
    """Structure for WebSocket messages."""
    type: MessageType
    timestamp: datetime
    data: Dict[str, Any]
    experiment_id: Optional[UUID] = None

class ConnectionManager:
    """
    Manages WebSocket connections and handles real-time message broadcasting.
    
    Requirements:
    - 7.1: Display live progress updates through WebSocket connections
    - 7.2: Reflect updates immediately 
    - 7.3: Send real-time notifications to connected users
    """
    
    def __init__(self):
        # Store active connections
        self.active_connections: List[WebSocket] = []
        
        # Store connections by experiment ID for targeted updates
        self.experiment_subscribers: Dict[UUID, Set[WebSocket]] = {}
        
        # Store connection metadata
        self.connection_metadata: Dict[WebSocket, Dict[str, Any]] = {}
    
    async def connect(self, websocket: WebSocket, client_id: Optional[str] = None):
        """
        Accept a new WebSocket connection and send acknowledgment.
        
        Requirements: 7.1 - WebSocket connections for live updates
        """
        await websocket.accept()
        self.active_connections.append(websocket)
        
        # Store connection metadata
        self.connection_metadata[websocket] = {
            "client_id": client_id,
            "connected_at": datetime.utcnow(),
            "subscribed_experiments": set()
        }
        
        # Send connection acknowledgment
        ack_message = WebSocketMessage(
            type=MessageType.CONNECTION_ACK,
            timestamp=datetime.utcnow(),
            data={
                "status": "connected",
                "client_id": client_id,
                "server_time": datetime.utcnow().isoformat()
            }
        )
        
        await self._send_to_connection(websocket, ack_message)
        
        logger.info(f"WebSocket connection established for client: {client_id}")
    
    def disconnect(self, websocket: WebSocket):
        """
        Remove a WebSocket connection and clean up subscriptions.
        
        Requirements: 7.1 - Connection management
        """
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
        
        # Clean up experiment subscriptions
        if websocket in self.connection_metadata:
            subscribed_experiments = self.connection_metadata[websocket].get("subscribed_experiments", set())
            for experiment_id in subscribed_experiments:
                if experiment_id in self.experiment_subscribers:
                    self.experiment_subscribers[experiment_id].discard(websocket)
                    if not self.experiment_subscribers[experiment_id]:
                        del self.experiment_subscribers[experiment_id]
            
            client_id = self.connection_metadata[websocket].get("client_id")
            del self.connection_metadata[websocket]
            
            logger.info(f"WebSocket connection closed for client: {client_id}")
    
    async def subscribe_to_experiment(self, websocket: WebSocket, experiment_id: UUID):
        """
        Subscribe a connection to updates for a specific experiment.
        
        Requirements: 7.1, 7.2 - Experiment-specific updates
        """
        if experiment_id not in self.experiment_subscribers:
            self.experiment_subscribers[experiment_id] = set()
        
        self.experiment_subscribers[experiment_id].add(websocket)
        
        # Update connection metadata
        if websocket in self.connection_metadata:
            self.connection_metadata[websocket]["subscribed_experiments"].add(experiment_id)
        
        logger.info(f"Client subscribed to experiment: {experiment_id}")
    
    async def unsubscribe_from_experiment(self, websocket: WebSocket, experiment_id: UUID):
        """
        Unsubscribe a connection from updates for a specific experiment.
        
        Requirements: 7.1, 7.2 - Connection management
        """
        if experiment_id in self.experiment_subscribers:
            self.experiment_subscribers[experiment_id].discard(websocket)
            if not self.experiment_subscribers[experiment_id]:
                del self.experiment_subscribers[experiment_id]
        
        # Update connection metadata
        if websocket in self.connection_metadata:
            self.connection_metadata[websocket]["subscribed_experiments"].discard(experiment_id)
        
        logger.info(f"Client unsubscribed from experiment: {experiment_id}")
    
    async def broadcast_experiment_status(
        self, 
        experiment_id: UUID, 
        status: str, 
        additional_data: Optional[Dict[str, Any]] = None
    ):
        """
        Broadcast experiment status updates to subscribed clients.
        
        Requirements: 7.1 - Display live progress updates
        Requirements: 7.2 - Reflect updates immediately
        """
        message_data = {
            "experiment_id": str(experiment_id),
            "status": status,
            "timestamp": datetime.utcnow().isoformat()
        }
        
        if additional_data:
            message_data.update(additional_data)
        
        message = WebSocketMessage(
            type=MessageType.EXPERIMENT_STATUS,
            timestamp=datetime.utcnow(),
            data=message_data,
            experiment_id=experiment_id
        )
        
        # Send to experiment subscribers
        await self._broadcast_to_experiment_subscribers(experiment_id, message)
        
        logger.info(f"Broadcasted status update for experiment {experiment_id}: {status}")
    
    async def broadcast_experiment_progress(
        self, 
        experiment_id: UUID, 
        progress_percentage: float,
        current_step: str,
        estimated_completion: Optional[datetime] = None,
        additional_data: Optional[Dict[str, Any]] = None
    ):
        """
        Broadcast experiment progress updates to subscribed clients.
        
        Requirements: 7.1 - Display live progress updates
        Requirements: 7.4 - Update progress indicators and estimated completion times
        """
        message_data = {
            "experiment_id": str(experiment_id),
            "progress_percentage": progress_percentage,
            "current_step": current_step,
            "timestamp": datetime.utcnow().isoformat()
        }
        
        if estimated_completion:
            message_data["estimated_completion"] = estimated_completion.isoformat()
        
        if additional_data:
            message_data.update(additional_data)
        
        message = WebSocketMessage(
            type=MessageType.EXPERIMENT_PROGRESS,
            timestamp=datetime.utcnow(),
            data=message_data,
            experiment_id=experiment_id
        )
        
        # Send to experiment subscribers
        await self._broadcast_to_experiment_subscribers(experiment_id, message)
        
        logger.info(f"Broadcasted progress update for experiment {experiment_id}: {progress_percentage}%")
    
    async def broadcast_error_notification(
        self, 
        error_message: str,
        error_type: str = "general",
        experiment_id: Optional[UUID] = None,
        additional_data: Optional[Dict[str, Any]] = None
    ):
        """
        Broadcast error notifications to relevant clients.
        
        Requirements: 7.3 - Send real-time notifications for critical errors
        """
        message_data = {
            "error_message": error_message,
            "error_type": error_type,
            "timestamp": datetime.utcnow().isoformat()
        }
        
        if experiment_id:
            message_data["experiment_id"] = str(experiment_id)
        
        if additional_data:
            message_data.update(additional_data)
        
        message = WebSocketMessage(
            type=MessageType.ERROR_NOTIFICATION,
            timestamp=datetime.utcnow(),
            data=message_data,
            experiment_id=experiment_id
        )
        
        if experiment_id:
            # Send to experiment subscribers
            await self._broadcast_to_experiment_subscribers(experiment_id, message)
        else:
            # Send to all connected clients
            await self._broadcast_to_all(message)
        
        logger.error(f"Broadcasted error notification: {error_message}")
    
    async def send_heartbeat(self):
        """
        Send heartbeat messages to all connected clients to maintain connections.
        
        Requirements: 7.1 - Maintain WebSocket connections
        """
        message = WebSocketMessage(
            type=MessageType.HEARTBEAT,
            timestamp=datetime.utcnow(),
            data={"server_time": datetime.utcnow().isoformat()}
        )
        
        await self._broadcast_to_all(message)
    
    async def _send_to_connection(self, websocket: WebSocket, message: WebSocketMessage):
        """Send a message to a specific WebSocket connection."""
        try:
            await websocket.send_text(message.model_dump_json())
        except WebSocketDisconnect:
            logger.warning("WebSocket disconnected during message send")
            self.disconnect(websocket)
        except Exception as e:
            logger.error(f"Error sending WebSocket message: {e}")
            self.disconnect(websocket)
    
    async def _broadcast_to_experiment_subscribers(self, experiment_id: UUID, message: WebSocketMessage):
        """Broadcast a message to all subscribers of a specific experiment."""
        if experiment_id not in self.experiment_subscribers:
            return
        
        disconnected_connections = []
        
        for websocket in self.experiment_subscribers[experiment_id].copy():
            try:
                await websocket.send_text(message.model_dump_json())
            except WebSocketDisconnect:
                disconnected_connections.append(websocket)
            except Exception as e:
                logger.error(f"Error broadcasting to experiment subscriber: {e}")
                disconnected_connections.append(websocket)
        
        # Clean up disconnected connections
        for websocket in disconnected_connections:
            self.disconnect(websocket)
    
    async def _broadcast_to_all(self, message: WebSocketMessage):
        """Broadcast a message to all connected clients."""
        disconnected_connections = []
        
        for websocket in self.active_connections.copy():
            try:
                await websocket.send_text(message.model_dump_json())
            except WebSocketDisconnect:
                disconnected_connections.append(websocket)
            except Exception as e:
                logger.error(f"Error broadcasting to all clients: {e}")
                disconnected_connections.append(websocket)
        
        # Clean up disconnected connections
        for websocket in disconnected_connections:
            self.disconnect(websocket)
    
    def get_connection_stats(self) -> Dict[str, Any]:
        """
        Get statistics about current WebSocket connections.
        
        Returns connection count, experiment subscriptions, etc.
        """
        return {
            "total_connections": len(self.active_connections),
            "experiment_subscriptions": {
                str(exp_id): len(subscribers) 
                for exp_id, subscribers in self.experiment_subscribers.items()
            },
            "connection_details": [
                {
                    "client_id": metadata.get("client_id"),
                    "connected_at": metadata.get("connected_at").isoformat() if metadata.get("connected_at") else None,
                    "subscribed_experiments": [str(exp_id) for exp_id in metadata.get("subscribed_experiments", set())]
                }
                for metadata in self.connection_metadata.values()
            ]
        }

# Global connection manager instance
connection_manager = ConnectionManager()