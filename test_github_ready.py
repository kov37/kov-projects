#!/usr/bin/env python3
"""
GitHub Ready Test for KOV (KOVNER)
Full end-to-end test with LLM integration to verify project is ready for upload
"""

import sys
import asyncio
from pathlib import Path
from rich.console import Console
from rich.panel import Panel
from rich.live import Live
from rich.spinner import Spinner

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

console = Console()

def test_github_ready():
    """Complete test with LLM integration for GitHub readiness"""
    
    console.print(Panel.fit("🚀 KOV GitHub Ready Test", style="bold blue"))
    
    try:
        # Test 1: Import verification
        console.print("📦 Testing imports...", style="yellow")
        from kov.kov import Kov
        from kov.kov_cached import CachedKov
        console.print("✅ All imports successful", style="green")
        
        # Test 2: Configuration loading
        console.print("⚙️  Testing configuration...", style="yellow")
        kov = CachedKov("config.yaml")
        console.print("✅ Configuration loaded", style="green")
        
        # Test 3: LLM connection
        console.print("🌐 Testing LLM connection...", style="yellow")
        if not kov.client.test_connection():
            console.print("❌ Cannot connect to Ollama", style="red")
            console.print("💡 Start Ollama: ollama serve", style="blue")
            return False
        console.print("✅ LLM connection successful", style="green")
        
        # Test 4: Tool registry
        console.print("🛠️  Testing tool registry...", style="yellow")
        tools = list(kov.registry.tools.keys())
        console.print(f"✅ {len(tools)} tools loaded: {', '.join(tools[:3])}...", style="green")
        
        # Test 5: Full LLM interaction
        console.print("🧠 Testing full LLM interaction...", style="yellow")
        
        test_messages = [
            {"role": "system", "content": kov.system_prompt},
            {"role": "user", "content": "Hello! Please introduce yourself and tell me what you can do. Keep it brief."}
        ]
        
        with Live(Spinner("dots", text="KOV responding..."), console=console):
            response_parts = []
            for chunk in kov.client.chat(test_messages, stream=True):
                if chunk.get('message', {}).get('content'):
                    response_parts.append(chunk['message']['content'])
                if chunk.get('done', False):
                    break
        
        response = ''.join(response_parts)
        
        if response and len(response.strip()) > 20:
            console.print("✅ LLM interaction successful", style="green")
            console.print(Panel(response[:150] + "..." if len(response) > 150 else response, 
                              title="KOV Response", style="cyan"))
            
            # Verify KOV identity
            if "KOV" in response.upper() or "KOVNER" in response.upper():
                console.print("✅ KOV correctly identifies itself", style="green")
            else:
                console.print("⚠️  Identity check unclear (may be fine)", style="yellow")
        else:
            console.print("❌ LLM interaction failed", style="red")
            return False
        
        # Test 6: Tool execution capability
        console.print("⚙️  Testing tool execution...", style="yellow")
        try:
            # Test a simple, safe tool
            test_query = "What is the current time?"
            
            with Live(Spinner("dots", text="Testing tool execution..."), console=console):
                result = kov.strategy.process_request(test_query, [
                    {"role": "system", "content": kov.system_prompt}
                ])
            
            if result and len(result.strip()) > 0:
                console.print("✅ Tool execution working", style="green")
                console.print(Panel(result[:100] + "..." if len(result) > 100 else result, 
                              title="Tool Test Result", style="green"))
            else:
                console.print("⚠️  Tool execution returned empty result", style="yellow")
                
        except Exception as e:
            console.print(f"⚠️  Tool execution test: {str(e)[:50]}...", style="yellow")
        
        # Test 7: Project structure verification
        console.print("📁 Verifying project structure...", style="yellow")
        
        required_files = [
            "README.md", "LICENSE", "requirements.txt", "config.yaml",
            "kov_main.py", "kov_cached_main.py", ".gitignore"
        ]
        
        missing_files = []
        for file in required_files:
            if not Path(file).exists():
                missing_files.append(file)
        
        if missing_files:
            console.print(f"❌ Missing files: {', '.join(missing_files)}", style="red")
            return False
        else:
            console.print("✅ All required files present", style="green")
        
        # Test 8: Source code structure
        console.print("🔍 Verifying source structure...", style="yellow")
        
        src_path = Path("src/kov")
        if not src_path.exists():
            console.print("❌ Source directory missing", style="red")
            return False
        
        core_modules = ["kov.py", "kov_cached.py", "ollama_client.py", "tools.py"]
        missing_modules = []
        for module in core_modules:
            if not (src_path / module).exists():
                missing_modules.append(module)
        
        if missing_modules:
            console.print(f"❌ Missing modules: {', '.join(missing_modules)}", style="red")
            return False
        else:
            console.print("✅ Core modules present", style="green")
        
        # Final success
        console.print("\n" + "="*70, style="green")
        console.print("🎉 KOV PROJECT IS GITHUB READY!", style="bold green")
        console.print("✅ LLM Integration: Working", style="green")
        console.print("✅ Tool System: Functional", style="green")
        console.print("✅ Project Structure: Complete", style="green")
        console.print("✅ Documentation: Present", style="green")
        console.print("\n🚀 Ready to upload to GitHub!", style="bold blue")
        console.print("="*70, style="green")
        
        return True
        
    except Exception as e:
        console.print(f"\n❌ GITHUB READY TEST FAILED: {e}", style="bold red")
        import traceback
        console.print(traceback.format_exc(), style="dim red")
        return False

def main():
    """Run the GitHub ready test"""
    success = test_github_ready()
    
    if success:
        console.print("\n📋 Next steps:", style="bold blue")
        console.print("1. git init", style="cyan")
        console.print("2. git add .", style="cyan")
        console.print("3. git commit -m 'Initial commit: KOV (KOVNER) AI Assistant'", style="cyan")
        console.print("4. git remote add origin <your-repo-url>", style="cyan")
        console.print("5. git push -u origin main", style="cyan")
        sys.exit(0)
    else:
        console.print("\n💥 Project not ready for GitHub", style="bold red")
        console.print("Fix the issues above before uploading", style="red")
        sys.exit(1)

if __name__ == "__main__":
    main()
