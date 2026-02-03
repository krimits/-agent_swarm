"""Example demonstrating shared memory and context management."""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from agent_swarm.memory import SharedMemory, ContextManager


async def main():
    """Demonstrate shared memory features."""
    print("=" * 60)
    print("Shared Memory Demo")
    print("=" * 60)
    
    # Initialize shared memory
    memory = SharedMemory(max_size=1000)
    await memory.start()
    print("\n✓ Shared memory started")
    
    # Set some values
    print("\n--- Setting Values ---")
    
    entry1 = await memory.set(
        key="config.api_url",
        value="https://api.example.com/v1",
        created_by="agent_1",
        metadata={'type': 'configuration', 'env': 'production'}
    )
    print(f"Set: {entry1.key} = {entry1.value}")
    
    entry2 = await memory.set(
        key="data.users",
        value=[{"id": 1, "name": "Alice"}, {"id": 2, "name": "Bob"}],
        created_by="agent_2",
        ttl=300  # 5 minute TTL
    )
    print(f"Set: {entry2.key} (TTL: {entry2.ttl}s)")
    
    entry3 = await memory.set(
        key="analysis.results",
        value={"accuracy": 0.95, "precision": 0.92},
        created_by="agent_3"
    )
    print(f"Set: {entry3.key} with analysis results")
    
    # Get values
    print("\n--- Getting Values ---")
    
    api_url = await memory.get("config.api_url")
    print(f"Got config.api_url: {api_url}")
    
    users = await memory.get("data.users")
    print(f"Got data.users: {len(users)} users")
    
    # Get with metadata
    entry = await memory.get_entry("config.api_url")
    print(f"\nFull entry for config.api_url:")
    print(f"  Created by: {entry.created_by}")
    print(f"  Created at: {entry.created_at}")
    print(f"  Access count: {entry.access_count}")
    print(f"  Metadata: {entry.metadata}")
    
    # Search
    print("\n--- Searching Memory ---")
    
    # Search by creator
    agent1_entries = await memory.get_by_creator("agent_1")
    print(f"Entries by agent_1: {len(agent1_entries)}")
    
    # Search by pattern
    config_keys = await memory.keys(pattern="config.*")
    print(f"Config keys: {config_keys}")
    
    # Custom search
    high_access = await memory.search(lambda e: e.access_count >= 1)
    print(f"Entries accessed at least once: {len(high_access)}")
    
    # Context Manager
    print("\n--- Context Manager Demo ---")
    
    context_mgr = ContextManager()
    
    # Create a conversation context
    ctx = await context_mgr.create_context(
        participants=["agent_1", "agent_2", "coordinator"],
        metadata={'topic': 'project_planning', 'priority': 'high'}
    )
    print(f"Created context: {ctx.context_id}")
    print(f"Participants: {ctx.participants}")
    
    # Add messages
    await context_mgr.add_message(ctx.context_id, "agent_1", "Let's plan the project", "text")
    await context_mgr.add_message(ctx.context_id, "agent_2", "I agree, what's the timeline?", "text")
    await context_mgr.add_message(ctx.context_id, "coordinator", "Timeline is 2 weeks", "text")
    
    # Get context
    ctx = await context_mgr.get_context(ctx.context_id)
    print(f"\nMessages in context:")
    for msg in ctx.get_history():
        print(f"  [{msg['sender']}]: {msg['content']}")
    
    # Get agent's contexts
    agent1_contexts = await context_mgr.get_agent_contexts("agent_1")
    print(f"\nAgent 1 participates in {len(agent1_contexts)} contexts")
    
    # Statistics
    print("\n--- Memory Statistics ---")
    print(f"Total entries: {await memory.size()}")
    print(f"Total contexts: {len(await context_mgr.list_contexts())}")
    
    # Cleanup
    print("\n--- Cleanup ---")
    await memory.delete("config.api_url")
    print("Deleted config.api_url")
    
    await context_mgr.delete_context(ctx.context_id)
    print(f"Deleted context")
    
    await memory.stop()
    print("✓ Shared memory stopped")
    
    print("\n" + "=" * 60)
    print("Demo completed!")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())
