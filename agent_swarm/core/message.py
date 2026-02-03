"""Message system for inter-agent communication."""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum, auto
from typing import Any, Optional
from uuid import uuid4


class MessageType(Enum):
    """Types of messages agents can exchange."""
    TASK = auto()           # Task assignment
    RESULT = auto()         # Task completion result
    QUERY = auto()          # Information request
    RESPONSE = auto()       # Response to query
    BROADCAST = auto()      # Message to all agents
    HEARTBEAT = auto()      # Health check
    ERROR = auto()          # Error notification
    COORDINATION = auto()   # Coordination/synchronization


@dataclass
class Message:
    """A message passed between agents in the swarm."""
    
    sender_id: str
    recipient_id: Optional[str]  # None = broadcast
    content: Any
    msg_type: MessageType = MessageType.TASK
    msg_id: str = field(default_factory=lambda: str(uuid4()))
    timestamp: datetime = field(default_factory=datetime.now)
    priority: int = 5  # 1-10, lower = higher priority
    metadata: dict = field(default_factory=dict)
    
    def __post_init__(self):
        if not 1 <= self.priority <= 10:
            raise ValueError("Priority must be between 1 and 10")
    
    def to_dict(self) -> dict:
        """Convert message to dictionary."""
        return {
            'msg_id': self.msg_id,
            'sender_id': self.sender_id,
            'recipient_id': self.recipient_id,
            'content': self.content,
            'msg_type': self.msg_type.name,
            'timestamp': self.timestamp.isoformat(),
            'priority': self.priority,
            'metadata': self.metadata,
        }
    
    @classmethod
    def create_broadcast(
        cls,
        sender_id: str,
        content: Any,
        msg_type: MessageType = MessageType.BROADCAST,
        priority: int = 5
    ) -> 'Message':
        """Create a broadcast message."""
        return cls(
            sender_id=sender_id,
            recipient_id=None,
            content=content,
            msg_type=msg_type,
            priority=priority
        )
    
    def __repr__(self) -> str:
        return f"Message({self.msg_type.name}: {self.sender_id} -> {self.recipient_id or 'ALL'})"
