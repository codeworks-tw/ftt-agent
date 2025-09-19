# FTT Agent

A FastAPI-based AI agent that orchestrates user conversations with local LLMs (Ollama), manages persistent chat history in MongoDB, and provides speech-to-text transcription capabilities.

## Prerequisites

- **Python 3.11+**
- **Ollama** - Local LLM server
- **MongoDB** - Database for conversation storage
- **uv** - Fast Python package installer and resolver

## Setup


1. **Clone and setup the project**
   ```bash
   cd ftt-agent
 
   # install uv 
   pip install uv
   
   # use venv (optional)
   uv venv

   # enter venv (optional)
   source .venv/Scripts/activate

   # install dependencies
   uv sync --frozen
   ```
2. **Ensure ollama and MongoDB services are ready**
   ```
   # Run mongodb
   docker compose up mongodb -d

   # Run ollma (TBD)
   
   ```

3. **Using Docker Compose (Recommended)**
   ```bash
   # Dev mode - run the application
   uv run uvicorn main:app --reload --host 127.0.0.1 --port 8080
   
   # Prod mode - build and run the application
   docker-compose up -d --build
   ```

## Usage

### Chat API

**Endpoint:** `POST /chat`

**Headers:**
```
Authorization: Bearer <your-token>
Content-Type: application/json
Accept: text/event-stream
```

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
- `tool_result` - Function results
- `done` - Stream completion

### Speech-to-Text API

#### Standard Transcription
**Endpoint:** `POST /transcribe`

**Headers:**
```
Authorization: Bearer <your-token>
Content-Type: multipart/form-data
```

**Request Body:**
- `audio_file`: Audio file (multipart upload)
- `language`: Language code (optional, defaults to "zh-TW")

**Response:**
```json
{
  "text": "Transcribed text",
  "status": "success"
}
```

#### Streaming Transcription (SSE)
**Endpoint:** `POST /transcribe/stream`

**Headers:**
```
Authorization: Bearer <your-token>
Content-Type: multipart/form-data
Accept: text/event-stream
```

**Request Body:**
- `audio_file`: Audio file (multipart upload)
- `language`: Language code (optional, defaults to "zh-TW")

**Response:** Server-Sent Events (SSE) stream with:
- `event: transcription` - Real-time transcription results
- `event: done` - Stream completion
- `event: error` - Error messages

**Example SSE Response:**
```
event: transcription
data: {"text": "你好", "is_final": false, "sequence": 1, "timestamp": 1000}
id: 1

event: transcription
data: {"text": "你好吗", "is_final": true, "sequence": 2, "timestamp": 2000}
id: 2

event: done
data: {"final_text": "你好吗", "total_sequence": 2}
id: 3
```

#### Real-time WebSocket Transcription
**Endpoint:** `WS /transcribe/ws?language=zh-TW`

**Connection:** WebSocket connection

**Send:** audio chunks in PCM format or JSON control messages
```json
{"type": "stop"}  // Stop transcription
```

**Receive:** JSON transcription results
```json
{
  "event": "transcription",
  "data": {
    "text": "你好",
    "is_final": false,
    "sequence": 1,
    "timestamp": 1000
  },
  "id": 1
}
```

**Supported Languages:**
- `zh-TW` - Traditional Chinese
- `zh-CN` - Simplified Chinese

## Docker

### Single Container
```bash
# Build and run
docker build -t ftt-agent .
docker run -p 8080:8080 ftt-agent
```


## Configuration

Environment variables (optional):
- `MONGO_URI` - MongoDB connection string (default: `mongodb://root:admin123@localhost:27017/ftt_agent?authSource=admin`)
- `OLLAMA_URL` - Ollama server URL (default: `http://192.168.68.121:11434`)
- `OLLAMA_MODEL` - LLM model name (default: `gpt-oss:20b`)
- `FTT_API_URL` - FTT service URL for token verification and facility booking API integration (default: `https://ftt-dev.codeworkstw.com`)
- `PORT` - Application port (default: `8080`)

### MongoDB Configuration
Additional MongoDB connection pool settings:
- `MONGO_MAX_POOL_SIZE` - Maximum connection pool size (default: `100`)
- `MONGO_MIN_POOL_SIZE` - Minimum connection pool size (default: `10`)
- `MONGO_MAX_IDLE_TIME_MS` - Maximum idle time for connections (default: `30000`)
- `MONGO_SERVER_SELECTION_TIMEOUT_MS` - Server selection timeout (default: `5000`)
- `MONGO_CONNECT_TIMEOUT_MS` - Connection timeout (default: `10000`)
- `MONGO_SOCKET_TIMEOUT_MS` - Socket timeout (default: `20000`)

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
                    ┌─────────────┐    ┌───────────────┐
                    │ FTT Service │    │    Mongodb    │
                    │(API/Booking)│    │   (Storage)   │
                    └─────────────┘    └───────────────┘
```

**Flow:**
1. **UI** sends chat requests to **FTT Agent**
2. **FTT Agent** processes requests using **Ollama** (LLM)
3. **FTT Agent** integrates with **FTT Service** for API calls
4. **FTT Agent** stores conversation history in **Mongodb**
5. **FTT Service** handles token verification and facility booking