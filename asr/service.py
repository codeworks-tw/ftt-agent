"""
VolcEngine ASR Service
High-level service for ASR transcription
"""

import asyncio
import logging
from typing import AsyncGenerator

import opencc

from .client import AsrWsClient
from .constants import VOLCENGINE_URLS

logger = logging.getLogger(__name__)


class VolcEngineASRService:
    """VolcEngine ASR Service"""

    def __init__(self, segment_duration: int = 200):
        self.segment_duration = segment_duration

    async def transcribe(self, audio_data: bytes, language: str = "zh-TW") -> str:
        """
        Transcribe audio data to text

        Args:
            audio_data: Raw audio data bytes

        Returns:
            Transcribed text string

        Raises:
            Exception: If transcription fails
        """
        try:
            transcription_results = []

            async with AsrWsClient(VOLCENGINE_URLS["bigmodel"], self.segment_duration) as client:
                async for response in client.execute(audio_data):
                    # Debug logging
                    logger.warning(f"Response received: {response.to_dict()}")

                    # Check for errors first
                    if response.code != 0:
                        error_msg = response.payload_msg.get("message", "Unknown error") if response.payload_msg else "Unknown error"
                        raise Exception(f"ASR Error: {error_msg}")

                    # Extract transcription text from response
                    if response.payload_msg:
                        logger.info(f"Payload message: {response.payload_msg}")
                        if "result" in response.payload_msg:
                            msg_result = response.payload_msg["result"]
                            if isinstance(msg_result, dict) and "text" in msg_result:
                                transcription_results.append(msg_result["text"])

                    # Stop if this is the last package
                    if response.is_last_package:
                        break

            # Combine all transcription results
            final_transcription = " ".join(transcription_results).strip()

            # if not final_transcription:
            # raise Exception("No transcription result received")

            match language:
                case "zh-TW":
                    final_transcription = self.translate_chinese_to(language, final_transcription)
                case "zh-CN":
                    final_transcription = self.translate_chinese_to(language, final_transcription)

            return final_transcription

        except Exception as e:
            logger.error(f"VolcEngine ASR transcription failed: {e}")
            raise Exception(f"Transcription failed: {str(e)}")

    async def transcribe_stream(self, audio_chunks: AsyncGenerator[bytes, None], language: str = "zh-TW") -> AsyncGenerator[dict, None]:
        """
        Real-time transcribe audio chunks to text with SSE streaming

        Args:
            audio_chunks: Async generator yielding audio data chunks
            language: Language code (zh-TW or zh-CN)

        Yields:
            dict: SSE-formatted transcription results
        """
        try:
            # Use streaming URL for real-time processing
            async with AsrWsClient(VOLCENGINE_URLS["bigmodel"], self.segment_duration, keep_alive_on_last_message=True) as client:
                # Initialize connection
                logger.debug("Creating transcribe_stream connection")
                await client.create_connection()
                await client.send_full_client_request()

                # Start the queue processing task
                queue_task = asyncio.create_task(self._process_audio_queue(client, audio_chunks))
                
                # Process responses from the queue
                accumulated_text = ""
                sequence_number = 0

                async for response in client.start_audio_stream_queue():
                    logger.debug(f"[OOO] Response from queue: {response.to_dict()}")
                    
                    # Check for errors
                    if response.code != 0:
                        error_msg = response.payload_msg.get("message", "Unknown error") if response.payload_msg else "Unknown error"
                        yield {"event": "error", "data": f"ASR Error: {error_msg}", "id": sequence_number}
                        return

                    # Extract transcription text from response
                    if response.payload_msg and "result" in response.payload_msg:
                        result = response.payload_msg["result"]
                        if isinstance(result, dict) and "text" in result:
                            current_text = result["text"]

                            # Apply language conversion if needed
                            if current_text:
                                if language == "zh-TW":
                                    current_text = self.translate_chinese_to(language, current_text)
                                elif language == "zh-CN":
                                    current_text = self.translate_chinese_to(language, current_text)

                            # Only yield if we have new text
                            if current_text and current_text != accumulated_text:
                                accumulated_text = current_text
                                sequence_number += 1

                                yield {
                                    "event": "transcription",
                                    "data": {
                                        "text": current_text,
                                        "is_final": response.is_last_package,
                                        "sequence": sequence_number,
                                        "timestamp": response.payload_msg.get("audio_info", {}).get("duration", 0),
                                    },
                                    "id": sequence_number,
                                }

                    # Check if this is the final package
                    if response.is_last_package:
                        yield {
                            "event": "done",
                            "data": {"final_text": accumulated_text, "total_sequence": sequence_number},
                            "id": sequence_number + 1,
                        }
                        logger.debug("[OOO] Response is_last_package")
                        break

                # Wait for queue processing to complete
                await queue_task
                print("[OOO] Transcribe stream end")
                
        except Exception as e:
            print(e)
            logger.error(f"Streaming transcription failed: {e}")
            yield {"event": "error", "data": f"Transcription failed: {str(e)}", "id": 0}

    async def _process_audio_queue(self, client: AsrWsClient, audio_chunks: AsyncGenerator[bytes, None]) -> None:
        """Process audio chunks and add them to the client's queue"""
        try:
            async for audio_chunk in audio_chunks:
                logger.debug(f"[OOO] Audio chunk received: {len(audio_chunk)} bytes")
                if not audio_chunk:
                    continue
                
                # Add chunk to queue (not the last one yet)
                await client.add_audio_chunk(audio_chunk, is_last=False)
            
            # Signal end of stream
            logger.debug("[OOO] All audio chunks processed, signaling end of stream")
            await client.add_audio_chunk(b"", is_last=True)
            
        except Exception as e:
            logger.error(f"Error processing audio queue: {e}")
            # Signal error by adding empty chunk with is_last=True
            await client.add_audio_chunk(b"", is_last=True)

    def translate_chinese_to(self, language: str, transcription: str) -> str:
        """Translate transcription to Traditional Chinese (zh-TW)"""
        if not transcription:
            return transcription
        try:
            # Create OpenCC converter from Simplified Chinese to Traditional Chinese
            if language == "zh-TW":
                converter = opencc.OpenCC("s2t")  # Simplified to Traditional
            else:
                converter = opencc.OpenCC("t2s")  # Traditional to Simplified
            return converter.convert(transcription)
        except Exception as e:
            logger.error(f"Translation failed: {e}")
            return transcription

    def get_name(self) -> str:
        """Get service name"""
        return "VolcEngine WebSocket ASR"

    def get_url(self) -> str:
        """Get current WebSocket URL"""
        return self.url

    def set_url(self, url: str) -> None:
        """Set WebSocket URL"""
        self.url = url

    def get_segment_duration(self) -> int:
        """Get current segment duration"""
        return self.segment_duration

    def set_segment_duration(self, duration: int) -> None:
        """Set segment duration"""
        self.segment_duration = duration


# Global service instance
asr_service = VolcEngineASRService()
