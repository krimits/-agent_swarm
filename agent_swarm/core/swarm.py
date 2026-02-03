"""Swarm orchestrator for managing multiple agents."""

from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Type
import asyncio
import logging

from .agent import BaseAgent, AgentState
from .message import Message, MessageType


logger = logging.getLogger(__name__)


@dataclass
class SwarmConfig:
    """Configuration for the swarm."""
    name: str = "AgentSwarm"
    description: str = ""
    max_agents: int = 100
    load_balancing: str = "round_robin"  # round_robin, least_busy, capability_match
    enable_monitoring: bool = True
    monitoring_interval: float = 10.0


class Swarm:
    """Orchestrates a swarm of agents."""
    
    def __init__(self, config: Optional[SwarmConfig] = None):
        self.config = config or SwarmConfig()
        self.agents: Dict[str, BaseAgent] = {}
        self._running = False
        self._lock = asyncio.Lock()
        
        # Message routing
        self._message_queue: asyncio.Queue = asyncio.Queue()
        self._subscribers: Dict[str, List[str]] = {}  # agent_id -> subscribed topics
        
        # Load balancing
        self._round_robin_index = 0
        
        # Monitoring
        self._monitoring_task: Optional[asyncio.Task] = None
        self._message_router_task: Optional[asyncio.Task] = None
        
        # Callbacks
        self._on_agent_join: Optional[Callable[[BaseAgent], None]] = None
        self._on_agent_leave: Optional[Callable[[BaseAgent], None]] = None
        self._on_message: Optional[Callable[[Message], None]] = None
    
    # ==================== Lifecycle ====================
    
    async def start(self):
        """Start the swarm."""
        self._running = True
        logger.info(f"Swarm '{self.config.name}' started")
        
        # Start background tasks
        self._message_router_task = asyncio.create_task(self._route_messages())
        
        if self.config.enable_monitoring:
            self._monitoring_task = asyncio.create_task(self._monitoring_loop())
    
    async def stop(self):
        """Stop the swarm and all agents."""
        self._running = False
        
        # Stop all agents
        for agent in list(self.agents.values()):
            await agent.stop()
        
        # Cancel background tasks
        if self._message_router_task:
            self._message_router_task.cancel()
        if self._monitoring_task:
            self._monitoring_task.cancel()
        
        logger.info(f"Swarm '{self.config.name}' stopped")
    
    # ==================== Agent Management ====================
    
    async def add_agent(self, agent: BaseAgent) -> str:
        """Add an agent to the swarm."""
        async with self._lock:
            if len(self.agents) >= self.config.max_agents:
                raise RuntimeError(f"Maximum number of agents ({self.config.max_agents}) reached")
            
            agent_id = agent.agent_id
            self.agents[agent_id] = agent
            
            # Set up message callback
            agent.set_send_callback(self._receive_from_agent)
            
            # Start the agent
            await agent.start()
            
            if self._on_agent_join:
                self._on_agent_join(agent)
            
            logger.info(f"Agent {agent_id} joined the swarm")
            return agent_id
    
    async def remove_agent(self, agent_id: str):
        """Remove an agent from the swarm."""
        async with self._lock:
            if agent_id not in self.agents:
                return
            
            agent = self.agents.pop(agent_id)
            await agent.stop()
            
            if self._on_agent_leave:
                self._on_agent_leave(agent)
            
            logger.info(f"Agent {agent_id} left the swarm")
    
    def get_agent(self, agent_id: str) -> Optional[BaseAgent]:
        """Get an agent by ID."""
        return self.agents.get(agent_id)
    
    def get_agents_by_capability(self, capability: str) -> List[BaseAgent]:
        """Get all agents with a specific capability."""
        return [
            agent for agent in self.agents.values()
            if capability in agent.get_capabilities()
        ]
    
    def get_agents_by_state(self, state: AgentState) -> List[BaseAgent]:
        """Get all agents in a specific state."""
        return [
            agent for agent in self.agents.values()
            if agent.state == state
        ]
    
    # ==================== Task Distribution ====================
    
    async def submit_task(
        self,
        task: Any,
        target_agent: Optional[str] = None,
        capability: Optional[str] = None,
        priority: int = 5
    ) -> str:
        """Submit a task to the swarm."""
        if target_agent:
            # Send to specific agent
            agent = self.agents.get(target_agent)
            if not agent:
                raise ValueError(f"Agent {target_agent} not found")
            
            msg = Message(
                sender_id="swarm",
                recipient_id=target_agent,
                content=task,
                msg_type=MessageType.TASK,
                priority=priority
            )
        elif capability:
            # Route to agent with capability
            agent = self._select_agent_by_capability(capability)
            if not agent:
                raise ValueError(f"No agent with capability '{capability}' available")
            
            msg = Message(
                sender_id="swarm",
                recipient_id=agent.agent_id,
                content=task,
                msg_type=MessageType.TASK,
                priority=priority
            )
        else:
            # Use load balancing
            agent = self._select_agent_load_balanced()
            if not agent:
                raise ValueError("No available agents")
            
            msg = Message(
                sender_id="swarm",
                recipient_id=agent.agent_id,
                content=task,
                msg_type=MessageType.TASK,
                priority=priority
            )
        
        await self._receive_from_agent(msg)
        return msg.msg_id
    
    def _select_agent_load_balanced(self) -> Optional[BaseAgent]:
        """Select an agent using load balancing strategy."""
        available = [
            agent for agent in self.agents.values()
            if agent.state == AgentState.IDLE
        ]
        
        if not available:
            return None
        
        if self.config.load_balancing == "round_robin":
            idx = self._round_robin_index % len(available)
            self._round_robin_index += 1
            return available[idx]
        
        elif self.config.load_balancing == "least_busy":
            return min(available, key=lambda a: a._task_queue.qsize())
        
        else:
            return available[0]
    
    def _select_agent_by_capability(self, capability: str) -> Optional[BaseAgent]:
        """Select an agent with the given capability."""
        candidates = self.get_agents_by_capability(capability)
        available = [a for a in candidates if a.state == AgentState.IDLE]
        
        if available:
            return self._select_from_list(available)
        elif candidates:
            return self._select_from_list(candidates)
        return None
    
    def _select_from_list(self, agents: List[BaseAgent]) -> Optional[BaseAgent]:
        """Select an agent from a list based on load balancing."""
        if not agents:
            return None
        
        if self.config.load_balancing == "least_busy":
            return min(agents, key=lambda a: a._task_queue.qsize())
        else:
            return agents[0]
    
    # ==================== Message Routing ====================
    
    async def _receive_from_agent(self, message: Message):
        """Receive a message from an agent (callback)."""
        await self._message_queue.put(message)
    
    async def _route_messages(self):
        """Route messages between agents."""
        while self._running:
            try:
                message = await asyncio.wait_for(
                    self._message_queue.get(), timeout=1.0
                )
                
                if self._on_message:
                    self._on_message(message)
                
                if message.recipient_id is None:
                    # Broadcast
                    await self._broadcast(message)
                else:
                    # Direct message
                    await self._send_to_agent(message)
                    
            except asyncio.TimeoutError:
                continue
            except Exception as e:
                logger.error(f"Message routing error: {e}")
    
    async def _send_to_agent(self, message: Message):
        """Send a message to a specific agent."""
        agent = self.agents.get(message.recipient_id)
        if agent:
            await agent.receive_message(message)
        else:
            logger.warning(f"Agent {message.recipient_id} not found for message {message.msg_id}")
    
    async def _broadcast(self, message: Message):
        """Broadcast a message to all agents except sender."""
        for agent_id, agent in self.agents.items():
            if agent_id != message.sender_id:
                await agent.receive_message(message)
    
    async def broadcast(
        self,
        content: Any,
        msg_type: MessageType = MessageType.BROADCAST,
        priority: int = 5
    ):
        """Broadcast a message from the swarm itself."""
        msg = Message(
            sender_id="swarm",
            recipient_id=None,
            content=content,
            msg_type=msg_type,
            priority=priority
        )
        await self._broadcast(msg)
    
    # ==================== Monitoring ====================
    
    async def _monitoring_loop(self):
        """Periodic monitoring of the swarm."""
        while self._running:
            try:
                await asyncio.sleep(self.config.monitoring_interval)
                status = self.get_status()
                logger.debug(f"Swarm status: {status}")
            except Exception as e:
                logger.error(f"Monitoring error: {e}")
    
    def get_status(self) -> dict:
        """Get swarm status."""
        agent_statuses = [agent.get_status() for agent in self.agents.values()]
        
        return {
            'name': self.config.name,
            'total_agents': len(self.agents),
            'agents_by_state': {
                state.name: len(self.get_agents_by_state(state))
                for state in AgentState
            },
            'agents': agent_statuses,
            'message_queue_size': self._message_queue.qsize(),
        }
    
    # ==================== Event Callbacks ====================
    
    def on_agent_join(self, callback: Callable[[BaseAgent], None]):
        """Set callback for when an agent joins."""
        self._on_agent_join = callback
    
    def on_agent_leave(self, callback: Callable[[BaseAgent], None]):
        """Set callback for when an agent leaves."""
        self._on_agent_leave = callback
    
    def on_message(self, callback: Callable[[Message], None]):
        """Set callback for message events."""
        self._on_message = callback
    
    def __repr__(self) -> str:
        return f"Swarm({self.config.name}, {len(self.agents)} agents)"
