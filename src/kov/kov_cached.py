import yaml
from pathlib import Path
from rich.console import Console
from rich.panel import Panel
from rich.text import Text
from .ollama_client import OllamaClient
from .cached_tool_registry import CachedToolRegistry
from .register_cached_tools import register_cached_tools
from .typed_langgraph_strategy import TypedLangGraphStrategy
from .security import SecurityManager

console = Console()


class CachedKov:
    """High-performance KOV with intelligent caching system."""
    
    def __init__(self, config_path: str = "config.yaml"):
        self.config = self._load_config(config_path)
        
        # Initialize components
        ollama_config = self.config['ollama']
        self.client = OllamaClient(
            host=ollama_config['host'],
            model=ollama_config['model'],
            temperature=ollama_config['temperature']
        )
        
        # Cached tool registry
        self.registry = CachedToolRegistry()
        register_cached_tools(self.registry)
        
        # Security manager
        self.security = SecurityManager(
            self.config,
            self.config['logging']['file']
        )
        
        # Strategy with cached registry
        self.strategy = TypedLangGraphStrategy(
            ollama_config['host'],
            ollama_config['model'],
            ollama_config['temperature'],
            self.registry,
            self.security
        )
        
        self.messages = []
        self.system_prompt = "You are KOV (KOVNER), an intelligent AI assistant with advanced caching."
    
    def _load_config(self, config_path: str) -> dict:
        """Load configuration from YAML file."""
        config_file = Path(config_path)
        if not config_file.exists():
            return {
                'ollama': {
                    'host': 'http://localhost:11434',
                    'model': 'llama3.1:8b',
                    'temperature': 0.1
                },
                'security': {
                    'auto_approve_safe': True,
                    'auto_approve_moderate': True
                },
                'logging': {
                    'file': 'logs/jarvis.log'
                }
            }
        
        with open(config_file, 'r') as f:
            return yaml.safe_load(f)
    
    def run(self):
        """Main interaction loop with intelligent caching."""
        import sys
        
        # Header
        header = Text()
        header.append("🧠 CACHED JARVIS INITIALIZED 🧠", style="bold bright_cyan")
        
        console.print()
        console.print(Panel(header, border_style="bright_magenta", padding=(0, 1)))
        console.print(f"[bright_yellow]⚡ Model:[/bright_yellow] [bright_white]{self.config['ollama']['model']}[/bright_white]")
        console.print(f"[bright_yellow]🧠 Tools:[/bright_yellow] [bright_white]{len(self.registry.tools)} (intelligent caching)[/bright_white]")
        console.print(f"[bright_yellow]✨ Features:[/bright_yellow] [bright_white]Smart Cache, Type Safety, Async, File Watching[/bright_white]\n")
        
        # Connection test
        if not self.client.test_connection():
            console.print("[bold red]Error: Cannot connect to Ollama[/bold red]")
            console.print(f"Make sure Ollama is running at {self.config['ollama']['host']}")
            return
        
        console.print("[dim bright_black]Type 'exit' or 'quit' to end session[/dim bright_black]")
        console.print("[dim bright_black]Try: 'get cache stats' to see caching performance[/dim bright_black]\n")
        
        # Check if input is piped
        is_piped = not sys.stdin.isatty()
        
        while True:
            try:
                if is_piped:
                    user_input = input()
                else:
                    user_input = console.input("[bold bright_green]❯[/bold bright_green] ")
                
                if user_input.lower() in ['exit', 'quit']:
                    # Show final cache stats
                    stats = self.registry.get_cache_stats()
                    console.print(f"\n[dim]Final cache stats: {stats['hit_rate_percent']}% hit rate, {stats['total_requests']} requests[/dim]")
                    console.print("\n[bold bright_magenta]🧠 Goodbye! 🧠[/bold bright_magenta]\n")
                    break
                
                if not user_input.strip():
                    continue
                
                # Process turn
                self.messages.append({"role": "user", "content": user_input})
                response = self.strategy.process_turn(user_input, self.messages[:-1], self.system_prompt)
                self.messages.append({"role": "assistant", "content": response})
                
                # Display response with cache info
                stats = self.registry.get_cache_stats()
                cache_indicator = f"💾 {stats['hit_rate_percent']}% cache hit rate" if stats['total_requests'] > 0 else ""
                
                console.print()
                console.print(Panel(
                    response,
                    title=f"✦ CACHED JARVIS ✦ {cache_indicator}",
                    border_style="bright_cyan",
                    padding=(0, 1)
                ))
                console.print()
                
                # Exit after processing piped input
                if is_piped:
                    break
                
            except KeyboardInterrupt:
                console.print("\n[yellow]Interrupted. Type 'exit' to quit.[/yellow]")
            except EOFError:
                if is_piped:
                    break
                console.print("\n[yellow]EOF received. Type 'exit' to quit.[/yellow]")
            except Exception as e:
                console.print(f"[red]Error: {str(e)}[/red]")
