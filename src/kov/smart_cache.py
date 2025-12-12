import time
import hashlib
import json
from typing import Dict, Any, Optional, Tuple
from enum import Enum
from pathlib import Path
from dataclasses import dataclass


class CacheStrategy(Enum):
    NO_CACHE = "no_cache"           # Never cache (dangerous operations)
    SHORT_TERM = "short_term"       # 30 seconds (dynamic data)
    MEDIUM_TERM = "medium_term"     # 5 minutes (file operations)
    LONG_TERM = "long_term"         # 1 hour (static data)
    PERSISTENT = "persistent"       # Until file changes (file content)


@dataclass
class CacheEntry:
    value: Any
    timestamp: float
    strategy: CacheStrategy
    dependencies: list[str]  # File paths to watch for changes
    access_count: int = 0
    
    def is_expired(self) -> bool:
        """Check if cache entry is expired based on strategy."""
        now = time.time()
        age = now - self.timestamp
        
        ttl_map = {
            CacheStrategy.SHORT_TERM: 30,      # 30 seconds
            CacheStrategy.MEDIUM_TERM: 300,    # 5 minutes  
            CacheStrategy.LONG_TERM: 3600,     # 1 hour
            CacheStrategy.PERSISTENT: float('inf')  # Never expires by time
        }
        
        return age > ttl_map.get(self.strategy, 0)
    
    def is_invalidated(self) -> bool:
        """Check if cache is invalidated by file changes."""
        if not self.dependencies:
            return False
            
        for file_path in self.dependencies:
            path = Path(file_path)
            if path.exists():
                # Check if file was modified after cache entry
                if path.stat().st_mtime > self.timestamp:
                    return True
            else:
                # File was deleted, invalidate cache
                return True
        
        return False


class SmartCache:
    """Intelligent caching system with multiple strategies."""
    
    def __init__(self):
        self._cache: Dict[str, CacheEntry] = {}
        self._stats = {
            'hits': 0,
            'misses': 0,
            'invalidations': 0,
            'evictions': 0
        }
    
    def _generate_key(self, tool_name: str, params: Dict[str, Any]) -> str:
        """Generate cache key from tool name and parameters."""
        # Sort params for consistent keys
        sorted_params = json.dumps(params, sort_keys=True, default=str)
        key_data = f"{tool_name}:{sorted_params}"
        return hashlib.md5(key_data.encode()).hexdigest()
    
    def _determine_strategy(self, tool_name: str, params: Dict[str, Any]) -> Tuple[CacheStrategy, list[str]]:
        """Determine caching strategy and dependencies for a tool."""
        dependencies = []
        
        # Tool-specific caching strategies
        if tool_name == "get_current_time":
            return CacheStrategy.SHORT_TERM, []
        
        elif tool_name == "get_working_directory":
            return CacheStrategy.MEDIUM_TERM, []
        
        elif tool_name == "read_file":
            file_path = params.get("file_path", "")
            if file_path:
                dependencies = [file_path]
            return CacheStrategy.PERSISTENT, dependencies
        
        elif tool_name == "list_directory":
            dir_path = params.get("directory_path", "")
            if dir_path:
                dependencies = [dir_path]
            return CacheStrategy.MEDIUM_TERM, dependencies
        
        elif tool_name == "execute_command":
            # Commands are never cached (could have side effects)
            return CacheStrategy.NO_CACHE, []
        
        elif tool_name == "write_file":
            # Write operations are never cached
            return CacheStrategy.NO_CACHE, []
        
        elif tool_name == "get_available_tools":
            return CacheStrategy.LONG_TERM, []
        
        else:
            # Default: medium-term caching
            return CacheStrategy.MEDIUM_TERM, []
    
    def get(self, tool_name: str, params: Dict[str, Any]) -> Optional[Any]:
        """Get cached result if valid."""
        strategy, _ = self._determine_strategy(tool_name, params)
        
        if strategy == CacheStrategy.NO_CACHE:
            return None
        
        key = self._generate_key(tool_name, params)
        entry = self._cache.get(key)
        
        if not entry:
            self._stats['misses'] += 1
            return None
        
        # Check if expired or invalidated
        if entry.is_expired() or entry.is_invalidated():
            del self._cache[key]
            self._stats['invalidations'] += 1
            self._stats['misses'] += 1
            return None
        
        # Cache hit
        entry.access_count += 1
        self._stats['hits'] += 1
        return entry.value
    
    def set(self, tool_name: str, params: Dict[str, Any], value: Any) -> None:
        """Cache a result with appropriate strategy."""
        strategy, dependencies = self._determine_strategy(tool_name, params)
        
        if strategy == CacheStrategy.NO_CACHE:
            return
        
        key = self._generate_key(tool_name, params)
        
        entry = CacheEntry(
            value=value,
            timestamp=time.time(),
            strategy=strategy,
            dependencies=dependencies
        )
        
        self._cache[key] = entry
        
        # Evict old entries if cache is getting large
        if len(self._cache) > 1000:
            self._evict_old_entries()
    
    def invalidate_file(self, file_path: str) -> int:
        """Invalidate all cache entries that depend on a file."""
        invalidated = 0
        keys_to_remove = []
        
        for key, entry in self._cache.items():
            if file_path in entry.dependencies:
                keys_to_remove.append(key)
                invalidated += 1
        
        for key in keys_to_remove:
            del self._cache[key]
        
        self._stats['invalidations'] += invalidated
        return invalidated
    
    def _evict_old_entries(self) -> None:
        """Evict least recently used entries."""
        # Sort by access count and timestamp
        sorted_entries = sorted(
            self._cache.items(),
            key=lambda x: (x[1].access_count, x[1].timestamp)
        )
        
        # Remove oldest 20% of entries
        to_remove = len(sorted_entries) // 5
        for key, _ in sorted_entries[:to_remove]:
            del self._cache[key]
            self._stats['evictions'] += 1
    
    def clear(self) -> None:
        """Clear all cache entries."""
        self._cache.clear()
    
    def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics."""
        total_requests = self._stats['hits'] + self._stats['misses']
        hit_rate = (self._stats['hits'] / total_requests * 100) if total_requests > 0 else 0
        
        return {
            **self._stats,
            'total_entries': len(self._cache),
            'hit_rate_percent': round(hit_rate, 1),
            'total_requests': total_requests
        }
    
    def get_cache_info(self) -> Dict[str, Any]:
        """Get detailed cache information."""
        strategies = {}
        for entry in self._cache.values():
            strategy = entry.strategy.value
            strategies[strategy] = strategies.get(strategy, 0) + 1
        
        return {
            'stats': self.get_stats(),
            'strategies': strategies,
            'sample_entries': [
                {
                    'strategy': entry.strategy.value,
                    'age_seconds': round(time.time() - entry.timestamp, 1),
                    'access_count': entry.access_count,
                    'dependencies': entry.dependencies
                }
                for entry in list(self._cache.values())[:5]
            ]
        }
