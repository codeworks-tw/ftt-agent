#!/usr/bin/env python3
"""
Conversation handler for managing Ollama conversations with tool calling
"""

from contextlib import asynccontextmanager

# import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.chat import chat_router
from api.transcribe import transcribe_router
from config import ollama_config
from conversation_storage import RedisConversationStorage, create_connection_pool


@asynccontextmanager
async def lifespan(_: FastAPI):
    global redis_connection_pool

    # --- Application starts ---
    if not ollama_config.test_connection():
        raise RuntimeError("Cannot connect to Ollama")

    # Create Redis connection pool
    redis_connection_pool = create_connection_pool()
    redis_conversation_storage = RedisConversationStorage(redis_connection_pool)

    if not await redis_conversation_storage.test_connection():
        raise RuntimeError("Cannot connect to Redis")

    # --- Application runs ---
    yield

    # --- Application ends ---
    if redis_connection_pool:
        await redis_connection_pool.disconnect()


app = FastAPI(title="FTT Agent", lifespan=lifespan)

# Allow CORS for all origins (adjust in production)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(chat_router)
app.include_router(transcribe_router)

# if __name__ == "__main__":
#     uvicorn.run("main:app", host="127.0.0.1", port=8080, reload=False)
