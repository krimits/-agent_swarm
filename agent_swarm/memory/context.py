"""Context management for conversations and tasks."""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import uuid4
import asyncio


@dataclass
class ConversationContext:
    """A conversation context between agents."""
    context_id: str = field(default_factory=lambda: str(uuid4()))
    participants: List[str] = field(default_factory=list)
    messages: List[Dict] = field(default_factory=list)
    metadata: Dict = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    max_messages: int = 1000
    
    def add_message(self, sender: str, content: Any, msg_type: str = "text"):
        """Add a message to the context."""
        self.messages.append({
            'sender': sender,
            'content': content,
            'type': msg_type,
            'timestamp': datetime.now().isoformat(),
        })
        
        # Trim if exceeds max
        if len(self.messages) > self.max_messages:
            self.messages = self.messages[-self.max_messages:]
        
        self.updated_at = datetime.now()
    
    def get_history(self, n: Optional[int] = None) -> List[Dict]:
        """Get message history."""
        if n is None:
            return self.messages.copy()
        return self.messages[-n:].copy()
    
    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            'context_id': self.context_id,
            'participants': self.participants,
            'messages': self.messages,
            'metadata': self.metadata,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat(),
        }


class ContextManager:
    """Manages conversation contexts for the swarm."""
    
    def __init__(self, max_contexts: int = 1000):
        self._contexts: Dict[str, ConversationContext] = {}
        self._agent_contexts: Dict[str, set] = {}  # agent_id -> set of context_ids
        self._max_contexts = max_contexts
        self._lock = asyncio.Lock()
    
    async def create_context(
        self,
        participants: List[str],
        metadata: Optional[Dict] = None
    ) -> ConversationContext:
        """Create a new conversation context."""
        async with self._lock:
            # Check limit
            if len(self._contexts) >= self._max_contexts:
                self._remove_oldest()
            
            context = ConversationContext(
                participants=participants,
                metadata=metadata or {}
            )
            
            self._contexts[context.context_id] = context
            
            # Track for each participant
            for agent_id in participants:
                if agent_id not in self._agent_contexts:
                    self._agent_contexts[agent_id] = set()
                self._agent_contexts[agent_id].add(context.context_id)
            
            return context
    
    async def get_context(self, context_id: str) -> Optional[ConversationContext]:
        """Get a context by ID."""
        async with self._lock:
            return self._contexts.get(context_id)
    
    async def get_agent_contexts(self, agent_id: str) -> List[ConversationContext]:
        """Get all contexts an agent participates in."""
        async with self._lock:
            context_ids = self._agent_contexts.get(agent_id, set())
            return [self._contexts[cid] for cid in context_ids if cid in self._contexts]
    
    async def add_message(
        self,
        context_id: str,
        sender: str,
        content: Any,
        msg_type: str = "text"
    ):
        """Add a message to a context."""
        async with self._lock:
            context = self._contexts.get(context_id)
            if context:
                context.add_message(sender, content, msg_type)
    
    async def add_participant(self, context_id: str, agent_id: str):
        """Add a participant to a context."""
        async with self._lock:
            context = self._contexts.get(context_id)
            if context and agent_id not in context.participants:
                context.participants.append(agent_id)
                
                if agent_id not in self._agent_contexts:
                    self._agent_contexts[agent_id] = set()
                self._agent_contexts[agent_id].add(context_id)
    
    async def remove_participant(self, context_id: str, agent_id: str):
        """Remove a participant from a context."""
        async with self._lock:
            context = self._contexts.get(context_id)
            if context and agent_id in context.participants:
                context.participants.remove(agent_id)
                
                if agent_id in self._agent_contexts:
                    self._agent_contexts[agent_id].discard(context_id)
    
    async def delete_context(self, context_id: str):
        """Delete a context."""
        async with self._lock:
            context = self._contexts.pop(context_id, None)
            if context:
                for agent_id in context.participants:
                    if agent_id in self._agent_contexts:
                        self._agent_contexts[agent_id].discard(context_id)
    
    def _remove_oldest(self):
        """Remove the oldest context."""
        if not self._contexts:
            return
        
        oldest = min(self._contexts.values(), key=lambda c: c.updated_at)
        asyncio.create_task(self.delete_context(oldest.context_id))
    
    async def list_contexts(self) -> List[str]:
        """List all context IDs."""
        async with self._lock:
            return list(self._contexts.keys())
    
    async def clear(self):
        """Clear all contexts."""
        async with self._lock:
            self._contexts.clear()
            self._agent_contexts.clear()
    
    def __repr__(self) -> str:
        return f"ContextManager({len(self._contexts)} contexts)"
