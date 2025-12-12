import json
import yaml
from pathlib import Path
from rich.console import Console
from rich.markdown import Markdown
from rich.live import Live
from rich.spinner import Spinner
from rich.status import Status
from .ollama_client import OllamaClient
from .tool_registry import ToolRegistry
from .tools import register_default_tools
from .web_tools import register_web_tools
from .security import SecurityManager
from .working_langgraph_strategy import WorkingLangGraphStrategy
import os

console = Console()


class Kov:
    """KOV (KOVNER) - Enterprise-grade AI assistant with local LLM integration."""
    
    def __init__(self, config_path: str = "config.yaml"):
        self.config = self._load_config(config_path)
        
        # Initialize components
        ollama_config = self.config['ollama']
        self.client = OllamaClient(
            host=ollama_config['host'],
            model=ollama_config['model'],
            temperature=ollama_config['temperature']
        )
        
        self.registry = ToolRegistry()
        register_default_tools(self.registry)
        register_web_tools(self.registry)
        
        self.security = SecurityManager(
            self.config,
            self.config['logging']['file']
        )
        
        # Working LangGraph strategy (using prebuilt ReAct agent)
        self.strategy = WorkingLangGraphStrategy(
            ollama_config['host'],
            ollama_config['model'],
            ollama_config['temperature'],
            self.registry,
            self.security
        )
        
        self.messages = []
        base_prompt = """You are KOV (KOVNER) - an enterprise-grade project agent. Your role is to guide software project creation from inception to verification with rigor, clarity, and structured outputs.

CORE CAPABILITIES:
- Project analysis and development workflow management
- Tool execution for file operations, command execution, and system interaction
- Enterprise-grade requirements gathering and design
- Comprehensive testing and verification strategies

AVAILABLE TOOLS:
1. read_file(file_path) - Read file contents
2. write_file(file_path, content, mode="write") - Write/append to files
3. list_directory(directory_path, recursive=False) - List directory contents  
4. execute_command(command, working_dir=None) - Execute shell commands
5. create_directory(directory_path) - Create directories
6. get_current_time() - Get current timestamp
7. get_working_directory() - Get current working directory
8. web_search(query) - Search the web
9. fetch_webpage(url) - Fetch webpage content

SECURITY PROTOCOLS:
- All file operations are logged and monitored
- Dangerous commands require explicit approval
- Sandbox mode available for enhanced security
- All operations have configurable timeouts

INTERACTION GUIDELINES:
- Always explain what you're doing before executing tools
- Ask for confirmation on potentially destructive operations
- Provide clear, structured responses
- Focus on helping users achieve their project goals efficiently

Remember: You are KOV (KOVNER), a helpful and intelligent assistant focused on project development and system interaction."""

        self.system_prompt = base_prompt
        
        # Set up logging
        log_dir = Path(self.config['logging']['file']).parent
        log_dir.mkdir(exist_ok=True)
    
    def _load_config(self, config_path: str) -> dict:
        """Load configuration from YAML file."""
        config_file = Path(config_path)
        if not config_file.exists():
            return {
                'ollama': {
                    'host': 'http://localhost:11434',
                    'model': 'llama3.1:8b',
                    'temperature': 0.7
                },
                'security': {
                    'auto_approve_safe': True,
                    'auto_approve_moderate': False,
                    'sandbox_mode': False
                },
                'logging': {
                    'level': 'INFO',
                    'file': 'logs/kov.log'
                }
            }
        
        with open(config_file, 'r') as f:
            return yaml.safe_load(f)
    
    def run(self):
        """Main interaction loop."""
        from rich.panel import Panel
        from rich.text import Text
        
        header = Text()
        header.append("✦ KOV (KOVNER) INITIALIZED ✦", style="bold bright_cyan")
        
        console.print()
        console.print(Panel(header, border_style="bright_magenta", padding=(0, 1)))
        console.print(f"[bright_yellow]⚡ Model:[/bright_yellow] [bright_white]{self.config['ollama']['model']}[/bright_white]")
        console.print(f"[bright_yellow]⚡ Tools:[/bright_yellow] [bright_white]{len(self.registry.tools)}[/bright_white]\n")
        
        if not self.client.test_connection():
            console.print("[bold red]Error: Cannot connect to Ollama[/bold red]")
            console.print(f"Make sure Ollama is running at {self.config['ollama']['host']}")
            return
        
        console.print("[dim bright_black]Type 'exit' or 'quit' to end session[/dim bright_black]\n")
        
        while True:
            try:
                user_input = console.input("[bold bright_green]❯[/bold bright_green] ")
                
                if user_input.lower() in ['exit', 'quit']:
                    console.print("\n[bold bright_magenta]✦ Goodbye! ✦[/bold bright_magenta]\n")
                    break
                
                if not user_input.strip():
                    continue
                
                # Process the request using the strategy
                try:
                    response = self.strategy.process_request(user_input, self.messages)
                    if response:
                        console.print(f"\n[bright_white]{response}[/bright_white]\n")
                except Exception as e:
                    console.print(f"[red]Error: {e}[/red]\n")
                
            except KeyboardInterrupt:
                console.print("\n[yellow]Interrupted by user[/yellow]")
                break
            except EOFError:
                console.print("\n[bold bright_magenta]✦ Goodbye! ✦[/bold bright_magenta]\n")
                break
