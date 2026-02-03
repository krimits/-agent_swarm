"""Agent Swarm - A modular multi-agent framework."""

__version__ = "0.1.0"

from .core import (
    BaseAgent,
    AgentState,
    Message,
    MessageType,
    Swarm,
    SwarmConfig,
)

from .agents import (
    CoordinatorAgent,
    CoderAgent,
    ResearcherAgent,
    AnalystAgent,
)

from .memory import (
    SharedMemory,
    MemoryEntry,
    ContextManager,
    ConversationContext,
)

from .communication import (
    MessageBus,
    Topic,
)

__all__ = [
    # Core
    'BaseAgent',
    'AgentState',
    'Message',
    'MessageType',
    'Swarm',
    'SwarmConfig',
    # Agents
    'CoordinatorAgent',
    'CoderAgent',
    'ResearcherAgent',
    'AnalystAgent',
    # Memory
    'SharedMemory',
    'MemoryEntry',
    'ContextManager',
    'ConversationContext',
    # Communication
    'MessageBus',
    'Topic',
]
