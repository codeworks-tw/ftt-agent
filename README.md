# FTT Agent

A Python agent that connects to a local Ollama instance for AI interactions.

## 🚀 Quick Start

### Prerequisites

- Python 3.11+
- [uv](https://github.com/astral-sh/uv) package manager
- Local Ollama instance running at `http://192.168.68.121:11434`

### Setup

1. **Clone and navigate to the project:**
   ```bash
   cd ftt-agent
   ```

2. **Create virtual environment and install dependencies:**
   ```bash
   uv venv
   source .venv/Scripts/activate  # On Windows (Git Bash)
   # or
   .venv\Scripts\activate         # On Windows (Command Prompt)
   uv sync
   ```

3. **Test the connection:**
   ```bash
   python test_connection.py
   ```

## 📁 Project Structure

```
ftt-agent/
├── .venv/                 # Virtual environment
├── config.py             # Ollama configuration
├── main.py               # Main application with tools
├── simple_chat.py        # Simple chat example
├── direct_chat.py        # Direct client chat example
├── test_connection.py    # Connection test script
├── pyproject.toml        # Project dependencies
└── README.md            # This file
```

## 🔧 Configuration

The Ollama connection is configured in `config.py`:

```python
DEFAULT_OLLAMA_HOST = "http://192.168.68.121:11434"
```

To change the host, modify the `DEFAULT_OLLAMA_HOST` variable in `config.py`.

## 🤖 Available Models

Your Ollama instance has the following models available:
- `gpt-oss:20b`
- `llama3.1:latest`
- `deepseek-coder-v2:16b`
- `qwen2.5-coder:1.5b`
- `nomic-embed-text:latest`
- `codellama:7B`
- `gemma3:latest`
- `deepseek-r1:latest`
- `mistral:7B`

## 📝 Usage Examples

### 1. Test Connection
```bash
python test_connection.py
```

### 2. Simple Chat
```bash
python simple_chat.py
```

### 3. Direct Chat (Recommended)
```bash
python direct_chat.py
```

### 4. Main Application (with tools)
```bash
python main.py
```

## 🔌 Connection Details

- **Host**: `http://192.168.68.121:11434`
- **API Endpoint**: `/api/chat`
- **Environment Variable**: `OLLAMA_HOST`

## 🛠️ Troubleshooting

### Connection Issues

1. **Check if Ollama is running:**
   ```bash
   curl http://192.168.68.121:11434/api/tags
   ```

2. **Verify network connectivity:**
   ```bash
   ping 192.168.68.121
   ```

3. **Check firewall settings** on the target machine

### Model Issues

- Ensure the model you're trying to use is available
- Check model names are correct (e.g., `llama3.1:latest` not `llama3.1`)

## 📦 Dependencies

- `ollama>=0.5.3` - Ollama Python client

## 🔄 Development

To add new dependencies:
```bash
uv add package-name
```

To update dependencies:
```bash
uv sync
```

## 📄 License

This project is part of the FTT (Five Senses Technology) ecosystem.
