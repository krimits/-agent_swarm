"""Shared memory system for the swarm."""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Callable
import asyncio
import json
import logging


logger = logging.getLogger(__name__)


@dataclass
class MemoryEntry:
    """A single entry in shared memory."""
    key: str
    value: Any
    created_by: str
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    ttl: Optional[int] = None  # Time to live in seconds
    metadata: Dict = field(default_factory=dict)
    access_count: int = 0
    
    def is_expired(self) -> bool:
        """Check if this entry has expired."""
        if self.ttl is None:
            return False
        age = (datetime.now() - self.created_at).total_seconds()
        return age > self.ttl
    
    def touch(self):
        """Update access timestamp and count."""
        self.updated_at = datetime.now()
        self.access_count += 1
    
    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            'key': self.key,
            'value': self.value,
            'created_by': self.created_by,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat(),
            'ttl': self.ttl,
            'metadata': self.metadata,
            'access_count': self.access_count,
        }


class SharedMemory:
    """Shared memory accessible by all agents in the swarm."""
    
    def __init__(self, max_size: int = 10000, cleanup_interval: float = 60.0):
        self._store: Dict[str, MemoryEntry] = {}
        self._max_size = max_size
        self._cleanup_interval = cleanup_interval
        self._lock = asyncio.Lock()
        self._running = False
        self._cleanup_task: Optional[asyncio.Task] = None
        
        # Event callbacks
        self._on_set: Optional[Callable] = None
        self._on_delete: Optional[Callable] = None
        self._on_expire: Optional[Callable] = None
    
    async def start(self):
        """Start the memory system."""
        self._running = True
        self._cleanup_task = asyncio.create_task(self._cleanup_loop())
        logger.info("Shared memory started")
    
    async def stop(self):
        """Stop the memory system."""
        self._running = False
        if self._cleanup_task:
            self._cleanup_task.cancel()
        logger.info("Shared memory stopped")
    
    # ==================== CRUD Operations ====================
    
    async def set(
        self,
        key: str,
        value: Any,
        created_by: str = "system",
        ttl: Optional[int] = None,
        metadata: Optional[Dict] = None
    ) -> MemoryEntry:
        """Set a value in shared memory."""
        async with self._lock:
            # Check size limit
            if len(self._store) >= self._max_size and key not in self._store:
                # Remove oldest entry
                self._remove_oldest()
            
            entry = MemoryEntry(
                key=key,
                value=value,
                created_by=created_by,
                ttl=ttl,
                metadata=metadata or {}
            )
            
            self._store[key] = entry
            
            if self._on_set:
                self._on_set(entry)
            
            return entry
    
    async def get(self, key: str, default: Any = None) -> Any:
        """Get a value from shared memory."""
        async with self._lock:
            entry = self._store.get(key)
            if entry is None:
                return default
            
            if entry.is_expired():
                del self._store[key]
                if self._on_expire:
                    self._on_expire(entry)
                return default
            
            entry.touch()
            return entry.value
    
    async def get_entry(self, key: str) -> Optional[MemoryEntry]:
        """Get the full memory entry including metadata."""
        async with self._lock:
            entry = self._store.get(key)
            if entry is None:
                return None
            
            if entry.is_expired():
                del self._store[key]
                if self._on_expire:
                    self._on_expire(entry)
                return None
            
            entry.touch()
            return entry
    
    async def delete(self, key: str) -> bool:
        """Delete a value from shared memory."""
        async with self._lock:
            entry = self._store.pop(key, None)
            if entry and self._on_delete:
                self._on_delete(entry)
            return entry is not None
    
    async def exists(self, key: str) -> bool:
        """Check if a key exists."""
        async with self._lock:
            entry = self._store.get(key)
            if entry is None:
                return False
            
            if entry.is_expired():
                del self._store[key]
                return False
            
            return True
    
    # ==================== Query Operations ====================
    
    async def keys(self, pattern: Optional[str] = None) -> List[str]:
        """Get all keys, optionally filtered by pattern."""
        async with self._lock:
            keys = list(self._store.keys())
            
            # Remove expired entries
            expired = [k for k in keys if self._store[k].is_expired()]
            for k in expired:
                entry = self._store.pop(k)
                if self._on_expire:
                    self._on_expire(entry)
            
            keys = [k for k in keys if k not in expired]
            
            if pattern:
                import fnmatch
                keys = [k for k in keys if fnmatch.fnmatch(k, pattern)]
            
            return keys
    
    async def search(
        self,
        predicate: Callable[[MemoryEntry], bool]
    ) -> List[MemoryEntry]:
        """Search for entries matching a predicate."""
        async with self._lock:
            results = []
            expired = []
            
            for key, entry in self._store.items():
                if entry.is_expired():
                    expired.append(key)
                    continue
                
                if predicate(entry):
                    entry.touch()
                    results.append(entry)
            
            # Clean up expired entries
            for k in expired:
                entry = self._store.pop(k)
                if self._on_expire:
                    self._on_expire(entry)
            
            return results
    
    async def get_by_creator(self, creator: str) -> List[MemoryEntry]:
        """Get all entries created by a specific agent."""
        return await self.search(lambda e: e.created_by == creator)
    
    async def get_recent(self, n: int = 10) -> List[MemoryEntry]:
        """Get the n most recently accessed entries."""
        async with self._lock:
            entries = [e for e in self._store.values() if not e.is_expired()]
            entries.sort(key=lambda e: e.updated_at, reverse=True)
            return entries[:n]
    
    async def get_popular(self, n: int = 10) -> List[MemoryEntry]:
        """Get the n most frequently accessed entries."""
        async with self._lock:
            entries = [e for e in self._store.values() if not e.is_expired()]
            entries.sort(key=lambda e: e.access_count, reverse=True)
            return entries[:n]
    
    # ==================== Batch Operations ====================
    
    async def mget(self, keys: List[str]) -> Dict[str, Any]:
        """Get multiple values."""
        results = {}
        for key in keys:
            value = await self.get(key)
            if value is not None:
                results[key] = value
        return results
    
    async def mset(self, items: Dict[str, Any], created_by: str = "system"):
        """Set multiple values."""
        for key, value in items.items():
            await self.set(key, value, created_by)
    
    async def clear(self):
        """Clear all memory."""
        async with self._lock:
            self._store.clear()
    
    async def size(self) -> int:
        """Get the number of entries."""
        async with self._lock:
            return len(self._store)
    
    # ==================== Maintenance ====================
    
    def _remove_oldest(self):
        """Remove the oldest entry (LRU eviction)."""
        if not self._store:
            return
        
        oldest = min(self._store.values(), key=lambda e: e.updated_at)
        del self._store[oldest.key]
    
    async def _cleanup_loop(self):
        """Periodic cleanup of expired entries."""
        while self._running:
            try:
                await asyncio.sleep(self._cleanup_interval)
                await self._cleanup_expired()
            except Exception as e:
                logger.error(f"Cleanup error: {e}")
    
    async def _cleanup_expired(self):
        """Remove all expired entries."""
        async with self._lock:
            expired = [
                key for key, entry in self._store.items()
                if entry.is_expired()
            ]
            
            for key in expired:
                entry = self._store.pop(key)
                if self._on_expire:
                    self._on_expire(entry)
            
            if expired:
                logger.debug(f"Cleaned up {len(expired)} expired entries")
    
    # ==================== Persistence ====================
    
    async def save(self, filepath: str):
        """Save memory to a JSON file."""
        async with self._lock:
            data = {
                key: entry.to_dict()
                for key, entry in self._store.items()
                if not entry.is_expired()
            }
            
            with open(filepath, 'w') as f:
                json.dump(data, f, indent=2, default=str)
    
    async def load(self, filepath: str):
        """Load memory from a JSON file."""
        import json
        
        with open(filepath, 'r') as f:
            data = json.load(f)
        
        async with self._lock:
            for key, entry_data in data.items():
                entry = MemoryEntry(
                    key=key,
                    value=entry_data['value'],
                    created_by=entry_data['created_by'],
                    created_at=datetime.fromisoformat(entry_data['created_at']),
                    updated_at=datetime.fromisoformat(entry_data['updated_at']),
                    ttl=entry_data.get('ttl'),
                    metadata=entry_data.get('metadata', {}),
                    access_count=entry_data.get('access_count', 0),
                )
                self._store[key] = entry
    
    # ==================== Event Callbacks ====================
    
    def on_set(self, callback: Callable):
        """Set callback for when a value is set."""
        self._on_set = callback
    
    def on_delete(self, callback: Callable):
        """Set callback for when a value is deleted."""
        self._on_delete = callback
    
    def on_expire(self, callback: Callable):
        """Set callback for when a value expires."""
        self._on_expire = callback
    
    def __repr__(self) -> str:
        return f"SharedMemory({len(self._store)} entries)"
