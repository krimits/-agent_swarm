"""Simple example of using the Agent Swarm framework."""

import asyncio
import logging
import sys
from pathlib import Path

# Add parent to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

from agent_swarm import Swarm, SwarmConfig, CoordinatorAgent, CoderAgent, ResearcherAgent, AnalystAgent


async def main():
    """Run a simple swarm example."""
    print("=" * 60)
    print("Agent Swarm Demo")
    print("=" * 60)
    
    # Create swarm
    config = SwarmConfig(
        name="DemoSwarm",
        description="A simple demonstration swarm",
        load_balancing="least_busy",
    )
    swarm = Swarm(config)
    
    # Create agents
    coordinator = CoordinatorAgent(name="Coordinator")
    coder = CoderAgent(name="Coder1", languages=['python', 'javascript'])
    researcher = ResearcherAgent(name="Researcher1")
    analyst = AnalystAgent(name="Analyst1")
    
    # Start swarm
    await swarm.start()
    print(f"\n✓ Swarm '{config.name}' started")
    
    # Add agents to swarm
    await swarm.add_agent(coordinator)
    await swarm.add_agent(coder)
    await swarm.add_agent(researcher)
    await swarm.add_agent(analyst)
    
    print(f"✓ Added {len(swarm.agents)} agents to swarm")
    
    # Print agent info
    print("\n--- Agents in Swarm ---")
    for agent_id, agent in swarm.agents.items():
        print(f"  • {agent.config.name} ({agent_id})")
        print(f"    Capabilities: {', '.join(agent.get_capabilities()[:5])}...")
    
    # Example 1: Direct task submission
    print("\n--- Example 1: Code Generation Task ---")
    task_id = await swarm.submit_task({
        'type': 'generate',
        'requirements': 'Create a function to calculate fibonacci numbers',
        'language': 'python',
    }, capability='code_generation')
    print(f"Task submitted: {task_id}")
    
    # Wait a bit for processing
    await asyncio.sleep(1)
    
    # Example 2: Research task
    print("\n--- Example 2: Research Task ---")
    task_id = await swarm.submit_task({
        'type': 'search',
        'query': 'machine learning trends 2025',
        'num_results': 3,
    }, capability='research')
    print(f"Task submitted: {task_id}")
    
    await asyncio.sleep(1)
    
    # Example 3: Analysis task
    print("\n--- Example 3: Analysis Task ---")
    task_id = await swarm.submit_task({
        'type': 'analyze',
        'data': [10, 20, 30, 40, 50, 60, 70, 80, 90, 100],
        'analysis_type': 'descriptive',
    }, capability='data_analysis')
    print(f"Task submitted: {task_id}")
    
    await asyncio.sleep(1)
    
    # Get swarm status
    print("\n--- Swarm Status ---")
    status = swarm.get_status()
    print(f"Total agents: {status['total_agents']}")
    print(f"Agents by state: {status['agents_by_state']}")
    
    # Get agent statuses
    print("\n--- Agent Statuses ---")
    for agent_status in status['agents']:
        print(f"  {agent_status['name']}: {agent_status['state']}")
        print(f"    Queue: {agent_status['queue_size']}, Completed: {agent_status['completed_tasks']}")
    
    # Demonstrate broadcast
    print("\n--- Broadcasting Message ---")
    await swarm.broadcast(
        content={'message': 'Hello from swarm!', 'timestamp': '2025-01-01'},
        msg_type=1  # BROADCAST
    )
    print("Broadcast sent to all agents")
    
    # Wait for tasks to complete
    print("\n--- Waiting for tasks to complete ---")
    await asyncio.sleep(3)
    
    # Final status
    print("\n--- Final Agent Statuses ---")
    status = swarm.get_status()
    for agent_status in status['agents']:
        print(f"  {agent_status['name']}: {agent_status['state']}")
        print(f"    Total completed tasks: {agent_status['completed_tasks']}")
    
    # Stop swarm
    print("\n--- Stopping Swarm ---")
    await swarm.stop()
    print("✓ Swarm stopped")
    
    print("\n" + "=" * 60)
    print("Demo completed!")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())
