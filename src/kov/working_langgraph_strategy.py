"""
Working LangGraph Strategy using prebuilt ReAct agent
This uses the battle-tested create_react_agent instead of custom graph
"""
from typing import Dict, List
from langchain_ollama import ChatOllama
from langchain_core.messages import HumanMessage, AIMessage
from langgraph.prebuilt import create_react_agent
from langgraph.checkpoint.memory import MemorySaver
from rich.console import Console
from rich.panel import Panel
from .tool_registry import ToolRegistry
from .security import SecurityManager

console = Console()

class WorkingLangGraphStrategy:
    """Working LangGraph strategy using prebuilt ReAct agent"""
    
    def __init__(self, ollama_host: str, model: str, temperature: float, registry: ToolRegistry, security_manager: SecurityManager):
        self.ollama_host = ollama_host
        self.model = model
        self.temperature = temperature
        self.registry = registry
        self.security = security_manager
        self.failure_count = 0
        self.max_failures = 3
        
        # Create LLM
        self.llm = ChatOllama(
            base_url=ollama_host,
            model=model,
            temperature=temperature
        )
        
        # Create tools for ReAct agent
        self.tools = self._create_langchain_tools()
        
        # Create ReAct agent with robust, production-ready prompt
        self.memory = MemorySaver()
        
        # Generate dynamic tool list
        tool_names = [tool.name for tool in self.tools]
        tool_list = ", ".join(tool_names)
        
        system_prompt = f"""You are KOV (KOVNER), an AI assistant.

AVAILABLE TOOLS: {tool_list}

CRITICAL RULES:
- Use tools ONLY when user explicitly requests file/system operations
- For "home directory": use "~" as the path
- NEVER make up or hallucinate command outputs or file listings
- If a tool fails, report the actual error - don't fabricate results
- Answer general questions directly without tools

TOOL CAPABILITY QUERIES:
When asked about your tools/capabilities (e.g., "what tools do you have", "what can you do"), respond directly with:
"I have these tools available: {tool_list}. I can help with file operations, directory navigation, code analysis, and system commands."

EXAMPLES:
"What tools do you have?" → Direct answer about available tools (no tool calls)
"What are you designed to do?" → Direct answer (no tools)
"List files in home" → Use list_directory with path "~"  
"How many files in /path" → Use list_directory, count actual results
"Who am I?" → Direct answer: "You're the user I'm assisting"

Always use actual tool results. Never invent fake outputs."""

        self.agent = create_react_agent(
            self.llm, 
            self.tools,
            prompt=system_prompt,
            checkpointer=self.memory
        )
    
    def process_turn(self, user_input: str, messages: List[Dict], system_prompt: str) -> str:
        """Process turn using prebuilt ReAct agent"""
        
        # Circuit breaker check
        if self.failure_count >= self.max_failures:
            return self._fallback_response(user_input)
        
        try:
            console.print("[dim bright_magenta]📡 Processing...[/dim bright_magenta]")
            
            # Convert messages to LangChain format
            lc_messages = []
            
            # Add system message
            if system_prompt:
                lc_messages.append({"role": "system", "content": system_prompt})
            
            # Add conversation history
            for msg in messages:
                lc_messages.append({"role": msg["role"], "content": msg["content"]})
            
            # Add current user input
            lc_messages.append({"role": "user", "content": user_input})
            
            # Use ReAct agent with unique thread ID to avoid history conflicts
            import uuid
            config = {"configurable": {"thread_id": f"jarvis-{uuid.uuid4().hex[:8]}"}}
            result = self.agent.invoke(
                {"messages": lc_messages}, 
                config=config
            )
            
            # Extract response
            if result and "messages" in result:
                last_message = result["messages"][-1]
                if hasattr(last_message, 'content'):
                    response_text = last_message.content
                else:
                    response_text = str(last_message)
            else:
                response_text = "I apologize, but I couldn't process your request."
            
            # Display response
            self._display_response(response_text)
            
            # Reset failure count on success
            self.failure_count = 0
            
            return response_text
            
        except Exception as e:
            self.failure_count += 1
            error_msg = f"ReAct agent error: {str(e)}"
            console.print(f"[red]{error_msg}[/red]")
            return self._fallback_response(user_input)
    
    def _create_langchain_tools(self):
        """Create LangChain tools from registry with proper signatures"""
        from langchain_core.tools import tool
        langchain_tools = []
        
        for tool_name, jarvis_tool in self.registry.tools.items():
            # Create tool function with proper signature based on parameters
            params = jarvis_tool.parameters.get('properties', {})
            required = jarvis_tool.parameters.get('required', [])
            
            # Create function signature dynamically
            if tool_name == "list_directory":
                @tool(description=jarvis_tool.description)
                def list_directory_tool(directory_path: str = ".", recursive: bool = False):
                    """List files and subdirectories in a directory."""
                    return self._execute_tool_safely("list_directory", {
                        "directory_path": directory_path, 
                        "recursive": recursive
                    })
                list_directory_tool.name = "list_directory"
                langchain_tools.append(list_directory_tool)
                
            elif tool_name == "read_file":
                @tool(description=jarvis_tool.description)
                def read_file_tool(file_path: str):
                    """Read contents of a file."""
                    return self._execute_tool_safely("read_file", {"file_path": file_path})
                read_file_tool.name = "read_file"
                langchain_tools.append(read_file_tool)
                
            elif tool_name == "write_file":
                @tool(description=jarvis_tool.description)
                def write_file_tool(file_path: str, content: str):
                    """Write content to a file."""
                    return self._execute_tool_safely("write_file", {
                        "file_path": file_path, 
                        "content": content
                    })
                write_file_tool.name = "write_file"
                langchain_tools.append(write_file_tool)
                
            elif tool_name == "get_current_time":
                @tool(description=jarvis_tool.description)
                def get_current_time_tool():
                    """Get the current date and time."""
                    return self._execute_tool_safely("get_current_time", {})
                get_current_time_tool.name = "get_current_time"
                langchain_tools.append(get_current_time_tool)
                
            elif tool_name == "get_working_directory":
                @tool(description=jarvis_tool.description)
                def get_working_directory_tool():
                    """Get the current working directory."""
                    return self._execute_tool_safely("get_working_directory", {})
                get_working_directory_tool.name = "get_working_directory"
                langchain_tools.append(get_working_directory_tool)
                
            elif tool_name == "comprehensive_source_analysis":
                @tool(description=jarvis_tool.description)
                def comprehensive_source_analysis_tool(project_path: str = "."):
                    """Analyze source code and project structure."""
                    return self._execute_tool_safely("comprehensive_source_analysis", {"project_path": project_path})
                comprehensive_source_analysis_tool.name = "comprehensive_source_analysis"
                langchain_tools.append(comprehensive_source_analysis_tool)
                
            elif tool_name == "execute_command":
                @tool(description=jarvis_tool.description)
                def execute_command_tool(command: str, working_dir: str = None):
                    """Execute a shell command."""
                    return self._execute_tool_safely("execute_command", {
                        "command": command,
                        "working_dir": working_dir
                    })
                execute_command_tool.name = "execute_command"
                langchain_tools.append(execute_command_tool)
                
            elif tool_name == "get_available_tools":
                @tool(description=jarvis_tool.description)
                def get_available_tools_tool():
                    """List all available tools and their descriptions."""
                    return self._execute_tool_safely("get_available_tools", {})
                get_available_tools_tool.name = "get_available_tools"
                langchain_tools.append(get_available_tools_tool)
                
            else:
                # Generic tool creation for other tools
                def make_generic_tool(name, description):
                    @tool(description=description)
                    def generic_tool(**kwargs):
                        return self._execute_tool_safely(name, kwargs)
                    generic_tool.name = name
                    return generic_tool
                
                langchain_tools.append(make_generic_tool(tool_name, jarvis_tool.description))
        
        return langchain_tools
    
    def _execute_tool_safely(self, tool_name: str, kwargs: dict):
        """Execute tool with security and error handling"""
        try:
            # Check security
            tool_obj = self.registry.get(tool_name)
            if tool_obj and not self.security.check_approval(tool_name, tool_obj.risk_level, kwargs):
                return "Tool execution denied by security policy."
            
            # Show execution
            console.print(f"[bright_yellow]🔧 {tool_name}[/bright_yellow]")
            
            # Execute and return result
            result = self.registry.execute(tool_name, kwargs)
            console.print(f"[dim]→ {str(result)}[/dim]")
            return result
            
        except Exception as e:
            error_msg = f"Tool execution error: {str(e)}"
            console.print(f"[red]{error_msg}[/red]")
            return error_msg
    
    def _display_response(self, response_text: str):
        """Display response with enterprise branding"""
        if response_text and response_text.strip():
            console.print()
            panel = Panel(
                response_text,
                title="[bright_magenta]✦[/bright_magenta] [bold bright_cyan]JARVIS REACT[/bold bright_cyan]",
                border_style="bright_cyan",
                padding=(0, 1)
            )
            console.print(panel)
    
    def _fallback_response(self, user_input: str) -> str:
        """Fallback response with circuit breaker"""
        if self.failure_count >= self.max_failures:
            fallback_msg = "🔴 Service temporarily unavailable due to multiple failures."
        else:
            fallback_msg = f"⚠️  I encountered an issue processing: '{user_input}'. Retrying... ({self.failure_count}/{self.max_failures})"
        
        self._display_response(fallback_msg)
        return fallback_msg
    
    def get_name(self) -> str:
        return "Working LangGraph ReAct"
