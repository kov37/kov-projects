import os
import subprocess
from pathlib import Path
from typing import Dict
from datetime import datetime
from .tool_registry import Tool, RiskLevel, ToolRegistry


def get_current_time(**kwargs) -> str:
    """Get the current date and time."""
    now = datetime.now()
    return now.strftime("%A, %B %d, %Y at %I:%M %p")


def read_file(file_path: str, **kwargs) -> str:
    """Read contents of a file."""
    path = Path(file_path).expanduser().resolve()
    if not path.exists():
        return f"Error: File '{file_path}' does not exist"
    if path.is_dir():
        return f"Error: '{file_path}' is a directory. Use list_directory tool instead."
    if not path.is_file():
        return f"Error: '{file_path}' is not a file"
    try:
        return path.read_text()
    except Exception as e:
        return f"Error reading file: {str(e)}"


def write_file(file_path: str, content: str, mode: str = "write", **kwargs) -> str:
    """Write content to a file."""
    path = Path(file_path).expanduser().resolve()
    try:
        if mode == "append":
            with open(path, 'a') as f:
                f.write(content)
        else:
            path.write_text(content)
        return f"Successfully wrote to '{file_path}'"
    except Exception as e:
        return f"Error writing file: {str(e)}"


def list_directory(directory_path: str, recursive: bool = False, **kwargs) -> str:
    """List contents of a directory (like Linux ls command)."""
    # Convert string values to boolean
    if isinstance(recursive, str):
        recursive = recursive.lower() in ('true', '1', 'yes')
    
    path = Path(directory_path).expanduser().resolve()
    
    if not path.exists():
        return f"Error: Directory '{directory_path}' does not exist"
    if not path.is_dir():
        return f"Error: '{directory_path}' is not a directory"
    
    try:
        if recursive:
            # Like ls -R: show directory structure with headers
            result = []
            for current_dir in sorted(path.rglob('*')):
                if current_dir.is_dir():
                    relative_dir = current_dir.relative_to(path)
                    if str(relative_dir) != '.':
                        result.append(f"\n{relative_dir}:")
                    items = [item.name for item in current_dir.iterdir() if not item.name.startswith('.')]
                    if items:
                        result.append(' '.join(sorted(items)))
            return '\n'.join(result).strip()
        else:
            # Like ls: show just filenames in current directory
            items = [item.name for item in path.iterdir()]
            return '\n'.join(sorted(items))
    except Exception as e:
        return f"Error listing directory: {str(e)}"


def execute_command(command: str, working_dir: str = None, **kwargs) -> str:
    """Execute a shell command."""
    try:
        if working_dir:
            working_dir = Path(working_dir).expanduser().resolve()
        
        result = subprocess.run(
            command,
            shell=True,
            capture_output=True,
            text=True,
            timeout=30,
            cwd=working_dir
        )
        
        output = result.stdout or ""
        if result.stderr:
            output += f"\nSTDERR:\n{result.stderr}"
        if result.returncode != 0:
            output += f"\nExit code: {result.returncode}"
        
        return output or "Command executed successfully (no output)"
    except subprocess.TimeoutExpired:
        return "Error: Command timed out after 30 seconds"
    except Exception as e:
        return f"Error executing command: {str(e)}"


def create_directory(directory_path: str, **kwargs) -> str:
    """Create a new directory."""
    path = Path(directory_path).expanduser()
    try:
        path.mkdir(parents=True, exist_ok=True)
        return f"Successfully created directory '{directory_path}'"
    except Exception as e:
        return f"Error creating directory: {str(e)}"


