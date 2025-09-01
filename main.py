#!/usr/bin/env python3
"""
Conversation handler for managing Ollama conversations with tool calling
"""

from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from chat import chat_router
from config import ollama_config
from conversation_storage import redis_conversation_storage


@asynccontextmanager
async def lifespan(_: FastAPI):
    if not ollama_config.test_connection() or not await redis_conversation_storage.test_connection():
        raise RuntimeError("Cannot connect to Ollama")
    yield


app = FastAPI(title="FTT Agent API", lifespan=lifespan)

# Allow CORS for all origins (adjust in production)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(chat_router)

if __name__ == "__main__":
    uvicorn.run("main:app", host="127.0.0.1", port=8080, reload=False)
