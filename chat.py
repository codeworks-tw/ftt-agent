from typing import Any
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import StreamingResponse

from config import ollama_config
from conversation_storage import redis_conversation_storage
from models import ChatRequest, ConversationMessage
from tools.ftt_tools import FTTTools
from tools.tools import tool_registry

chat_router = APIRouter()


async def verify_auth(request: Request) -> dict[str, Any]:
    """FastAPI dependency to verify Authorization header via FTTAPIClient.

    Uses FTTAPIClient.verify_token to verify the authentication token.
    """
    auth_header = request.headers.get("authorization")
    if not auth_header:
        raise HTTPException(status_code=401, detail="Missing Authorization header")

    # Extract token from header: support "Bearer <token>" or raw token
    parts = auth_header.split()
    token = parts[-1] if parts else auth_header
    if not token:
        raise HTTPException(status_code=401, detail="Invalid Authorization header")

    try:
        # Use FTTTools to verify the token
        verification_result = await FTTTools.verify_token(token)

        # Extract user information from the verification result
        if verification_result.get("valid"):
            payload = verification_result.get("user_info", {})
            user_id = None

            if isinstance(payload, dict):
                data_field = payload.get("data") if isinstance(payload.get("data"), dict) else None
                user_id = (
                    payload.get("id")
                    or payload.get("user_id")
                    or (data_field.get("id") if data_field else None)
                    or (data_field.get("user_id") if data_field else None)
                )

            request.state.user = payload
            request.state.user_id = user_id
            return {"user": payload, "user_id": user_id}
        else:
            raise HTTPException(status_code=401, detail=verification_result.get("error", "Token verification failed"))

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=401, detail=f"Token verification failed: {str(e)}")


@chat_router.post("/chat")
async def chat(chat_request: ChatRequest, _: Request, auth: dict[str, Any] = Depends(verify_auth)):
    conversation_id = chat_request.conversation_id
    messages: list[ConversationMessage] = [
        ConversationMessage(
            role="system",
            content="""
            Solve user requests step by step. Keep answers brief. Ignore unrelated questions. Search the user’s message for missing info; if not found, ask. Use functions instead of asking when possible. Reply in Traditional Chinese only if the user uses it. Use natural date expressions, not YYYY-MM-DD. Think in English if helpful, reply in Chinese. For facility tables, show only name and fee, and do not display ID information.
            
            Example: Update facility booking

            1. Check facility list to check if the facility exists
            3. Collect booking date
            4. Collect time slot and duration
            5. Show all booking information to user and ask them to confirm booking, do not book directly
                5.1 The unit of time slot is 30 minutes, for example, 
                    if user wants to book from 10:00 to 10:30, the time slot is YYYY-MM-DD 10:00 (only one time slot), 
                    if user wants to book from 10:00 to 11:00, the time slot is YYYY-MM-DD 10:00 and YYYY-MM-DD 10:30 (two time slots)
                    do the same calculation for all time periods.
                5.2 do not display 5.1 to user, this is for tool calling.
            6. Output booking result
            """,
        ),
        ConversationMessage(
            role="system",
            content=f"user_id(account_id): {auth.get('user_id')}",
        ),
    ]
    # Load existing conversation or create new one
    if conversation_id and await redis_conversation_storage.conversation_exists(conversation_id):
        # Load existing messages
        existing_messages = await redis_conversation_storage.get_messages(conversation_id)

        messages.extend(existing_messages)
    else:
        # Create new conversation
        if not conversation_id:
            conversation_id = str(uuid4())
        await redis_conversation_storage.create_conversation(conversation_id)

    # Add user messages from request
    for msg in chat_request.messages:
        messages.append(msg)
        # Store user message in conversation history
        await redis_conversation_storage.add_message(conversation_id, msg)

    async def stream():
        async def stream_turn(curr_messages: list, turn: int = 1, max_turns: int = 10):
            """
            Stream a single turn; if a tool is called, execute it, append messages,
            then recursively continue the conversation using the same function.
            """
            if turn > max_turns:
                yield "event:error\ndata:reached max turns\n\n"
                return

            full_response_content = ""

            response_stream = ollama_config.client.chat(
                model="gpt-oss:20b",
                messages=curr_messages,
                think=True,
                tools=tool_registry.get_tools(),
                stream=True,
            )

            tool_call_info = None
            for chunk in response_stream:
                # print("CHUNK:", chunk, flush=True)
                # think message, only show in backend
                if hasattr(chunk, "message") and hasattr(chunk.message, "thinking") and chunk.message.thinking:
                    print(chunk.message.thinking, end="", flush=True)
                # content message
                if hasattr(chunk, "message") and hasattr(chunk.message, "content") and chunk.message.content:
                    full_response_content += chunk.message.content
                    yield f"event:message\ndata:{chunk.message.content}\n\n"

                    print(chunk.message.content, end="", flush=True)
                # tool call message
                if hasattr(chunk, "message") and hasattr(chunk.message, "tool_calls") and chunk.message.tool_calls:
                    tool_call_info = chunk.message.tool_calls[0]
                    # yield f"event:tool_call\ndata:{tool_call_info.function.name}\n\n"

                    print("\nTOOL CALL:", tool_call_info.function.name, flush=True)
                    break

            # If a tool call was detected, execute and recurse
            if tool_call_info:
                tool_name = tool_call_info.function.name
                tool_args = tool_call_info.function.arguments
                try:
                    tool_result = await tool_registry.execute_tool_async(tool_name, tool_args)
                    yield f"event:tool_result\ndata:{tool_result}\n\n"
                    print("TOOL RESULT:", tool_result, flush=True)

                    # Create assistant message with tool call
                    assistant_message = ConversationMessage(
                        role="assistant",
                        content=full_response_content,
                        tool_calls=[tool_call_info],
                    )

                    # Create tool result message
                    tool_message = ConversationMessage(
                        role="tool",
                        content=f"function name: {tool_name}, function arguments: {tool_args}, function result: {str(tool_result)}",
                    )

                    # Append to current messages for Ollama
                    curr_messages.append(assistant_message)
                    curr_messages.append(tool_message)

                    # Store messages in conversation history
                    # await redis_conversation_storage.add_message(conversation_id, assistant_message)
                    await redis_conversation_storage.add_message(conversation_id, tool_message)

                    # Recurse with same function for the follow-up turn
                    async for event in stream_turn(curr_messages, turn=turn + 1, max_turns=max_turns):
                        yield event

                except Exception as e:
                    yield f"event:error\ndata:{str(e)}\n\n"
            else:
                # No tool call - store assistant message
                if full_response_content:
                    assistant_message = ConversationMessage(
                        role="assistant",
                        content=full_response_content,
                        tool_calls=None,
                    )
                    await redis_conversation_storage.add_message(conversation_id, assistant_message)

        # Send conversation_id to client
        yield f"event:conversation_id\ndata:{conversation_id}\n\n"

        # Kick off the first turn
        async for event in stream_turn(messages):
            yield event

        yield "event:done\ndata:[DONE]\n\n"

    return StreamingResponse(stream(), media_type="text/event-stream")