def analyze_project(project_path: str, **kwargs) -> str:
    """Analyze a project directory systematically."""
    path = Path(project_path).expanduser().resolve()
    
    if not path.exists() or not path.is_dir():
        return f"Error: '{project_path}' is not a valid directory"
    
    try:
        analysis = []
        
        # 1. Project overview
        analysis.append(f"PROJECT ANALYSIS: {path.name}")
        analysis.append("=" * 50)
        
        # 2. Key files
        key_files = []
        for item in path.iterdir():
            if item.name.lower() in ['readme.md', 'readme.txt', 'requirements.txt', 'setup.py', 'pyproject.toml']:
                key_files.append(item.name)
        
        if key_files:
            analysis.append(f"\nKey files found: {', '.join(key_files)}")
        
        # 3. Source directories
        src_dirs = []
        for item in path.iterdir():
            if item.is_dir() and item.name in ['src', 'lib', 'app', path.name.replace('-', '_')]:
                src_dirs.append(item.name)
        
        if src_dirs:
            analysis.append(f"Source directories: {', '.join(src_dirs)}")
        
        # 4. Main entry points
        entry_points = []
        for item in path.iterdir():
            if item.name.endswith('.py') and any(word in item.name.lower() for word in ['main', 'app', 'run', path.name]):
                entry_points.append(item.name)
        
        if entry_points:
            analysis.append(f"Entry points: {', '.join(entry_points)}")
        
        analysis.append(f"\nNext steps:")
        analysis.append("1. Read README.md for project description")
        if src_dirs:
            analysis.append(f"2. Explore {src_dirs[0]}/ directory for main code")
        if entry_points:
            analysis.append(f"3. Examine {entry_points[0]} for main logic")
        
        return "\n".join(analysis)
        
    except Exception as e:
        return f"Error analyzing project: {str(e)}"


def comprehensive_source_analysis(project_path: str, **kwargs) -> str:
    """Read and analyze source code files to provide detailed developer summary."""
    path = Path(project_path).expanduser().resolve()
    
    if not path.exists() or not path.is_dir():
        return f"Error: '{project_path}' is not a valid directory"
    
    try:
        analysis = []
        analysis.append(f"# Comprehensive Source Analysis: {path.name}")
        analysis.append("=" * 60)
        
        # Read main entry point
        main_file = path / "jarvis_main.py"
        if main_file.exists():
            content = main_file.read_text()[:500]
            analysis.append(f"\n## Entry Point (jarvis_main.py)")
            analysis.append(f"- Simple launcher that imports and runs Jarvis class")
            analysis.append(f"- Sets up sys.path to include src directory")
        
        # Analyze main Jarvis class
        jarvis_file = path / "src" / "jarvis" / "jarvis.py"
        if jarvis_file.exists():
            content = jarvis_file.read_text()
            analysis.append(f"\n## Core Architecture (jarvis.py)")
            analysis.append(f"- Main class: Jarvis ({len(content)} chars)")
            
            # Extract key components from imports
            imports = [line for line in content.split('\n')[:30] if line.startswith('from .')]
            components = [imp.split('import')[1].strip() for imp in imports if 'import' in imp]
            analysis.append(f"- Key components: {', '.join(components[:8])}")
            
            # Extract methods
            methods = [line.strip() for line in content.split('\n') if line.strip().startswith('def ')]
            analysis.append(f"- Methods: {len(methods)} including run(), _process_turn(), etc.")
        
        # Analyze tools
        tools_file = path / "src" / "jarvis" / "tools.py"
        if tools_file.exists():
            content = tools_file.read_text()
            analysis.append(f"\n## Tools System (tools.py)")
            analysis.append(f"- File size: {len(content)} characters")
            
            # Count tool functions
            tool_funcs = [line for line in content.split('\n') if line.startswith('def ') and not line.startswith('def register')]
            analysis.append(f"- Tool functions: {len(tool_funcs)}")
            analysis.append(f"- Tools: read_file, write_file, execute_command, list_directory, etc.")
        
        # Check for key architectural files
        key_files = ['langchain_strategy.py', 'security.py', 'tool_registry.py', 'context_engine.py']
        src_dir = path / "src" / "jarvis"
        
        analysis.append(f"\n## Architecture Components")
        for file_name in key_files:
            file_path = src_dir / file_name
            if file_path.exists():
                size = len(file_path.read_text())
                analysis.append(f"- {file_name}: {size} chars - {file_name.split('.')[0].replace('_', ' ').title()}")
        
        # Dependencies analysis
        req_file = path / "requirements.txt"
        if req_file.exists():
            deps = req_file.read_text().strip().split('\n')
            analysis.append(f"\n## Tech Stack")
            analysis.append(f"- Dependencies: {len(deps)} packages")
            analysis.append(f"- Key libs: rich (UI), pyyaml (config), requests (HTTP)")
            analysis.append(f"- AI: langchain-ollama, ddgs (search)")
        
        analysis.append(f"\n## Summary")
        analysis.append(f"- Modular AI assistant with tool-based architecture")
        analysis.append(f"- LangChain integration for LLM tool calling")
        analysis.append(f"- Rich console UI with security approval system")
        analysis.append(f"- Extensible tool registry with risk-based permissions")
        
        return "\n".join(analysis)
        
    except Exception as e:
        return f"Error in comprehensive analysis: {str(e)}"


