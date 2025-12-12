import logging
from datetime import datetime
from pathlib import Path
from rich.console import Console
from rich.panel import Panel
from rich.syntax import Syntax
from .tool_registry import RiskLevel

console = Console()


class SecurityManager:
    def __init__(self, config: dict, log_file: str):
        self.config = config
        self.log_file = Path(log_file)
        self.log_file.parent.mkdir(parents=True, exist_ok=True)
        self.auto_approve_safe = config.get('security', {}).get('auto_approve_safe', False)
        self.auto_approve_moderate = config.get('security', {}).get('auto_approve_moderate', False)
        self.session_full_access = False  # New session-wide approval flag
        
    def check_approval(self, tool_name: str, risk_level: RiskLevel, arguments: dict) -> bool:
        """Check if operation should be approved."""
        # Check session-wide approval first
        if self.session_full_access:
            self.log_operation(tool_name, arguments, approved=True, auto=True, reason="session_full_access")
            return True
            
        if risk_level == RiskLevel.SAFE and self.auto_approve_safe:
            self.log_operation(tool_name, arguments, approved=True, auto=True)
            return True
        
        if risk_level == RiskLevel.MODERATE and self.auto_approve_moderate:
            self.log_operation(tool_name, arguments, approved=True, auto=True)
            return True
        
        return self.prompt_user(tool_name, risk_level, arguments)
    
    def prompt_user(self, tool_name: str, risk_level: RiskLevel, arguments: dict) -> bool:
        """Prompt user for approval."""
        risk_colors = {
            RiskLevel.SAFE: "green",
            RiskLevel.MODERATE: "yellow",
            RiskLevel.DANGEROUS: "red"
        }
        
        color = risk_colors.get(risk_level, "white")
        
        # Clear any processing indicators
        console.print("\n[dim]⏸️  Processing paused - waiting for your input...[/dim]")
        
        console.print()
        console.print(Panel(
            f"[bold]Tool:[/bold] {tool_name}\n"
            f"[bold]Risk Level:[/bold] [{color}]{risk_level.value.upper()}[/{color}]\n"
            f"[bold]Arguments:[/bold]\n{self._format_args(arguments)}\n\n"
            f"[dim]Options:[/dim]\n"
            f"[green]y[/green] = Approve and execute\n"
            f"[red]n[/red] = Deny and block\n"
            f"[yellow]v[/yellow] = View full arguments\n"
            f"[cyan]c[/cyan] = Continue without this tool\n"
            f"[bright_green]a[/bright_green] = Approve ALL tools for this session",
            title="🔐 Security Approval Required",
            border_style=color
        ))
        
        while True:
            response = console.input("[bold cyan]Your choice (y/n/v/c/a): [/bold cyan]").lower().strip()
            if response == 'y':
                console.print("[dim]▶️  Resuming processing...[/dim]")
                self.log_operation(tool_name, arguments, approved=True, auto=False)
                return True
            elif response == 'n':
                console.print("[dim]▶️  Resuming processing...[/dim]")
                self.log_operation(tool_name, arguments, approved=False, auto=False)
                return False
            elif response == 'c':
                console.print("[yellow]⏭️  Continuing without executing this tool...[/yellow]")
                console.print("[dim]▶️  Resuming processing...[/dim]")
                self.log_operation(tool_name, arguments, approved=False, auto=False, reason="user_continue")
                return False
            elif response == 'a':
                console.print("[bright_green]🔓 Full access granted for this session! All future tools will be auto-approved.[/bright_green]")
                console.print("[dim]▶️  Resuming processing...[/dim]")
                self.session_full_access = True
                self.log_operation(tool_name, arguments, approved=True, auto=False, reason="session_full_access_granted")
                return True
            elif response == 'v':
                console.print(f"\n[bold]Full arguments:[/bold]\n{arguments}\n")
            else:
                console.print("[red]Invalid input. Please enter y (approve), n (deny), v (view), c (continue), or a (approve all)[/red]")
    
    def _format_args(self, arguments: dict) -> str:
        """Format arguments for display."""
        lines = []
        for key, value in arguments.items():
            if isinstance(value, str) and len(value) > 100:
                lines.append(f"  {key}: {value[:100]}...")
            else:
                lines.append(f"  {key}: {value}")
        return "\n".join(lines)
    
    def log_operation(self, tool_name: str, arguments: dict, approved: bool, auto: bool, reason: str = None):
        """Log operation to audit file."""
        timestamp = datetime.now().isoformat()
        log_entry = {
            "timestamp": timestamp,
            "tool": tool_name,
            "arguments": arguments,
            "approved": approved,
            "auto_approved": auto,
            "reason": reason
        }
        
        with open(self.log_file, 'a') as f:
            f.write(f"{log_entry}\n")
