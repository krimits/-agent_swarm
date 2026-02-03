"""Coordinator agent that orchestrates task distribution."""

from typing import Any, Dict, List, Optional
import asyncio
import logging

from ..core.agent import BaseAgent, AgentConfig
from ..core.message import Message, MessageType


logger = logging.getLogger(__name__)


class CoordinatorAgent(BaseAgent):
    """
    Coordinator agent responsible for:
    - Analyzing incoming tasks
    - Breaking down complex tasks
    - Assigning subtasks to appropriate workers
    - Aggregating results
    - Handling errors and retries
    """
    
    def __init__(
        self,
        name: str = "Coordinator",
        description: str = "Task coordination and orchestration",
        max_workers: int = 10
    ):
        config = AgentConfig(
            name=name,
            description=description,
            capabilities=['coordination', 'task_decomposition', 'workflow_management'],
            max_concurrent_tasks=5,
        )
        super().__init__(config)
        
        self.max_workers = max_workers
        self.active_workflows: Dict[str, dict] = {}
        self.worker_capabilities: Dict[str, List[str]] = {}
        
        # Task tracking
        self.pending_results: Dict[str, asyncio.Future] = {}
    
    def get_capabilities(self) -> List[str]:
        return ['coordination', 'planning', 'task_assignment', 'result_aggregation']
    
    async def process_task(self, task: dict) -> Any:
        """Process a coordination task."""
        task_type = task.get('type', 'simple')
        
        if task_type == 'simple':
            return await self._handle_simple_task(task)
        
        elif task_type == 'complex':
            return await self._handle_complex_task(task)
        
        elif task_type == 'workflow':
            return await self._handle_workflow(task)
        
        elif task_type == 'map_reduce':
            return await self._handle_map_reduce(task)
        
        else:
            return await self._handle_simple_task(task)
    
    async def _handle_simple_task(self, task: dict) -> dict:
        """Handle a simple task assignment."""
        target_capability = task.get('capability')
        task_content = task.get('content', task)
        
        # Find appropriate worker
        worker_id = await self._find_worker(target_capability)
        if not worker_id:
            return {'error': f'No worker with capability {target_capability} available'}
        
        # Send task and wait for result
        result = await self._delegate_and_wait(worker_id, task_content)
        return result
    
    async def _handle_complex_task(self, task: dict) -> dict:
        """Handle a complex task by decomposing it."""
        # Decompose the task
        subtasks = self._decompose_task(task)
        
        # Execute subtasks in parallel where possible
        results = await self._execute_subtasks(subtasks)
        
        # Aggregate results
        return self._aggregate_results(results, task)
    
    async def _handle_workflow(self, task: dict) -> dict:
        """Handle a workflow with dependencies."""
        steps = task.get('steps', [])
        results = {}
        
        for i, step in enumerate(steps):
            # Resolve dependencies
            step_task = self._resolve_dependencies(step, results)
            
            # Execute step
            capability = step.get('capability')
            worker_id = await self._find_worker(capability)
            
            if not worker_id:
                return {'error': f'Step {i}: No worker with capability {capability}'}
            
            result = await self._delegate_and_wait(worker_id, step_task)
            results[f'step_{i}'] = result
            
            if result.get('status') == 'failed':
                return {
                    'error': f'Workflow failed at step {i}',
                    'step_results': results
                }
        
        return {'status': 'completed', 'results': results}
    
    async def _handle_map_reduce(self, task: dict) -> dict:
        """Handle map-reduce style parallel processing."""
        items = task.get('items', [])
        map_capability = task.get('map_capability')
        reduce_capability = task.get('reduce_capability')
        
        # Map phase
        map_tasks = [
            {'type': 'map', 'item': item, 'instruction': task.get('map_instruction')}
            for item in items
        ]
        
        map_results = await self._execute_subtasks(map_tasks, capability=map_capability)
        
        # Reduce phase
        reduce_task = {
            'type': 'reduce',
            'items': map_results,
            'instruction': task.get('reduce_instruction')
        }
        
        reduce_worker = await self._find_worker(reduce_capability)
        final_result = await self._delegate_and_wait(reduce_worker, reduce_task)
        
        return {
            'map_results': map_results,
            'final_result': final_result
        }
    
    def _decompose_task(self, task: dict) -> List[dict]:
        """Decompose a complex task into subtasks."""
        # Simple decomposition strategy
        subtasks = task.get('subtasks', [])
        if subtasks:
            return subtasks
        
        # Auto-decompose based on content
        content = task.get('content', task)
        if isinstance(content, dict) and 'parts' in content:
            return [
                {'capability': task.get('capability'), 'content': part}
                for part in content['parts']
            ]
        
        # Single subtask
        return [{'capability': task.get('capability'), 'content': content}]
    
    async def _execute_subtasks(
        self,
        subtasks: List[dict],
        capability: Optional[str] = None
    ) -> List[dict]:
        """Execute multiple subtasks in parallel."""
        async def execute_one(subtask: dict) -> dict:
            cap = subtask.get('capability', capability)
            worker_id = await self._find_worker(cap)
            
            if not worker_id:
                return {'error': f'No worker with capability {cap}'}
            
            return await self._delegate_and_wait(worker_id, subtask.get('content', subtask))
        
        # Execute all in parallel
        results = await asyncio.gather(
            *[execute_one(st) for st in subtasks],
            return_exceptions=True
        )
        
        # Convert exceptions to error dicts
        return [
            {'error': str(r)} if isinstance(r, Exception) else r
            for r in results
        ]
    
    def _resolve_dependencies(self, step: dict, previous_results: dict) -> dict:
        """Resolve any dependencies in a step using previous results."""
        step = step.copy()
        content = step.get('content', {})
        
        if isinstance(content, dict):
            deps = content.get('depends_on', [])
            resolved = {dep: previous_results.get(dep) for dep in deps}
            content['dependencies'] = resolved
        
        return step
    
    def _aggregate_results(self, results: List[dict], original_task: dict) -> dict:
        """Aggregate results from subtasks."""
        strategy = original_task.get('aggregate_strategy', 'list')
        
        if strategy == 'list':
            return {'results': results}
        
        elif strategy == 'merge':
            merged = {}
            for r in results:
                if isinstance(r, dict):
                    merged.update(r)
            return merged
        
        elif strategy == 'first_success':
            for r in results:
                if 'error' not in r:
                    return r
            return {'error': 'All subtasks failed', 'results': results}
        
        return {'results': results}
    
    async def _find_worker(self, capability: Optional[str] = None) -> Optional[str]:
        """Find an available worker with the given capability."""
        # This would query the swarm for available workers
        # For now, broadcast a discovery message
        
        if not capability:
            return None
        
        # Create a future to wait for response
        discovery_id = f"discover_{capability}_{asyncio.get_event_loop().time()}"
        future = asyncio.Future()
        self.pending_results[discovery_id] = future
        
        # Broadcast discovery request
        await self.broadcast(
            content={
                'type': 'discovery',
                'capability': capability,
                'request_id': discovery_id
            },
            msg_type=MessageType.QUERY,
            priority=2
        )
        
        try:
            # Wait for response with timeout
            response = await asyncio.wait_for(future, timeout=5.0)
            return response.get('agent_id')
        except asyncio.TimeoutError:
            return None
        finally:
            self.pending_results.pop(discovery_id, None)
    
    async def _delegate_and_wait(self, worker_id: str, task: Any) -> dict:
        """Delegate a task to a worker and wait for result."""
        task_id = f"task_{asyncio.get_event_loop().time()}_{id(task)}"
        future = asyncio.Future()
        self.pending_results[task_id] = future
        
        # Send task
        await self.send_to(
            recipient_id=worker_id,
            content=task,
            msg_type=MessageType.TASK,
            priority=3
        )
        
        try:
            # Wait for result
            result = await asyncio.wait_for(future, timeout=300.0)
            return result
        except asyncio.TimeoutError:
            return {'error': 'Task timed out', 'task_id': task_id}
        finally:
            self.pending_results.pop(task_id, None)
    
    async def _handle_result_message(self, message: Message):
        """Handle incoming result messages."""
        content = message.content
        task_id = content.get('task_id')
        
        if task_id and task_id in self.pending_results:
            future = self.pending_results[task_id]
            if not future.done():
                future.set_result(content)
    
    def _register_default_handlers(self):
        """Register default message handlers."""
        super()._register_default_handlers()
        self.on(MessageType.RESULT, self._handle_result_message)
        self.on(MessageType.RESPONSE, self._handle_result_message)