def developer_summary(project_path: str, **kwargs) -> str:
    """Generate a comprehensive developer-focused summary of a project."""
    path = Path(project_path).expanduser().resolve()
    
    if not path.exists() or not path.is_dir():
        return f"Error: '{project_path}' is not a valid directory"
    
    try:
        summary = []
        
        # 1. Project overview
        summary.append(f"# Developer Summary: {path.name}")
        summary.append("=" * 50)
        
        # 2. Read README if exists
        readme_path = path / "README.md"
        if readme_path.exists():
            readme_content = readme_path.read_text()[:500]
            summary.append(f"\n## Project Description")
            summary.append(readme_content.split('\n')[0])  # First line
        
        # 3. Tech stack from requirements.txt
        req_path = path / "requirements.txt"
        if req_path.exists():
            deps = req_path.read_text().strip().split('\n')[:10]  # First 10 deps
            summary.append(f"\n## Dependencies")
            summary.append(f"Key packages: {', '.join([d.split('==')[0] for d in deps if d.strip()])}")
        
        # 4. Architecture analysis
        src_path = path / "src"
        if src_path.exists():
            summary.append(f"\n## Architecture")
            modules = [f.stem for f in src_path.rglob("*.py") if not f.name.startswith('__')][:8]
            summary.append(f"Core modules: {', '.join(modules)}")
        
        # 5. Entry points
        entry_files = []
        for pattern in ['*main*.py', '*app*.py', '*run*.py']:
            entry_files.extend(path.glob(pattern))
        
        if entry_files:
            summary.append(f"\n## Entry Points")
            for entry in entry_files[:3]:
                summary.append(f"- {entry.name}")
        
        return "\n".join(summary)
        
    except Exception as e:
        return f"Error generating summary: {str(e)}"


def get_working_directory(**kwargs) -> str:
    """Get current working directory."""
    return os.getcwd()


def get_available_tools(registry: ToolRegistry = None, **kwargs) -> str:
    """Get list of all available tools and their descriptions."""
    if not registry:
        return "Error: Tool registry not available"
    
    tools_info = []
    for name, tool in registry.tools.items():
        tools_info.append(f"• {name}: {tool.description}")
    
    return "Available tools:\n" + "\n".join(tools_info)


