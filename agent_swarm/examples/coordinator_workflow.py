"""Example of using the Coordinator agent for complex workflows."""

import asyncio
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

logging.basicConfig(level=logging.INFO)

from agent_swarm import Swarm, CoordinatorAgent, CoderAgent, ResearcherAgent, AnalystAgent


async def main():
    """Demonstrate coordinator-driven workflows."""
    print("=" * 60)
    print("Coordinator Workflow Demo")
    print("=" * 60)
    
    # Create swarm
    swarm = Swarm()
    await swarm.start()
    
    # Create and add agents
    coordinator = CoordinatorAgent(name="MainCoordinator")
    coder1 = CoderAgent(name="PythonExpert", languages=['python'])
    coder2 = CoderAgent(name="JSExpert", languages=['javascript'])
    researcher = ResearcherAgent(name="ResearchExpert")
    analyst = AnalystAgent(name="AnalysisExpert")
    
    await swarm.add_agent(coordinator)
    await swarm.add_agent(coder1)
    await swarm.add_agent(coder2)
    await swarm.add_agent(researcher)
    await swarm.add_agent(analyst)
    
    print(f"\n✓ Swarm initialized with {len(swarm.agents)} agents")
    
    # Example 1: Simple task routing
    print("\n--- Example 1: Simple Task Routing ---")
    print("Submitting code generation task...")
    
    await swarm.submit_task({
        'type': 'simple',
        'capability': 'code_generation',
        'content': {
            'type': 'generate',
            'requirements': 'Create a REST API endpoint',
            'language': 'python',
        }
    }, target_agent=coordinator.agent_id)
    
    await asyncio.sleep(2)
    
    # Example 2: Complex task with decomposition
    print("\n--- Example 2: Complex Task (Auto-decomposed) ---")
    print("Submitting complex analysis task...")
    
    await swarm.submit_task({
        'type': 'complex',
        'capability': 'data_analysis',
        'content': {
            'parts': [
                {'data': [1, 2, 3, 4, 5], 'type': 'statistics'},
                {'data': [10, 20, 30, 40, 50], 'type': 'trends'},
            ]
        },
        'aggregate_strategy': 'merge',
    }, target_agent=coordinator.agent_id)
    
    await asyncio.sleep(2)
    
    # Example 3: Workflow with dependencies
    print("\n--- Example 3: Workflow with Steps ---")
    print("Submitting multi-step workflow...")
    
    await swarm.submit_task({
        'type': 'workflow',
        'steps': [
            {
                'capability': 'research',
                'content': {'type': 'search', 'query': 'async programming patterns'}
            },
            {
                'capability': 'code_generation',
                'content': {
                    'type': 'generate',
                    'requirements': 'Implement async patterns found in research',
                    'language': 'python'
                },
                'depends_on': ['step_0']
            },
            {
                'capability': 'data_analysis',
                'content': {
                    'type': 'analyze',
                    'data': [{'complexity': 5}, {'complexity': 8}]
                },
                'depends_on': ['step_1']
            },
        ]
    }, target_agent=coordinator.agent_id)
    
    await asyncio.sleep(3)
    
    # Example 4: Map-Reduce pattern
    print("\n--- Example 4: Map-Reduce Pattern ---")
    print("Submitting map-reduce task...")
    
    await swarm.submit_task({
        'type': 'map_reduce',
        'items': ['feature1', 'feature2', 'feature3', 'feature4'],
        'map_capability': 'research',
        'map_instruction': 'Research each feature',
        'reduce_capability': 'data_analysis',
        'reduce_instruction': 'Analyze and prioritize features',
    }, target_agent=coordinator.agent_id)
    
    await asyncio.sleep(3)
    
    # Print final status
    print("\n--- Final Swarm Status ---")
    status = swarm.get_status()
    print(f"Total messages processed: {status['message_queue_size']}")
    
    for agent_status in status['agents']:
        agent = swarm.get_agent(agent_status['agent_id'])
        print(f"\n{agent_status['name']}:")
        print(f"  State: {agent_status['state']}")
        print(f"  Completed tasks: {agent_status['completed_tasks']}")
        print(f"  Active tasks: {agent_status['active_tasks']}")
    
    # Stop swarm
    print("\n--- Cleanup ---")
    await swarm.stop()
    print("✓ Swarm stopped")
    
    print("\n" + "=" * 60)
    print("Workflow demo completed!")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())
