import asyncio
from typing import Dict, List
from langchain_ollama import ChatOllama
from langchain_core.tools import tool
from langgraph.prebuilt import create_react_agent
from langgraph.checkpoint.memory import MemorySaver
from rich.console import Console
from .cached_tool_registry import CachedToolRegistry
from .security import SecurityManager

console = Console()


class TypedLangGraphStrategy:
    """Type-safe LangGraph strategy with Pydantic validation."""
    
    def __init__(self, ollama_host: str, model: str, temperature: float, 
                 registry: CachedToolRegistry, security_manager: SecurityManager):
        self.ollama_host = ollama_host
        self.model = model
        self.temperature = temperature
        self.registry = registry
        self.security = security_manager
        
        # Create LLM
        self.llm = ChatOllama(
            base_url=ollama_host,
            model=model,
            temperature=temperature
        )
        
        # Create type-safe tools
        self.tools = self._create_typed_langchain_tools()
        
        # Create agent
        self.memory = MemorySaver()
        
        # Dynamic system prompt with type information
        tool_schemas = self.registry.get_all_schemas()
        tool_info = []
        for name, schema in tool_schemas.items():
            props = schema.get("properties", {})
            required = schema.get("required", [])
            param_info = []
            for prop_name, prop_schema in props.items():
                prop_type = prop_schema.get("type", "unknown")
                is_req = prop_name in required
                param_info.append(f"{prop_name}{'*' if is_req else ''}: {prop_type}")
            param_str = f"({', '.join(param_info)})" if param_info else "()"
            tool_info.append(f"{name}{param_str}")
        
        system_prompt = f"""You are KOV (KOVNER), a type-safe AI assistant with validated tool calling.

AVAILABLE TOOLS: {', '.join(tool_info)}

TYPE SAFETY RULES:
- All parameters are automatically validated
- Required parameters marked with *
- Invalid parameters will be rejected with clear error messages
- File paths are validated for existence and type

PERFORMANCE FEATURES:
- Parallel execution for independent operations
- Smart caching for repeated safe operations
- Timeout protection for all tools

When asked about tools/capabilities, use get_available_tools."""

        self.agent = create_react_agent(
            self.llm,
            self.tools, 
            prompt=system_prompt,
            checkpointer=self.memory
        )
    
    def _create_typed_langchain_tools(self):
        """Create LangChain tools with type validation."""
        langchain_tools = []
        
        for tool_name, typed_tool in self.registry.tools.items():
            
            def make_typed_wrapper(name, description, schema):
                @tool(description=description)
                def typed_tool_wrapper(**kwargs):
                    """Type-safe tool wrapper."""
                    try:
                        # Get or create event loop
                        try:
                            loop = asyncio.get_event_loop()
                        except RuntimeError:
                            loop = asyncio.new_event_loop()
                            asyncio.set_event_loop(loop)
                        
                        # Execute with type validation
                        return loop.run_until_complete(
                            self._execute_typed_tool_safely(name, kwargs)
                        )
                    except Exception as e:
                        return f"Error: {str(e)}"
                
                typed_tool_wrapper.name = name
                return typed_tool_wrapper
            
            wrapper = make_typed_wrapper(
                tool_name, 
                typed_tool.description,
                typed_tool.get_json_schema()
            )
            langchain_tools.append(wrapper)
        
        return langchain_tools
    
    async def _execute_typed_tool_safely(self, tool_name: str, arguments: Dict) -> str:
        """Execute tool with type safety, security, and error handling."""
        try:
            tool = self.registry.get(tool_name)
            if not tool:
                return f"Error: Tool '{tool_name}' not found"
            
            # Pre-validate parameters
            is_valid, validation_error = self.registry.validate_params(tool_name, arguments)
            if not is_valid:
                return f"Parameter validation failed:\n{validation_error}"
            
            # Security check
            if not self.security.check_approval(tool_name, tool.risk_level, arguments):
                return f"Tool execution denied by security policy"
            
            # Execute with type safety and caching
            result = await self.registry.execute(tool_name, arguments)
            
            # Log successful execution with type info
            console.print(f"🔧 {tool_name} (type-safe)")
            if isinstance(result, str) and len(result) > 100:
                console.print(f"→ {result[:100]}...")
            else:
                console.print(f"→ {result}")
            
            return str(result)
            
        except Exception as e:
            return f"Tool execution error: {str(e)}"
    
    def process_turn(self, user_input: str, messages: List[Dict], system_prompt: str) -> str:
        """Process turn with type safety."""
        try:
            console.print("[dim bright_magenta]⚡ Processing (type-safe)...[/dim bright_magenta]")
            
            # Convert messages to LangChain format
            lc_messages = []
            if system_prompt:
                lc_messages.append({"role": "system", "content": system_prompt})
            
            for msg in messages:
                lc_messages.append({"role": msg["role"], "content": msg["content"]})
            
            lc_messages.append({"role": "user", "content": user_input})
            
            # Execute with unique thread ID
            import uuid
            config = {"configurable": {"thread_id": f"jarvis-{uuid.uuid4().hex[:8]}"}}
            
            result = self.agent.invoke({"messages": lc_messages}, config=config)
            
            # Extract response
            if hasattr(result, 'messages') and result.messages:
                response_text = result.messages[-1].content
            elif isinstance(result, dict) and 'messages' in result:
                response_text = result['messages'][-1].content
            else:
                response_text = str(result)
            
            return response_text
            
        except Exception as e:
            error_msg = f"Processing error: {str(e)}"
            console.print(f"[red]{error_msg}[/red]")
            return f"I encountered an error: {str(e)}"
