from typing import Dict, Callable, Any, List
from enum import Enum


class RiskLevel(Enum):
    SAFE = "safe"
    MODERATE = "moderate"
    DANGEROUS = "dangerous"


class Tool:
    def __init__(self, name: str, description: str, parameters: Dict, 
                 risk_level: RiskLevel, handler: Callable):
        self.name = name
        self.description = description
        self.parameters = parameters
        self.risk_level = risk_level
        self.handler = handler
    
    def to_ollama_format(self) -> Dict:
        """Convert tool to Ollama function calling format."""
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.parameters
            }
        }


class ToolRegistry:
    def __init__(self):
        self.tools: Dict[str, Tool] = {}
    
    def register(self, tool: Tool):
        """Register a new tool."""
        self.tools[tool.name] = tool
    
    def get(self, name: str) -> Tool:
        """Get tool by name."""
        return self.tools.get(name)
    
    def get_all_definitions(self) -> List[Dict]:
        """Get all tool definitions in Ollama format."""
        return [tool.to_ollama_format() for tool in self.tools.values()]
    
    def execute(self, name: str, arguments: Dict[str, Any]) -> Any:
        """Execute a tool with given arguments."""
        # Auto-correct common tool name mistakes
        name_corrections = {
            'list_dir': 'list_directory',
            'ls': 'list_directory',
            'cat': 'read_file',
            'exec': 'execute_command',
            'run': 'execute_command'
        }
        
        if name in name_corrections:
            name = name_corrections[name]
        
        tool = self.get(name)
        if not tool:
            raise ValueError(f"Tool '{name}' not found")
        
        # Auto-correct tool selection based on arguments
        arg_keys = set(arguments.keys())
        if 'content' in arg_keys and 'file_path' in arg_keys:
            tool = self.get('write_file')
        elif 'directory_path' in arg_keys and name != 'list_directory':
            tool = self.get('list_directory')
        elif 'file_path' in arg_keys and 'content' not in arg_keys and name != 'read_file':
            tool = self.get('read_file')
        
        # Fix parameter names for list_directory
        if tool.name == 'list_directory' and 'path' in arguments:
            arguments['directory_path'] = arguments.pop('path')
        
        return tool.handler(**arguments)
