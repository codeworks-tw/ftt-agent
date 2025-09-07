"""
VolcEngine ASR Service
High-level service for ASR transcription
"""

import logging

import opencc

from .client import AsrWsClient
from .constants import VOLCENGINE_URLS

logger = logging.getLogger(__name__)


class VolcEngineASRService:
    """VolcEngine ASR Service"""

    def __init__(self, url: str = VOLCENGINE_URLS["bigmodel_nostream"], segment_duration: int = 200):
        self.url = url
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

            async with AsrWsClient(self.url, self.segment_duration) as client:
                async for response in client.execute(audio_data):
                    # Debug logging
                    logger.info(f"Response received: {response.to_dict()}")

                    # Check for errors first
                    if response.code != 0:
                        error_msg = response.payload_msg.get("message", "Unknown error") if response.payload_msg else "Unknown error"
                        raise Exception(f"ASR Error: {error_msg}")

                    # Extract transcription text from response
                    if response.payload_msg:
                        logger.info(f"Payload message: {response.payload_msg}")

                        # Try different possible response formats
                        if "result" in response.payload_msg:
                            result = response.payload_msg["result"]
                            if isinstance(result, str):
                                transcription_results.append(result)
                            elif isinstance(result, dict):
                                if "text" in result:
                                    transcription_results.append(result["text"])
                                elif "transcript" in result:
                                    transcription_results.append(result["transcript"])
                        elif "text" in response.payload_msg:
                            transcription_results.append(response.payload_msg["text"])
                        elif "transcript" in response.payload_msg:
                            transcription_results.append(response.payload_msg["transcript"])
                        elif "utterances" in response.payload_msg:
                            # Handle utterances format
                            utterances = response.payload_msg["utterances"]
                            if isinstance(utterances, list):
                                for utterance in utterances:
                                    if isinstance(utterance, dict) and "text" in utterance:
                                        transcription_results.append(utterance["text"])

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
