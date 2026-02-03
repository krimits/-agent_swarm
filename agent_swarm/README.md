# Agent Swarm Framework

A modular, extensible multi-agent framework for building collaborative AI systems.

## 🚀 Quick Start

```python
import asyncio
from agent_swarm import Swarm, CoordinatorAgent, CoderAgent

async def main():
    # Create swarm
    swarm = Swarm()
    await swarm.start()
    
    # Add agents
    coordinator = CoordinatorAgent()
    coder = CoderAgent(languages=['python'])
    
    await swarm.add_agent(coordinator)
    await swarm.add_agent(coder)
    
    # Submit task
    await swarm.submit_task({
        'type': 'generate',
        'requirements': 'Create a fibonacci function',
        'language': 'python'
    }, capability='code_generation')
    
    await asyncio.sleep(2)
    await swarm.stop()

asyncio.run(main())
```

## 📁 Architecture

```
agent_swarm/
├── core/              # Core framework components
│   ├── agent.py       # Base agent class
│   ├── message.py     # Message system
│   └── swarm.py       # Swarm orchestrator
├── agents/            # Specialized agent implementations
│   ├── coordinator.py # Task coordination
│   ├── coder.py       # Code generation/review
│   ├── researcher.py  # Information gathering
│   └── analyst.py     # Data analysis
├── communication/     # Communication layer
│   └── bus.py         # Message bus (pub/sub)
├── memory/            # Memory and context
│   ├── shared_memory.py
│   └── context.py
└── examples/          # Usage examples
```

## 🧩 Components

### Core Components

#### BaseAgent
The foundation for all agents:
- Async task processing
- Message handling with priority queue
- State management (IDLE, BUSY, ERROR, STOPPED)
- Configurable heartbeat and timeouts

#### Swarm
Orchestrates multiple agents:
- Agent lifecycle management
- Task distribution with load balancing
- Message routing (direct/broadcast)
- Monitoring and status tracking

#### Message System
Type-safe communication:
- `TASK` - Task assignment
- `RESULT` - Task completion
- `QUERY/RESPONSE` - Request/response
- `BROADCAST` - Mass communication
- `HEARTBEAT` - Health checks

### Specialized Agents

| Agent | Capabilities |
|-------|-------------|
| `CoordinatorAgent` | Task decomposition, workflow management, result aggregation |
| `CoderAgent` | Code generation, review, refactoring, debugging |
| `ResearcherAgent` | Information gathering, fact-checking, summarization |
| `AnalystAgent` | Data analysis, statistics, forecasting, sentiment analysis |

### Memory Systems

#### SharedMemory
Distributed key-value store:
```python
memory = SharedMemory()
await memory.set("key", value, created_by="agent_1", ttl=300)
value = await memory.get("key")
```

#### ContextManager
Conversation context tracking:
```python
context_mgr = ContextManager()
ctx = await context_mgr.create_context(participants=["a1", "a2"])
await context_mgr.add_message(ctx.context_id, "a1", "Hello!")
```

## 📊 Load Balancing Strategies

- **round_robin** - Distribute tasks evenly
- **least_busy** - Send to agent with smallest queue
- **capability_match** - Route based on required capability

## 🔄 Workflow Patterns

### Simple Task
```python
await swarm.submit_task({
    'type': 'generate',
    'requirements': 'Create API endpoint'
}, capability='code_generation')
```

### Complex Task with Decomposition
```python
await swarm.submit_task({
    'type': 'complex',
    'subtasks': [
        {'capability': 'research', 'content': {...}},
        {'capability': 'coding', 'content': {...}},
    ]
}, target_agent=coordinator_id)
```

### Map-Reduce Pattern
```python
await swarm.submit_task({
    'type': 'map_reduce',
    'items': [item1, item2, item3],
    'map_capability': 'research',
    'reduce_capability': 'analysis'
}, target_agent=coordinator_id)
```

## 🛠️ Creating Custom Agents

```python
from agent_swarm import BaseAgent, AgentConfig

class MyAgent(BaseAgent):
    def __init__(self):
        config = AgentConfig(
            name="MyAgent",
            capabilities=['custom_capability'],
            max_concurrent_tasks=2
        )
        super().__init__(config)
    
    async def process_task(self, task: dict) -> Any:
        # Your task processing logic
        result = await self.do_work(task)
        return result
    
    def get_capabilities(self) -> List[str]:
        return ['custom_capability', 'another_capability']
```

## 📈 Monitoring

```python
# Get swarm status
status = swarm.get_status()
print(f"Agents: {status['total_agents']}")
print(f"By state: {status['agents_by_state']}")

# Agent status
for agent_status in status['agents']:
    print(f"{agent_status['name']}: {agent_status['state']}")
```

## 🔧 Configuration

### SwarmConfig
```python
SwarmConfig(
    name="MySwarm",
    max_agents=100,
    load_balancing="least_busy",
    enable_monitoring=True,
    monitoring_interval=10.0
)
```

### AgentConfig
```python
AgentConfig(
    name="AgentName",
    description="What this agent does",
    capabilities=['skill1', 'skill2'],
    max_concurrent_tasks=3,
    heartbeat_interval=30.0,
    timeout=300.0
)
```

## 📝 Examples

See `examples/` directory:
- `simple_swarm.py` - Basic swarm usage
- `coordinator_workflow.py` - Complex workflows
- `shared_memory_demo.py` - Memory and context

Run examples:
```bash
cd agent_swarm
python -m examples.simple_swarm
python -m examples.coordinator_workflow
python -m examples.shared_memory_demo
```

## 🧪 Testing

```bash
# Run all examples
python -m agent_swarm.examples.simple_swarm
python -m agent_swarm.examples.coordinator_workflow
python -m agent_swarm.examples.shared_memory_demo
```
"# -agent_swarm" 
