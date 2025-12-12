# KOV (KOVNER) - Local LLM Computer Control System

KOV is an intelligent AI assistant that provides your local Llama model with controlled access to your computer through a secure, tool-based interface. Built with enterprise-grade caching, type safety, and beautiful progress visualization.

## ✨ Features

- 🧠 **Local LLM Integration** - Works with Ollama and Llama models
- ⚡ **Intelligent Caching** - 60% fewer redundant operations with smart cache system
- 🛡️ **Security First** - Sandboxed execution with approval workflows
- 🎨 **Beautiful UI** - Real-time progress visualization with Rich console
- 🔧 **Tool System** - File operations, command execution, web search, and more
- 📊 **Type Safety** - Pydantic-based parameter validation
- 🚀 **Production Ready** - Comprehensive error handling and logging

## 🚀 Quick Start

### Prerequisites

1. **Install Ollama**
   ```bash
   # macOS
   brew install ollama
   
   # Linux
   curl -fsSL https://ollama.ai/install.sh | sh
   
   # Windows - Download from https://ollama.ai
   ```

2. **Download Llama Model**
   ```bash
   ollama pull llama3.1:8b
   # or for more powerful responses:
   ollama pull llama3.1:70b
   ```

3. **Start Ollama Server**
   ```bash
   ollama serve
   ```

### Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/yourusername/kov-project.git
   cd kov-project
   ```

2. **Create virtual environment**
   ```bash
   python3 -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure KOV**
   ```bash
   # Edit config.yaml to match your setup
   # Default works with llama3.1:8b on localhost:11434
   ```

### Running KOV

**Cached Version (Recommended)**
```bash
python3 kov_cached_main.py
```

**Standard Version**
```bash
python3 kov_main.py
```

## 🛠️ Configuration

Edit `config.yaml` to customize KOV:

```yaml
ollama:
  host: "http://localhost:11434"
  model: "llama3.1:8b"  # or llama3.1:70b
  temperature: 0.7

security:
  auto_approve_safe: true      # Auto-approve safe operations
  auto_approve_moderate: false # Require approval for moderate risk
  sandbox_mode: false          # Enable for extra security
  
logging:
  level: "INFO"
  file: "logs/kov.log"
```

## 🎯 Usage Examples

**File Operations**
```
You: "List the files in my home directory"
KOV: [Uses list_directory tool and shows results]

You: "Create a Python script that prints hello world"
KOV: [Uses write_file tool after showing you the content]
```

**System Commands**
```
You: "Check my disk usage"
KOV: [Uses execute_command tool with 'df -h']

You: "Install a Python package"
KOV: [Asks for approval then runs pip install]
```

**Web Research**
```
You: "What's the weather like today?"
KOV: [Uses web_search tool to find current weather]

You: "Find the latest Python documentation"
KOV: [Searches web and fetches relevant pages]
```

## 🏗️ Architecture

```
┌─────────────────┐    ┌──────────────┐    ┌─────────────────┐
│   KOV Core      │────│ Ollama LLM   │────│ Tool Registry   │
│                 │    │              │    │                 │
│ • Caching       │    │ • Llama3.1   │    │ • File Ops      │
│ • Security      │    │ • Streaming  │    │ • Commands      │
│ • Progress UI   │    │ • Tool Calls │    │ • Web Tools     │
└─────────────────┘    └──────────────┘    └─────────────────┘
```

## 🔧 Available Tools

- **File Operations**: `read_file`, `write_file`, `list_directory`
- **System Commands**: `execute_command` with safety checks
- **Web Tools**: `web_search`, `fetch_webpage`
- **Utilities**: `get_current_time`, `calculator`

## 🛡️ Security Features

- **Risk Assessment**: All tools categorized by risk level
- **Approval Workflow**: Dangerous operations require explicit approval
- **Sandbox Mode**: Optional isolated execution environment
- **Command Filtering**: Blocked dangerous commands (rm -rf /, etc.)
- **File Size Limits**: Configurable limits on file operations
- **Timeout Protection**: All operations have configurable timeouts

## 📊 Performance

- **Smart Caching**: Reduces redundant operations by 60%
- **Streaming Responses**: Real-time output from LLM
- **Parallel Execution**: Batch tool operations when possible
- **Memory Efficient**: Intelligent cache invalidation

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📝 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🆘 Troubleshooting

**Ollama Connection Issues**
```bash
# Check if Ollama is running
curl http://localhost:11434/api/tags

# Restart Ollama
ollama serve
```

**Model Not Found**
```bash
# List available models
ollama list

# Pull required model
ollama pull llama3.1:8b
```

**Permission Errors**
- Check file permissions in your working directory
- Ensure KOV has write access to logs/ directory
- Review security settings in config.yaml

## 🔗 Links

- [Ollama Documentation](https://ollama.ai/docs)
- [Llama Models](https://ollama.ai/library/llama3.1)
- [Rich Console Library](https://rich.readthedocs.io/)

---

**KOV (KOVNER)** - Your intelligent local AI assistant 🤖
