"""Base agent implementation for the swarm."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum, auto
from typing import Any, Callable, Dict, List, Optional, Set
from uuid import uuid4
import asyncio
import logging

from .message import Message, MessageType


logger = logging.getLogger(__name__)


class AgentState(Enum):
    """Possible states of an agent."""
    IDLE = auto()
    BUSY = auto()
    ERROR = auto()
    STOPPED = auto()


@dataclass
class AgentConfig:
    """Configuration for an agent."""
    name: str
    description: str = ""
    capabilities: List[str] = field(default_factory=list)
    max_concurrent_tasks: int = 1
    heartbeat_interval: float = 30.0  # seconds
    timeout: float = 300.0  # seconds per task


class BaseAgent(ABC):
    """Base class for all agents in the swarm."""
    
    def __init__(self, config: AgentConfig):
        self.config = config
        self.agent_id = f"{config.name}_{str(uuid4())[:8]}"
        self.state = AgentState.IDLE
        self.created_at = datetime.now()
        self.last_active = datetime.now()
        
        # Task management
        self._task_queue: asyncio.Queue = asyncio.Queue()
        self._current_tasks: Dict[str, asyncio.Task] = {}
        self._completed_tasks: List[dict] = []
        
        # Message handling
        self._message_handlers: Dict[MessageType, List[Callable]] = {
            msg_type: [] for msg_type in MessageType
        }
        self._message_history: List[Message] = []
        self._max_history = 1000
        
        # Communication
        self._send_callback: Optional[Callable[[Message], None]] = None
        self._running = False
        self._lock = asyncio.Lock()
        
        # Register default handlers
        self._register_default_handlers()
    
    def _register_default_handlers(self):
        """Register default message handlers."""
        self.on(MessageType.HEARTBEAT, self._handle_heartbeat)
    
    # ==================== Abstract Methods ====================
    
    @abstractmethod
    async def process_task(self, task: dict) -> Any:
        """Process a task. Must be implemented by subclasses."""
        pass
    
    @abstractmethod
    def get_capabilities(self) -> List[str]:
        """Return list of capabilities this agent provides."""
        return self.config.capabilities
    
    # ==================== Lifecycle ====================
    
    async def start(self):
        """Start the agent."""
        self._running = True
        self.state = AgentState.IDLE
        logger.info(f"Agent {self.agent_id} started")
        
        # Start background tasks
        asyncio.create_task(self._heartbeat_loop())
        asyncio.create_task(self._process_queue())
    
    async def stop(self):
        """Stop the agent gracefully."""
        self._running = False
        self.state = AgentState.STOPPED
        
        # Cancel current tasks
        for task in self._current_tasks.values():
            task.cancel()
        
        logger.info(f"Agent {self.agent_id} stopped")
    
    # ==================== Communication ====================
    
    def set_send_callback(self, callback: Callable[[Message], None]):
        """Set the callback for sending messages."""
        self._send_callback = callback
    
    async def send_message(self, message: Message):
        """Send a message through the swarm."""
        if self._send_callback:
            await self._send_callback(message)
    
    async def send_to(
        self,
        recipient_id: str,
        content: Any,
        msg_type: MessageType = MessageType.TASK,
        priority: int = 5
    ):
        """Send a message to a specific agent."""
        msg = Message(
            sender_id=self.agent_id,
            recipient_id=recipient_id,
            content=content,
            msg_type=msg_type,
            priority=priority
        )
        await self.send_message(msg)
    
    async def broadcast(
        self,
        content: Any,
        msg_type: MessageType = MessageType.BROADCAST,
        priority: int = 5
    ):
        """Broadcast a message to all agents."""
        msg = Message.create_broadcast(
            sender_id=self.agent_id,
            content=content,
            msg_type=msg_type,
            priority=priority
        )
        await self.send_message(msg)
    
    # ==================== Message Handling ====================
    
    def on(self, msg_type: MessageType, handler: Callable):
        """Register a message handler."""
        self._message_handlers[msg_type].append(handler)
    
    async def receive_message(self, message: Message):
        """Receive and process a message."""
        # Store in history
        self._message_history.append(message)
        if len(self._message_history) > self._max_history:
            self._message_history.pop(0)
        
        # Handle based on type
        handlers = self._message_handlers.get(message.msg_type, [])
        for handler in handlers:
            try:
                if asyncio.iscoroutinefunction(handler):
                    await handler(message)
                else:
                    handler(message)
            except Exception as e:
                logger.error(f"Error handling message {message.msg_id}: {e}")
        
        # Special handling for task messages
        if message.msg_type == MessageType.TASK:
            await self._handle_task_message(message)
    
    async def _handle_task_message(self, message: Message):
        """Handle incoming task messages."""
        task = {
            'task_id': message.msg_id,
            'content': message.content,
            'sender': message.sender_id,
            'received_at': datetime.now(),
        }
        await self._task_queue.put((task, message.priority))
    
    async def _handle_heartbeat(self, message: Message):
        """Handle heartbeat messages."""
        self.last_active = datetime.now()
    
    # ==================== Task Processing ====================
    
    async def _process_queue(self):
        """Process tasks from the queue."""
        while self._running:
            try:
                if len(self._current_tasks) >= self.config.max_concurrent_tasks:
                    await asyncio.sleep(0.1)
                    continue
                
                # Get task with priority
                task, priority = await asyncio.wait_for(
                    self._task_queue.get(), timeout=1.0
                )
                
                # Process task
                task_id = task['task_id']
                asyncio.create_task(self._execute_task(task))
                
            except asyncio.TimeoutError:
                continue
            except Exception as e:
                logger.error(f"Error in process queue: {e}")
    
    async def _execute_task(self, task: dict):
        """Execute a single task."""
        task_id = task['task_id']
        
        async with self._lock:
            self.state = AgentState.BUSY
        
        start_time = datetime.now()
        
        try:
            # Execute with timeout
            result = await asyncio.wait_for(
                self.process_task(task['content']),
                timeout=self.config.timeout
            )
            
            # Send result back
            if task.get('sender'):
                await self.send_to(
                    recipient_id=task['sender'],
                    content={
                        'task_id': task_id,
                        'result': result,
                        'status': 'completed',
                        'duration': (datetime.now() - start_time).total_seconds(),
                    },
                    msg_type=MessageType.RESULT
                )
            
            # Store completion
            self._completed_tasks.append({
                'task_id': task_id,
                'status': 'completed',
                'started_at': start_time,
                'completed_at': datetime.now(),
            })
            
        except asyncio.TimeoutError:
            logger.error(f"Task {task_id} timed out")
            await self._send_error(task, "Task timed out")
            
        except Exception as e:
            logger.error(f"Task {task_id} failed: {e}")
            await self._send_error(task, str(e))
        
        finally:
            async with self._lock:
                if task_id in self._current_tasks:
                    del self._current_tasks[task_id]
                if len(self._current_tasks) == 0:
                    self.state = AgentState.IDLE
    
    async def _send_error(self, task: dict, error_msg: str):
        """Send error response."""
        if task.get('sender'):
            await self.send_to(
                recipient_id=task['sender'],
                content={
                    'task_id': task.get('task_id'),
                    'error': error_msg,
                    'status': 'failed',
                },
                msg_type=MessageType.ERROR,
                priority=1  # High priority for errors
            )
    
    # ==================== Background Tasks ====================
    
    async def _heartbeat_loop(self):
        """Send periodic heartbeats."""
        while self._running:
            try:
                await self.broadcast(
                    content={'agent_id': self.agent_id, 'state': self.state.name},
                    msg_type=MessageType.HEARTBEAT,
                    priority=10  # Low priority
                )
                await asyncio.sleep(self.config.heartbeat_interval)
            except Exception as e:
                logger.error(f"Heartbeat error: {e}")
    
    # ==================== Status ====================
    
    def get_status(self) -> dict:
        """Get current agent status."""
        return {
            'agent_id': self.agent_id,
            'name': self.config.name,
            'state': self.state.name,
            'capabilities': self.get_capabilities(),
            'queue_size': self._task_queue.qsize(),
            'active_tasks': len(self._current_tasks),
            'completed_tasks': len(self._completed_tasks),
            'created_at': self.created_at.isoformat(),
            'last_active': self.last_active.isoformat(),
        }
    
    def __repr__(self) -> str:
        return f"{self.__class__.__name__}({self.agent_id}, {self.state.name})"
