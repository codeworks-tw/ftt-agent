"""
VolcEngine ASR WebSocket Client
Main client implementation for ASR processing
"""

import asyncio
import logging
from collections import deque
from typing import AsyncGenerator, List

import aiohttp

from .constants import DEFAULT_SAMPLE_RATE, VOLCENGINE_URLS
from .protocol import AsrResponse, RequestBuilder, ResponseParser
from .utils import CommonUtils

logger = logging.getLogger(__name__)


class AsrWsClient:
    """VolcEngine ASR WebSocket Client"""

    def __init__(
        self, url: str = VOLCENGINE_URLS["bigmodel_nostream"], segment_duration: int = 200, keep_alive_on_last_message: bool = False
    ):
        self.seq = 1
        self.url = url
        self.segment_duration = segment_duration
        self.conn = None
        self.session = None
        self.keep_alive_on_last_message = keep_alive_on_last_message
        self.audio_queue = deque()
        self.queue_processing = False

    async def __aenter__(self):
        self.session = aiohttp.ClientSession()
        return self

    async def __aexit__(self, exc_type, exc, tb):
        if self.conn and not self.conn.closed:
            await self.conn.close()
        if self.session and not self.session.closed:
            await self.session.close()

    async def read_audio_data(self, audio_data: bytes) -> bytes:
        """Read and process audio data"""
        try:
            logger.info(f"Processing audio data: {len(audio_data)} bytes")
            if format == "wav" and not CommonUtils.judge_wav(audio_data):
                logger.info("Converting audio to WAV format...")
                audio_data = CommonUtils.convert_wav_with_path(audio_data, DEFAULT_SAMPLE_RATE)
            else:
                logger.info("Audio data is already in WAV format")

            return audio_data
        except Exception as e:
            logger.error(f"Failed to read audio data: {e}")
            raise

    def get_segment_size(self, content: bytes) -> int:
        """Calculate segment size based on audio content"""
        try:
            channel_num, samp_width, frame_rate, _, _ = CommonUtils.read_wav_info(content)[:5]
            size_per_sec = channel_num * samp_width * frame_rate
            segment_size = size_per_sec * self.segment_duration // 1000
            return segment_size
        except Exception as e:
            logger.error(f"Failed to calculate segment size: {e}")
            raise

    def get_pcm_segment_size(self, channels: int = 1, sample_width: int = 2, frame_rate: int = 16000) -> int:
        """
        Calculate segment size (in bytes) for raw PCM audio based on segment duration (ms)

        :param pcm_bytes: raw PCM data
        :param channels: number of channels (default 1)
        :param sample_width: bytes per sample (default 2 for 16-bit PCM)
        :param frame_rate: sample rate in Hz (default 16000)
        :return: number of bytes per segment
        """
        try:
            bytes_per_sec = channels * sample_width * frame_rate
            segment_size = bytes_per_sec * self.segment_duration // 1000
            return segment_size
        except Exception as e:
            logger.error(f"Failed to calculate PCM segment size: {e}")
            raise

    async def create_connection(self) -> None:
        """Create WebSocket connection"""
        headers = RequestBuilder.new_auth_headers()
        try:
            self.conn = await self.session.ws_connect(self.url, headers=headers)
            logger.info(f"Connected to {self.url}")
        except Exception as e:
            logger.error(f"Failed to connect to WebSocket: {e}")
            raise

    async def send_full_client_request(self) -> None:
        """Send full client request"""
        request = RequestBuilder.new_full_client_request(self.seq)
        self.seq += 1
        try:
            await self.conn.send_bytes(request)
            logger.info(f"Sent full client request with seq: {self.seq - 1}")

            msg = await self.conn.receive()
            if msg.type == aiohttp.WSMsgType.BINARY:
                response = ResponseParser.parse_response(msg.data)
                logger.info(f"Received response: {response.to_dict()}")
            else:
                logger.error(f"Unexpected message type: {msg.type}")
        except Exception as e:
            logger.error(f"Failed to send full client request: {e}")
            raise

    async def send_messages(self, segment_size: int, content: bytes) -> AsyncGenerator[None, None]:
        """Send audio messages"""
        audio_segments = self.split_audio(content, segment_size)
        total_segments = len(audio_segments)

        for i, segment in enumerate(audio_segments):
            is_last = i == total_segments - 1
            request = RequestBuilder.new_audio_only_request(self.seq, segment, is_last=is_last)
            await self.conn.send_bytes(request)
            logger.info(f"Sent audio segment with seq: {self.seq} (last: {is_last})")

            if not is_last:
                self.seq += 1

            await asyncio.sleep(self.segment_duration / 1000)
            yield

    async def recv_messages(self) -> AsyncGenerator[AsrResponse, None]:
        """Receive messages from WebSocket"""
        try:
            async for msg in self.conn:
                logger.info(f"Received message type: {msg.type}")
                if msg.type == aiohttp.WSMsgType.BINARY:
                    logger.info(f"Binary message size: {len(msg.data)} bytes")
                    response = ResponseParser.parse_response(msg.data)
                    logger.info(f"Parsed response: {response.to_dict()}")
                    yield response

                    if response.is_last_package or response.code != 0:
                        if not self.keep_alive_on_last_message:
                            logger.info("Stopping message reception - last package or error")
                            break
                elif msg.type == aiohttp.WSMsgType.ERROR:
                    logger.error(f"WebSocket error: {msg.data}")
                    break
                elif msg.type == aiohttp.WSMsgType.CLOSED:
                    logger.info("WebSocket connection closed")
                    break
                else:
                    logger.warning(f"Unexpected message type: {msg.type}")
        except Exception as e:
            logger.error(f"Error receiving messages: {e}")
            raise

    async def start_audio_stream(self, segment_size: int, content: bytes) -> AsyncGenerator[AsrResponse, None]:
        """Start audio streaming and return responses"""
        try:
            async def sender():
                async for _ in self.send_messages(segment_size, content):
                    pass

            # Start sending and receiving tasks
            sender_task = asyncio.create_task(sender())

            async for response in self.recv_messages():
                yield response
        except Exception as e:
            logger.error(f"Error in start_audio_stream: {e}")
            raise
        finally:
            sender_task.cancel()
            try:
                await sender_task
            except asyncio.CancelledError:
                pass

    async def add_audio_chunk(self, audio_chunk: bytes, is_last: bool = False) -> None:
        """Add audio chunk to the processing queue"""
        self.audio_queue.append((audio_chunk, is_last))
        logger.debug(f"Added audio chunk to queue: {len(audio_chunk)} bytes, is_last: {is_last}")

    async def start_audio_stream_queue(self) -> AsyncGenerator[AsrResponse, None]:
        """Process audio chunks from queue and return responses"""
        if self.queue_processing:
            logger.warning("Queue processing already started")
            return

        self.queue_processing = True
        
        try:
            async def sender():
                while self.audio_queue or self.queue_processing:
                    if not self.audio_queue:
                        await asyncio.sleep(0.01)  # Small delay to prevent busy waiting
                        continue
                    
                    audio_chunk, is_last = self.audio_queue.popleft()
                    segment_size = self.get_pcm_segment_size()
                    
                    # Split audio into segments and send
                    audio_segments = self.split_audio(audio_chunk, segment_size)
                    total_segments = len(audio_segments)
                    
                    for i, segment in enumerate(audio_segments):
                        segment_is_last = is_last and (i == total_segments - 1)
                        request = RequestBuilder.new_audio_only_request(self.seq, segment, is_last=segment_is_last)
                        await self.conn.send_bytes(request)
                        logger.debug(f"Sent audio segment with seq: {self.seq} (last: {segment_is_last})")
                        
                        if not segment_is_last:
                            self.seq += 1
                        
                        await asyncio.sleep(self.segment_duration / 1000)
                    
                    # If this was the last chunk, stop processing
                    if is_last:
                        logger.debug("Last audio chunk processed, stopping sender")
                        break

            # Start sending task
            sender_task = asyncio.create_task(sender())

            # Receive responses
            async for response in self.recv_messages():
                yield response
                
        except Exception as e:
            logger.error(f"Error in start_audio_stream_queue: {e}")
            raise
        finally:
            self.queue_processing = False
            sender_task.cancel()
            try:
                await sender_task
            except asyncio.CancelledError:
                pass

    @staticmethod
    def split_audio(data: bytes, segment_size: int) -> List[bytes]:
        """Split audio data into segments"""
        if segment_size <= 0:
            return []

        segments = []
        for i in range(0, len(data), segment_size):
            end = i + segment_size
            if end > len(data):
                end = len(data)
            segments.append(data[i:end])
        return segments

    async def execute(self, audio_data: bytes) -> AsyncGenerator[AsrResponse, None]:
        """Execute ASR transcription"""
        if not audio_data:
            raise ValueError("Audio data is empty")

        if not self.url:
            raise ValueError("URL is empty")

        self.seq = 1

        try:
            # 1. Read audio file
            content = await self.read_audio_data(audio_data)

            # 2. Calculate segment size
            segment_size = self.get_segment_size(content)

            # 3. Create WebSocket connection
            await self.create_connection()

            # 4. Send full client request
            await self.send_full_client_request()

            # 5. Start audio stream processing
            async for response in self.start_audio_stream(segment_size, content):
                yield response

        except Exception as e:
            logger.error(f"Error in ASR execution: {e}")
            raise
        finally:
            if self.conn:
                await self.conn.close()
