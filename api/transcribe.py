import asyncio
import json
import logging
from typing import Any, AsyncGenerator

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, WebSocket, WebSocketDisconnect
from fastapi.responses import JSONResponse, StreamingResponse

from api.depends import verify_auth
from asr.service import asr_service

# enable this to see the logs in terminal
# logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

transcribe_router = APIRouter(prefix="/transcribe")


@transcribe_router.post("")
async def transcribe(
    audio_file: UploadFile = File(...),
    language: str = "zh-TW",
    _: dict[str, Any] = Depends(verify_auth),
):
    """
    Transcribe audio file using VolcEngine ASR

    Args:
        audio_file: Audio file upload
        language: Language of the transcription, now support "zh-TW" and "zh-CN"

    Returns:
        JSON response with transcribed text
    """
    try:
        # Read audio data first
        audio_data = await audio_file.read()

        if not audio_data:
            raise HTTPException(status_code=400, detail="Empty audio file")

        logger.info(f"Processing audio file: {audio_file.filename}, content_type: {audio_file.content_type}, size: {len(audio_data)} bytes")
        # Transcribe using VolcEngine ASR
        transcription_result = await asr_service.transcribe(audio_data, language=language)

        logger.info(f"Transcription completed: {transcription_result[:100]}...")

        return JSONResponse(content={"text": transcription_result, "status": "success"})

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Transcription failed: {e}")
        raise HTTPException(status_code=500, detail=f"Transcription failed: {str(e)}")


@transcribe_router.post("/stream")
async def transcribe_stream(
    audio_file: UploadFile = File(...),
    language: str = "zh-TW",
    _: dict[str, Any] = Depends(verify_auth),
):
    """
    Real-time transcribe audio file using VolcEngine ASR with SSE streaming

    Args:
        audio_file: Audio file upload
        language: Language of the transcription, now support "zh-TW" and "zh-CN"

    Returns:
        SSE stream with real-time transcription results
    """
    try:
        # Read audio data first
        audio_data = await audio_file.read()

        if not audio_data:
            raise HTTPException(status_code=400, detail="Empty audio file")

        logger.info(
            f"Processing streaming audio file: {audio_file.filename}, "
            f"content_type: {audio_file.content_type}, size: {len(audio_data)} bytes"
        )

        # Create audio chunks generator (simulate real-time chunks)
        async def audio_chunks_generator() -> AsyncGenerator[bytes, None]:
            """Generate audio chunks from the uploaded file"""
            chunk_size = 4096  # 4KB chunks
            for i in range(0, len(audio_data), chunk_size):
                chunk = audio_data[i : i + chunk_size]
                yield chunk
                # Simulate real-time streaming with small delay
                await asyncio.sleep(0.1)

        # Create SSE response generator
        async def sse_generator():
            """Generate SSE-formatted responses"""
            try:
                async for result in asr_service.transcribe_stream(audio_chunks_generator(), language):
                    # Format as SSE
                    event = result.get("event", "message")
                    data = result.get("data", "")
                    event_id = result.get("id", "")

                    # Convert data to JSON string if it's a dict
                    if isinstance(data, dict):
                        data = json.dumps(data, ensure_ascii=False)

                    # Format SSE message
                    sse_message = f"event: {event}\ndata: {data}\nid: {event_id}\n\n"
                    yield sse_message

                    # If this is the final message, break
                    if event == "done" or event == "error":
                        break

            except Exception as e:
                logger.error(f"SSE streaming failed: {e}")
                error_message = f"event: error\ndata: {json.dumps({'error': str(e)}, ensure_ascii=False)}\nid: 0\n\n"
                yield error_message

        return StreamingResponse(sse_generator(), media_type="text/event-stream")

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Streaming transcription failed: {e}")
        raise HTTPException(status_code=500, detail=f"Streaming transcription failed: {str(e)}")


@transcribe_router.websocket("/ws")
async def transcribe_websocket(websocket: WebSocket, language: str = "zh-TW"):
    """
    WebSocket endpoint for real-time audio streaming transcription

    Args:
        websocket: WebSocket connection
        language: Language code (zh-TW or zh-CN)
    """
    await websocket.accept()
    logger.warning(f"WebSocket connection established for language: {language}")

    try:
        # Create a queue for audio chunks
        audio_queue = asyncio.Queue()

        # Create audio chunks generator from queue
        async def audio_chunks_generator() -> AsyncGenerator[bytes, None]:
            """Generate audio chunks from WebSocket messages"""
            while True:
                try:
                    # Wait for audio chunk with timeout
                    chunk = await asyncio.wait_for(audio_queue.get(), timeout=30.0)
                    logger.debug(f"Generator received audio chunk: {len(chunk)} bytes, {audio_queue.qsize()} chunks in queue")

                    if chunk is None:  # Signal to stop
                        logger.debug("Generator break")
                        break
                    yield chunk
                    logger.debug("Generator yield")
                except asyncio.TimeoutError:
                    logger.warning("No audio data received for 30 seconds, closing connection")
                    logger.debug("Generator error break")
                    break

        # Start transcription task
        transcription_task = asyncio.create_task(process_transcription_stream(websocket, audio_chunks_generator(), language))

        # Handle incoming WebSocket messages
        while True:
            try:
                # Receive message from WebSocket
                message = await websocket.receive()

                if message["type"] == "websocket.receive":
                    if "bytes" in message:
                        # Audio data received
                        audio_chunk = message["bytes"]
                        await audio_queue.put(audio_chunk)
                        logger.debug(f"Received audio chunk: {len(audio_chunk)} bytes, {audio_queue.qsize()} chunks in queue")

                    elif "text" in message:
                        # Text message received (could be control commands)
                        text_data = message["text"]
                        try:
                            data = json.loads(text_data)
                            if data.get("type") == "stop":
                                logger.info("Received stop signal")
                                await audio_queue.put(None)  # Signal to stop
                                break
                        except json.JSONDecodeError:
                            logger.warning(f"Invalid JSON received: {text_data}")

            except WebSocketDisconnect:
                logger.info("WebSocket disconnected")
                break
            except Exception as e:
                logger.error(f"Error handling WebSocket message: {e}")
                await websocket.send_text(json.dumps({"type": "error", "message": str(e)}))
                break

        # Cancel transcription task
        transcription_task.cancel()
        try:
            await transcription_task
        except asyncio.CancelledError:
            pass

    except Exception as e:
        logger.error(f"WebSocket transcription failed: {e}")
        try:
            await websocket.send_text(json.dumps({"type": "error", "message": str(e)}))
        except Exception:
            pass
    finally:
        try:
            await websocket.close()
        except Exception:
            pass


async def process_transcription_stream(websocket: WebSocket, audio_chunks: AsyncGenerator[bytes, None], language: str):
    """
    Process transcription stream and send results via WebSocket
    """
    try:
        async for result in asr_service.transcribe_stream(audio_chunks, language):
            print("[OOO]", result)
            # Send result via WebSocket
            await websocket.send_text(json.dumps(result, ensure_ascii=False))

            # If this is the final message, break
            if result.get("event") in ["error"]:
                logger.error(f"Error in transcription stream: {result.get('data')}")
                break

    except asyncio.CancelledError:
        logger.info("Transcription stream cancelled")
    except Exception as e:
        logger.error(f"Error in transcription stream: {e}")
        try:
            await websocket.send_text(json.dumps({"type": "error", "message": str(e)}))
        except Exception:
            pass
