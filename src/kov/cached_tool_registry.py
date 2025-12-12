import asyncio
from typing import Dict, Type, Any, Union
from pydantic import BaseModel, ValidationError
from dataclasses import dataclass
from enum import Enum
from .smart_cache import SmartCache


class RiskLevel(Enum):
    SAFE = "safe"
    MODERATE = "moderate"
    DANGEROUS = "dangerous"


@dataclass
class TypedTool:
    name: str
    description: str
    params_model: Type[BaseModel]
    risk_level: RiskLevel
    handler: Union[callable, callable]
    timeout: float = 30.0
    
    def get_json_schema(self) -> Dict:
        """Generate JSON schema from Pydantic model."""
        return {
            "type": "object",
            "properties": self.params_model.schema()["properties"],
            "required": self.params_model.schema().get("required", [])
        }
    
    async def execute_typed(self, **kwargs) -> Any:
        """Execute tool with type validation."""
        try:
            # Validate parameters using Pydantic
            validated_params = self.params_model(**kwargs)
            
            # Execute handler
            if asyncio.iscoroutinefunction(self.handler):
                return await asyncio.wait_for(
                    self.handler(validated_params),
                    timeout=self.timeout
                )
            else:
                loop = asyncio.get_event_loop()
                return await asyncio.wait_for(
                    loop.run_in_executor(None, lambda: self.handler(validated_params)),
                    timeout=self.timeout
                )
                
        except ValidationError as e:
            # Return user-friendly validation errors
            errors = []
            for error in e.errors():
                field = error['loc'][0] if error['loc'] else 'parameter'
                msg = error['msg']
                errors.append(f"{field}: {msg}")
            return f"Parameter validation failed:\n" + "\n".join(errors)
        
        except asyncio.TimeoutError:
            return f"Tool '{self.name}' timed out after {self.timeout}s"
        
        except Exception as e:
            return f"Tool execution error: {str(e)}"


class CachedToolRegistry:
    """Type-safe tool registry with intelligent caching."""
    
    def __init__(self):
        self.tools: Dict[str, TypedTool] = {}
        self.cache = SmartCache()
    
    def register(self, tool: TypedTool):
        """Register a type-safe tool."""
        self.tools[tool.name] = tool
    
    def get(self, name: str) -> TypedTool:
        """Get tool by name."""
        return self.tools.get(name)
    
    def get_schema(self, name: str) -> Dict:
        """Get JSON schema for tool parameters."""
        tool = self.get(name)
        return tool.get_json_schema() if tool else {}
    
    def validate_params(self, name: str, params: Dict) -> tuple[bool, str]:
        """Validate parameters without executing."""
        tool = self.get(name)
        if not tool:
            return False, f"Tool '{name}' not found"
        
        try:
            tool.params_model(**params)
            return True, "Valid"
        except ValidationError as e:
            errors = []
            for error in e.errors():
                field = error['loc'][0] if error['loc'] else 'parameter'
                msg = error['msg']
                errors.append(f"{field}: {msg}")
            return False, "\n".join(errors)
    
    async def execute(self, name: str, arguments: Dict[str, Any]) -> Any:
        """Execute tool with intelligent caching."""
        tool = self.get(name)
        if not tool:
            return f"Tool '{name}' not found"
        
        # Check cache first
        cached_result = self.cache.get(name, arguments)
        if cached_result is not None:
            return cached_result
        
        # Execute with type validation
        try:
            # Validate parameters using Pydantic
            validated_params = tool.params_model(**arguments)
            
            # Execute handler
            if asyncio.iscoroutinefunction(tool.handler):
                result = await asyncio.wait_for(
                    tool.handler(validated_params),
                    timeout=tool.timeout
                )
            else:
                loop = asyncio.get_event_loop()
                result = await asyncio.wait_for(
                    loop.run_in_executor(None, lambda: tool.handler(validated_params)),
                    timeout=tool.timeout
                )
            
            # Cache the result
            self.cache.set(name, arguments, result)
            
            return result
                
        except ValidationError as e:
            # Return user-friendly validation errors
            errors = []
            for error in e.errors():
                field = error['loc'][0] if error['loc'] else 'parameter'
                msg = error['msg']
                errors.append(f"{field}: {msg}")
            return f"Parameter validation failed:\n" + "\n".join(errors)
        
        except asyncio.TimeoutError:
            return f"Tool '{name}' timed out after {tool.timeout}s"
        
        except Exception as e:
            return f"Tool execution error: {str(e)}"
    
    async def execute_batch(self, tool_calls: list[Dict]) -> list[Any]:
        """Execute multiple tools in parallel with intelligent caching."""
        tasks = []
        for call in tool_calls:
            # Pre-validate before creating task
            is_valid, error_msg = self.validate_params(call['name'], call.get('arguments', {}))
            if not is_valid:
                tasks.append(asyncio.create_task(asyncio.coroutine(lambda: f"Validation error: {error_msg}")()))
            else:
                task = self.execute(call['name'], call.get('arguments', {}))
                tasks.append(task)
        
        return await asyncio.gather(*tasks, return_exceptions=True)
    
    def invalidate_file_cache(self, file_path: str) -> int:
        """Invalidate cache entries that depend on a file."""
        return self.cache.invalidate_file(file_path)
    
    def get_cache_stats(self) -> Dict[str, Any]:
        """Get cache performance statistics."""
        return self.cache.get_stats()
    
    def get_cache_info(self) -> Dict[str, Any]:
        """Get detailed cache information."""
        return self.cache.get_cache_info()
    
    def clear_cache(self) -> None:
        """Clear all cached results."""
        self.cache.clear()
    
    def get_all_schemas(self) -> Dict[str, Dict]:
        """Get all tool schemas for LLM."""
        return {name: tool.get_json_schema() for name, tool in self.tools.items()}
