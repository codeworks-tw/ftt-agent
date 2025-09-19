#!/usr/bin/env python3
"""
Conversation handler for managing Ollama conversations with tool calling
"""


from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket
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


# class ProactorServer(uvicorn.Server):
#     def run(self, sockets=None):
#         if sys.platform == "win32":
#             asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
#         asyncio.run(self.serve(sockets=sockets))


# if __name__ == "__main__":
#     port = 8080
#     host = "127.0.0.1"
#     config = uvicorn.Config("main:app", host=host, port=port, reload=False)
#     server = ProactorServer(config=config)
#     server.run()
    # uvicorn.run("main:app", host=host, port=port, reload=False)
#     uvicorn.run("main:app", host="127.0.0.1", port=8080, reload=False)
