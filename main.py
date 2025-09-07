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
from storage.mongodb_storage import MongoDBConversationStorage, create_mongodb_client


@asynccontextmanager
async def lifespan(_: FastAPI):
    global mongodb_client

    # --- Application starts ---
    if not ollama_config.test_connection():
        raise RuntimeError("Cannot connect to Ollama")

    # Create MongoDB client with connection pool
    mongodb_client = create_mongodb_client()
    mongodb_conversation_storage = MongoDBConversationStorage(mongodb_client)

    if not await mongodb_conversation_storage.test_connection():
        raise RuntimeError("Cannot connect to MongoDB")

    # --- Application runs ---
    yield

    # --- Application ends ---
    if mongodb_client:
        mongodb_client.close()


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