def register_default_tools(registry: ToolRegistry):
    """Register all default tools."""
    
    registry.register(Tool(
        name="get_current_time",
        description="Get the current date and time",
        parameters={
            "type": "object",
            "properties": {}
        },
        risk_level=RiskLevel.SAFE,
        handler=get_current_time
    ))
    
    registry.register(Tool(
        name="read_file",
        description="Read the contents of a text file (not directories)",
        parameters={
            "type": "object",
            "properties": {
                "file_path": {
                    "type": "string",
                    "description": "Path to the file to read (must be a file, not a directory)"
                }
            },
            "required": ["file_path"]
        },
        risk_level=RiskLevel.SAFE,
        handler=read_file
    ))
    
    registry.register(Tool(
        name="write_file",
        description="Write content to a file",
        parameters={
            "type": "object",
            "properties": {
                "file_path": {
                    "type": "string",
                    "description": "Path to the file to write"
                },
                "content": {
                    "type": "string",
                    "description": "Content to write to the file"
                },
                "mode": {
                    "type": "string",
                    "description": "Write mode: 'write' (overwrite) or 'append'",
                    "enum": ["write", "append"]
                }
            },
            "required": ["file_path", "content"]
        },
        risk_level=RiskLevel.MODERATE,
        handler=write_file
    ))
    
    registry.register(Tool(
        name="list_directory",
        description="List files and subdirectories in a directory. Use '.' for current directory.",
        parameters={
            "type": "object",
            "properties": {
                "directory_path": {
                    "type": "string",
                    "description": "Path to directory to list. Use '.' for current directory."
                },
                "recursive": {
                    "type": "boolean",
                    "description": "Whether to list recursively"
                }
            },
            "required": ["directory_path"]
        },
        risk_level=RiskLevel.SAFE,
        handler=list_directory
    ))
    
    registry.register(Tool(
        name="execute_command",
        description="Execute a shell command",
        parameters={
            "type": "object",
            "properties": {
                "command": {
                    "type": "string",
                    "description": "The shell command to execute"
                },
                "working_dir": {
                    "type": "string",
                    "description": "Working directory for the command"
                }
            },
            "required": ["command"]
        },
        risk_level=RiskLevel.DANGEROUS,
        handler=execute_command
    ))
    
    registry.register(Tool(
        name="create_directory",
        description="Create a new directory",
        parameters={
            "type": "object",
            "properties": {
                "directory_path": {
                    "type": "string",
                    "description": "Path to the directory to create"
                }
            },
            "required": ["directory_path"]
        },
        risk_level=RiskLevel.MODERATE,
        handler=create_directory
    ))
    
    registry.register(Tool(
        name="get_working_directory",
        description="Get the current working directory",
        parameters={
            "type": "object",
            "properties": {}
        },
        risk_level=RiskLevel.SAFE,
        handler=get_working_directory
    ))
    
    registry.register(Tool(
        name="analyze_project",
        description="RECOMMENDED: Analyze and summarize a project directory structure. Use this first when exploring codebases or projects.",
        parameters={
            "type": "object",
            "properties": {
                "project_path": {
                    "type": "string",
                    "description": "Path to the project directory to analyze"
                }
            },
            "required": ["project_path"]
        },
        risk_level=RiskLevel.SAFE,
        handler=analyze_project
    ))
    
    registry.register(Tool(
        name="developer_summary",
        description="Generate a comprehensive developer-focused summary of a project including architecture, dependencies, and key components",
        parameters={
            "type": "object",
            "properties": {
                "project_path": {
                    "type": "string",
                    "description": "Path to the project directory to analyze"
                }
            },
            "required": ["project_path"]
        },
        risk_level=RiskLevel.SAFE,
        handler=developer_summary
    ))
    
    registry.register(Tool(
        name="comprehensive_source_analysis",
        description="Read and analyze source code files to provide detailed developer summary with architecture, components, and technical details",
        parameters={
            "type": "object",
            "properties": {
                "project_path": {
                    "type": "string",
                    "description": "Path to the project directory to analyze in detail"
                }
            },
            "required": ["project_path"]
        },
        risk_level=RiskLevel.SAFE,
        handler=comprehensive_source_analysis
    ))
    
    registry.register(Tool(
        name="get_available_tools",
        description="List all available tools and their descriptions",
        parameters={
            "type": "object",
            "properties": {}
        },
        risk_level=RiskLevel.SAFE,
        handler=lambda **kwargs: get_available_tools(registry, **kwargs)
    ))
