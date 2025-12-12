from .cached_tool_registry import CachedToolRegistry, TypedTool, RiskLevel
from .pydantic_tools import (
    ReadFileParams, WriteFileParams, ListDirectoryParams, 
    ExecuteCommandParams, EmptyParams,
    typed_read_file, typed_write_file, typed_list_directory,
    typed_execute_command, typed_get_current_time, typed_get_working_directory
)


def register_cached_tools(registry: CachedToolRegistry):
    """Register all tools with intelligent caching."""
    
    registry.register(TypedTool(
        name="read_file",
        description="Read contents of a text file (cached until file changes)",
        params_model=ReadFileParams,
        risk_level=RiskLevel.SAFE,
        handler=typed_read_file,
        timeout=10.0
    ))
    
    registry.register(TypedTool(
        name="write_file",
        description="Write content to a file (invalidates related caches)",
        params_model=WriteFileParams,
        risk_level=RiskLevel.MODERATE,
        handler=lambda params: write_file_with_cache_invalidation(registry, params),
        timeout=15.0
    ))
    
    registry.register(TypedTool(
        name="list_directory",
        description="List files in directory (cached for 5 minutes)",
        params_model=ListDirectoryParams,
        risk_level=RiskLevel.SAFE,
        handler=typed_list_directory,
        timeout=20.0
    ))
    
    registry.register(TypedTool(
        name="execute_command",
        description="Execute shell command (never cached)",
        params_model=ExecuteCommandParams,
        risk_level=RiskLevel.DANGEROUS,
        handler=typed_execute_command,
        timeout=60.0
    ))
    
    registry.register(TypedTool(
        name="get_current_time",
        description="Get current date and time (cached for 30 seconds)",
        params_model=EmptyParams,
        risk_level=RiskLevel.SAFE,
        handler=typed_get_current_time,
        timeout=1.0
    ))
    
    registry.register(TypedTool(
        name="get_working_directory",
        description="Get current working directory (cached for 5 minutes)",
        params_model=EmptyParams,
        risk_level=RiskLevel.SAFE,
        handler=typed_get_working_directory,
        timeout=1.0
    ))
    
    registry.register(TypedTool(
        name="get_available_tools",
        description="List all available tools (cached for 1 hour)",
        params_model=EmptyParams,
        risk_level=RiskLevel.SAFE,
        handler=lambda params: get_available_tools_cached(registry),
        timeout=5.0
    ))
    
    registry.register(TypedTool(
        name="get_cache_stats",
        description="Get cache performance statistics",
        params_model=EmptyParams,
        risk_level=RiskLevel.SAFE,
        handler=lambda params: get_cache_stats_tool(registry),
        timeout=1.0
    ))


async def write_file_with_cache_invalidation(registry: CachedToolRegistry, params: WriteFileParams) -> str:
    """Write file and invalidate related cache entries."""
    # Execute the write operation
    result = await typed_write_file(params)
    
    # Invalidate cache entries that depend on this file
    invalidated = registry.invalidate_file_cache(params.file_path)
    
    if "Successfully" in result and invalidated > 0:
        result += f" (invalidated {invalidated} cache entries)"
    
    return result


def get_available_tools_cached(registry: CachedToolRegistry) -> str:
    """Get list of available tools with caching information."""
    tools_info = []
    for name, tool in registry.tools.items():
        # Get parameter info from Pydantic model
        schema = tool.get_json_schema()
        params = schema.get("properties", {})
        required = schema.get("required", [])
        
        param_info = []
        for param_name, param_schema in params.items():
            param_type = param_schema.get("type", "unknown")
            is_required = param_name in required
            req_marker = "*" if is_required else ""
            param_info.append(f"{param_name}{req_marker}: {param_type}")
        
        param_str = f"({', '.join(param_info)})" if param_info else "(no parameters)"
        tools_info.append(f"• {name}{param_str}: {tool.description}")
    
    # Add cache stats
    stats = registry.get_cache_stats()
    cache_info = f"\n\nCache Performance: {stats['hit_rate_percent']}% hit rate, {stats['total_entries']} entries"
    
    return "Available tools:\n" + "\n".join(tools_info) + cache_info


def get_cache_stats_tool(registry: CachedToolRegistry) -> str:
    """Get detailed cache statistics."""
    info = registry.get_cache_info()
    stats = info['stats']
    strategies = info['strategies']
    
    result = f"""Cache Statistics:
• Hit Rate: {stats['hit_rate_percent']}%
• Total Requests: {stats['total_requests']}
• Cache Hits: {stats['hits']}
• Cache Misses: {stats['misses']}
• Invalidations: {stats['invalidations']}
• Evictions: {stats['evictions']}
• Total Entries: {stats['total_entries']}

Cache Strategies in Use:
"""
    
    for strategy, count in strategies.items():
        result += f"• {strategy}: {count} entries\n"
    
    if info['sample_entries']:
        result += "\nSample Cache Entries:\n"
        for entry in info['sample_entries']:
            result += f"• {entry['strategy']}: {entry['age_seconds']}s old, accessed {entry['access_count']} times\n"
    
    return result
