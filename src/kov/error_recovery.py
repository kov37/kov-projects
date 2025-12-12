import asyncio
import time
import random
from typing import Dict, Any, Optional, Callable
from enum import Enum
from dataclasses import dataclass


class RetryStrategy(Enum):
    NO_RETRY = "no_retry"           # Never retry (dangerous operations)
    SIMPLE = "simple"               # Fixed delay retry
    EXPONENTIAL = "exponential"     # Exponential backoff
    ADAPTIVE = "adaptive"           # Adaptive based on error type


@dataclass
class RetryConfig:
    strategy: RetryStrategy
    max_attempts: int = 3
    base_delay: float = 1.0         # Base delay in seconds
    max_delay: float = 60.0         # Maximum delay
    backoff_multiplier: float = 2.0 # Exponential multiplier
    jitter: bool = True             # Add random jitter


class ErrorRecovery:
    """Structured error recovery with tool-specific retry policies."""
    
    def __init__(self):
        self.retry_configs = self._get_default_configs()
        self.error_stats = {}
    
    def _get_default_configs(self) -> Dict[str, RetryConfig]:
        """Get default retry configurations for different tools."""
        return {
            # File operations - retry on transient errors
            "read_file": RetryConfig(
                strategy=RetryStrategy.EXPONENTIAL,
                max_attempts=3,
                base_delay=0.5,
                max_delay=5.0
            ),
            "write_file": RetryConfig(
                strategy=RetryStrategy.EXPONENTIAL, 
                max_attempts=2,
                base_delay=1.0,
                max_delay=10.0
            ),
            "list_directory": RetryConfig(
                strategy=RetryStrategy.SIMPLE,
                max_attempts=3,
                base_delay=0.5
            ),
            
            # Network operations - aggressive retry
            "web_search": RetryConfig(
                strategy=RetryStrategy.EXPONENTIAL,
                max_attempts=4,
                base_delay=2.0,
                max_delay=30.0
            ),
            "fetch_webpage": RetryConfig(
                strategy=RetryStrategy.EXPONENTIAL,
                max_attempts=3,
                base_delay=1.5,
                max_delay=20.0
            ),
            
            # System operations - limited retry
            "execute_command": RetryConfig(
                strategy=RetryStrategy.NO_RETRY,
                max_attempts=1
            ),
            
            # Safe operations - simple retry
            "get_current_time": RetryConfig(
                strategy=RetryStrategy.SIMPLE,
                max_attempts=2,
                base_delay=0.1
            ),
            "get_working_directory": RetryConfig(
                strategy=RetryStrategy.SIMPLE,
                max_attempts=2,
                base_delay=0.1
            ),
            "get_available_tools": RetryConfig(
                strategy=RetryStrategy.SIMPLE,
                max_attempts=2,
                base_delay=0.1
            ),
            "get_cache_stats": RetryConfig(
                strategy=RetryStrategy.SIMPLE,
                max_attempts=2,
                base_delay=0.1
            ),
        }
    
    def _is_retryable_error(self, error: Exception, tool_name: str) -> bool:
        """Determine if an error is retryable."""
        error_str = str(error).lower()
        
        # Never retry validation errors
        if "validation" in error_str or "parameter" in error_str:
            return False
        
        # Never retry permission errors
        if "permission" in error_str or "access denied" in error_str:
            return False
        
        # Retry transient errors
        transient_indicators = [
            "timeout", "connection", "network", "temporary", 
            "busy", "locked", "unavailable", "rate limit"
        ]
        
        return any(indicator in error_str for indicator in transient_indicators)
    
    def _calculate_delay(self, attempt: int, config: RetryConfig) -> float:
        """Calculate delay for retry attempt."""
        if config.strategy == RetryStrategy.NO_RETRY:
            return 0
        
        elif config.strategy == RetryStrategy.SIMPLE:
            delay = config.base_delay
        
        elif config.strategy == RetryStrategy.EXPONENTIAL:
            delay = config.base_delay * (config.backoff_multiplier ** (attempt - 1))
            delay = min(delay, config.max_delay)
        
        elif config.strategy == RetryStrategy.ADAPTIVE:
            # Adaptive based on recent error patterns
            error_rate = self._get_error_rate(config)
            delay = config.base_delay * (1 + error_rate)
            delay = min(delay, config.max_delay)
        
        else:
            delay = config.base_delay
        
        # Add jitter to prevent thundering herd
        if config.jitter and delay > 0:
            jitter = random.uniform(0.1, 0.3) * delay
            delay += jitter
        
        return delay
    
    def _get_error_rate(self, tool_name: str) -> float:
        """Get recent error rate for adaptive retry."""
        stats = self.error_stats.get(tool_name, {"errors": 0, "total": 0})
        if stats["total"] == 0:
            return 0.0
        return stats["errors"] / stats["total"]
    
    def _record_attempt(self, tool_name: str, success: bool):
        """Record attempt for statistics."""
        if tool_name not in self.error_stats:
            self.error_stats[tool_name] = {"errors": 0, "total": 0, "last_reset": time.time()}
        
        stats = self.error_stats[tool_name]
        stats["total"] += 1
        if not success:
            stats["errors"] += 1
        
        # Reset stats every hour
        if time.time() - stats["last_reset"] > 3600:
            stats["errors"] = 0
            stats["total"] = 0
            stats["last_reset"] = time.time()
    
    async def execute_with_retry(self, 
                                tool_name: str, 
                                execute_func: Callable,
                                *args, **kwargs) -> Any:
        """Execute function with structured retry logic."""
        
        config = self.retry_configs.get(tool_name, RetryConfig(RetryStrategy.SIMPLE))
        last_error = None
        
        for attempt in range(1, config.max_attempts + 1):
            try:
                # Execute the function
                if asyncio.iscoroutinefunction(execute_func):
                    result = await execute_func(*args, **kwargs)
                else:
                    result = execute_func(*args, **kwargs)
                
                # Success - record and return
                self._record_attempt(tool_name, success=True)
                return result
                
            except Exception as error:
                last_error = error
                self._record_attempt(tool_name, success=False)
                
                # Check if we should retry
                if attempt >= config.max_attempts:
                    break
                
                if not self._is_retryable_error(error, tool_name):
                    break
                
                # Calculate delay and wait
                delay = self._calculate_delay(attempt, config)
                if delay > 0:
                    await asyncio.sleep(delay)
        
        # All retries failed
        attempts_made = min(attempt, config.max_attempts)
        return f"Tool '{tool_name}' failed after {attempts_made} attempts. Last error: {str(last_error)}"
    
    def get_retry_stats(self) -> Dict[str, Any]:
        """Get retry statistics."""
        stats = {}
        for tool_name, data in self.error_stats.items():
            if data["total"] > 0:
                error_rate = data["errors"] / data["total"]
                stats[tool_name] = {
                    "total_attempts": data["total"],
                    "errors": data["errors"],
                    "error_rate": f"{error_rate:.1%}",
                    "config": self.retry_configs.get(tool_name, "default")
                }
        return stats
