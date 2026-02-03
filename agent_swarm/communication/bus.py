"""Message bus for pub/sub communication between agents."""

from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Set
from datetime import datetime
import asyncio
import logging

from ..core.message import Message, MessageType


logger = logging.getLogger(__name__)


@dataclass
class Topic:
    """A pub/sub topic."""
    name: str
    subscribers: Set[str] = field(default_factory=set)
    message_history: List[Message] = field(default_factory=list)
    max_history: int = 100
    
    def subscribe(self, agent_id: str):
        """Subscribe an agent to this topic."""
        self.subscribers.add(agent_id)
    
    def unsubscribe(self, agent_id: str):
        """Unsubscribe an agent from this topic."""
        self.subscribers.discard(agent_id)
    
    def publish(self, message: Message):
        """Publish a message to this topic."""
        self.message_history.append(message)
        if len(self.message_history) > self.max_history:
            self.message_history.pop(0)
    
    def get_recent(self, n: int = 10) -> List[Message]:
        """Get recent messages from this topic."""
        return self.message_history[-n:]


class MessageBus:
    """Message bus for publish/subscribe communication."""
    
    def __init__(self):
        self.topics: Dict[str, Topic] = {}
        self._agent_subscriptions: Dict[str, Set[str]] = {}  # agent_id -> set of topics
        self._handlers: Dict[str, List[Callable]] = {}  # topic -> handlers
        self._lock = asyncio.Lock()
    
    # ==================== Topic Management ====================
    
    def create_topic(self, name: str) -> Topic:
        """Create a new topic."""
        if name not in self.topics:
            self.topics[name] = Topic(name=name)
            self._handlers[name] = []
        return self.topics[name]
    
    def get_topic(self, name: str) -> Optional[Topic]:
        """Get a topic by name."""
        return self.topics.get(name)
    
    def delete_topic(self, name: str):
        """Delete a topic."""
        if name in self.topics:
            # Unsubscribe all agents
            topic = self.topics[name]
            for agent_id in list(topic.subscribers):
                self.unsubscribe(agent_id, name)
            
            del self.topics[name]
            del self._handlers[name]
    
    def list_topics(self) -> List[str]:
        """List all topic names."""
        return list(self.topics.keys())
    
    # ==================== Pub/Sub ====================
    
    async def subscribe(self, agent_id: str, topic_name: str) -> bool:
        """Subscribe an agent to a topic."""
        async with self._lock:
            if topic_name not in self.topics:
                self.create_topic(topic_name)
            
            topic = self.topics[topic_name]
            topic.subscribe(agent_id)
            
            if agent_id not in self._agent_subscriptions:
                self._agent_subscriptions[agent_id] = set()
            self._agent_subscriptions[agent_id].add(topic_name)
            
            return True
    
    async def unsubscribe(self, agent_id: str, topic_name: str) -> bool:
        """Unsubscribe an agent from a topic."""
        async with self._lock:
            if topic_name in self.topics:
                self.topics[topic_name].unsubscribe(agent_id)
            
            if agent_id in self._agent_subscriptions:
                self._agent_subscriptions[agent_id].discard(topic_name)
            
            return True
    
    async def unsubscribe_all(self, agent_id: str):
        """Unsubscribe an agent from all topics."""
        async with self._lock:
            topics = self._agent_subscriptions.get(agent_id, set()).copy()
            for topic_name in topics:
                if topic_name in self.topics:
                    self.topics[topic_name].unsubscribe(agent_id)
            
            if agent_id in self._agent_subscriptions:
                del self._agent_subscriptions[agent_id]
    
    async def publish(
        self,
        topic_name: str,
        content: Any,
        sender_id: str = "bus",
        msg_type: MessageType = MessageType.BROADCAST,
        priority: int = 5
    ) -> List[str]:
        """Publish a message to a topic. Returns list of subscriber IDs."""
        async with self._lock:
            if topic_name not in self.topics:
                self.create_topic(topic_name)
            
            topic = self.topics[topic_name]
            
            message = Message(
                sender_id=sender_id,
                recipient_id=None,  # Broadcast to topic subscribers
                content=content,
                msg_type=msg_type,
                priority=priority,
                metadata={'topic': topic_name}
            )
            
            topic.publish(message)
            
            # Call registered handlers
            for handler in self._handlers.get(topic_name, []):
                try:
                    if asyncio.iscoroutinefunction(handler):
                        asyncio.create_task(handler(message))
                    else:
                        handler(message)
                except Exception as e:
                    logger.error(f"Handler error for topic {topic_name}: {e}")
            
            return list(topic.subscribers)
    
    def on_message(self, topic_name: str, handler: Callable):
        """Register a handler for messages on a topic."""
        if topic_name not in self._handlers:
            self._handlers[topic_name] = []
        self._handlers[topic_name].append(handler)
    
    def get_subscriptions(self, agent_id: str) -> Set[str]:
        """Get all topics an agent is subscribed to."""
        return self._agent_subscriptions.get(agent_id, set()).copy()
    
    def get_subscribers(self, topic_name: str) -> Set[str]:
        """Get all subscribers of a topic."""
        if topic_name in self.topics:
            return self.topics[topic_name].subscribers.copy()
        return set()
    
    # ==================== Request/Response ====================
    
    async def request(
        self,
        recipient_id: str,
        content: Any,
        sender_id: str,
        timeout: float = 30.0
    ) -> Any:
        """Send a request and wait for a response."""
        request_msg = Message(
            sender_id=sender_id,
            recipient_id=recipient_id,
            content=content,
            msg_type=MessageType.QUERY,
            priority=1
        )
        
        # Create a future to wait for response
        response_future = asyncio.Future()
        
        # Store reference for matching response
        request_id = request_msg.msg_id
        
        # Handler for response
        async def response_handler(msg: Message):
            if (msg.msg_type == MessageType.RESPONSE and 
                msg.content.get('request_id') == request_id):
                if not response_future.done():
                    response_future.set_result(msg.content.get('result'))
        
        # This is simplified - in real implementation, you'd register this handler
        # For now, just return the request message
        return request_msg
    
    def __repr__(self) -> str:
        return f"MessageBus({len(self.topics)} topics, {len(self._agent_subscriptions)} subscribers)"
