# FTT Agent

A FastAPI-based AI agent that orchestrates user conversations with local LLMs (Ollama) and manages persistent chat history in Redis.

## Prerequisites

- **Python 3.11+**
- **Ollama** - Local LLM server
- **Redis** - Database for conversation storage
- **uv** - Fast Python package installer and resolver

## Installation

### Install uv


```bash
# Or using pip
pip install uv
```

## Setup

1. **Ensure ollama and redis service are ready**

2. **Clone and setup the project**
   ```bash
   cd ftt-agent
   
   # Install dependencies
   uv sync
   
   # Run the application
   uv run uvicorn main:app --reload --host 127.0.0.1 --port 8080
   ```

## Usage

### Chat API

**Endpoint:** `POST /chat`

**Headers:**
Authorization: Bearer <your-token>
Content-Type: application/json
Accept: text/event-stream


**Request Body:**
```json
{
  "conversation_id": "optional-existing-id",
  "messages": [
    {
      "role": "user",
      "content": "Book a facility"
    }
  ]
}
```

**Response:** Server-Sent Events (SSE) stream with:
- `conversation_id` - New or existing conversation ID
- `message` - Assistant responses
- `tool_call` - Function calls (if any)
- `tool_result` - Function results
- `done` - Stream completion

## Docker

```bash
# Build and run
docker build -t ftt-agent .
docker run -p 8080:8080 ftt-agent
```

## Configuration

Environment variables (optional):
- `REDIS_URL` - Redis connection string
- `OLLAMA_URL` - Ollama server url
- `OLLAMA_MODEL` - LLM model name
- `FTT_URL` - FTT service url for token verification and facility booking API integration

## Architecture

```
┌─────────────┐    ┌──────────────┐    ┌─────────────┐
│     UI      │----│  FTT Agent   │----│   Ollama    │
│             │    │              │    │    (LLM)    │
└─────────────┘    └──────────────┘    └─────────────┘
                           │
                           ├─────────────────┐
                           │                 │
                           ▼                 ▼
                    ┌─────────────┐    ┌─────────────┐
                    │ FTT Service │    │    Redis    │
                    │(API/Booking)│    │  (Storage)  │
                    └─────────────┘    └─────────────┘
```

**Flow:**
1. **UI** sends chat requests to **FTT Agent**
2. **FTT Agent** processes requests using **Ollama** (LLM)
3. **FTT Agent** integrates with **FTT Service** for API calls
4. **FTT Agent** stores conversation history in **Redis**
5. **FTT Service** handles token verification and facility booking