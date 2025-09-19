"""
Utility functions for VolcEngine ASR
Audio processing and binary data handling
"""

import asyncio
import gzip
import os
import struct
import subprocess
import tempfile
from typing import Tuple


class CommonUtils:
    @staticmethod
    def gzip_compress(data: bytes) -> bytes:
        """Compress data using gzip"""
        return gzip.compress(data)

    @staticmethod
    def gzip_decompress(data: bytes) -> bytes:
        """Decompress gzip data"""
        return gzip.decompress(data)

    @staticmethod
    def judge_wav(data: bytes) -> bool:
        """Check if data is WAV format"""
        if len(data) < 44:
            return False
        return data[:4] == b"RIFF" and data[8:12] == b"WAVE"

    @staticmethod
    def convert_wav_with_path(audio_data: bytes, sample_rate: int = 16000) -> bytes:
        """Convert audio data to WAV format using ffmpeg"""
        try:
            # print(f"Converting audio data: {len(audio_data)} bytes to WAV format")
            # Create temporary file for output under a dedicated folder
            output_dir = os.getenv("ASR_TMP_DIR", os.path.join(os.getcwd(), "asr_tmp"))
            os.makedirs(output_dir, exist_ok=True)
            # Create temporary file for input
            with tempfile.NamedTemporaryFile(dir=output_dir, suffix=".audio", delete=False) as temp_input:
                temp_input.write(audio_data)
                temp_input_path = temp_input.name

            with tempfile.NamedTemporaryFile(dir=output_dir, suffix=".wav", delete=False) as temp_output:
                temp_output_path = temp_output.name

            try:
                # Use ffmpeg to convert
                cmd = [
                    "ffmpeg",
                    "-v",
                    "quiet",
                    "-y",
                    "-i",
                    temp_input_path,
                    "-acodec",
                    "pcm_s16le",
                    "-ac",
                    "1",
                    "-ar",
                    str(sample_rate),
                    "-f",
                    "wav",
                    temp_output_path,
                ]
                print(f"Running ffmpeg command: {' '.join(cmd)}")
                result = subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

                # Read the converted WAV file
                with open(temp_output_path, "rb") as f:
                    wav_data = f.read()

                print(f"Converted WAV data: {len(wav_data)} bytes")
                return wav_data

            finally:
                # Clean up temporary files
                try:
                    pass
                    # os.unlink(temp_input_path)
                    # os.unlink(temp_output_path)
                except OSError:
                    pass

        except subprocess.CalledProcessError as e:
            print(f"FFmpeg error: {e.stderr.decode()}")
            raise RuntimeError(f"Audio conversion failed: {e.stderr.decode()}")
        except Exception as e:
            print(f"Audio processing error: {e}")
            raise RuntimeError(f"Audio processing failed: {e}")

    @staticmethod
    def convert_pcm_pipe(audio_data: bytes, sample_rate: int = 16000) -> bytes:
        """Convert a WebM/PCM chunk to raw PCM via FFmpeg pipe (no temp files)."""
        try:
            cmd = [
                "ffmpeg",
                "-f",
                "webm",  # input format
                "-i",
                "pipe:0",  # read from stdin
                "-acodec",
                "pcm_s16le",
                "-ac",
                "1",
                "-ar",
                str(sample_rate),
                "-f",
                "s16le",  # raw PCM output
                "pipe:1",  # write to stdout
            ]

            process = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

            # feed chunk and read PCM output
            pcm_data, err = process.communicate(input=audio_data)

            if process.returncode != 0:
                raise RuntimeError(f"FFmpeg failed: {err.decode(errors='ignore')}")

            print(f"Converted PCM data: {len(pcm_data)} bytes")
            return pcm_data

        except Exception as e:
            print(f"Audio processing error: {e}")
            raise RuntimeError(f"Audio processing failed: {e}")

    @staticmethod
    def read_wav_info(data: bytes) -> Tuple[int, int, int, int, bytes]:
        """Read WAV file information"""
        if len(data) < 44:
            raise ValueError("Invalid WAV file: too short")

        # Parse WAV header
        chunk_id = data[:4]
        if chunk_id != b"RIFF":
            raise ValueError("Invalid WAV file: not RIFF format")

        format_ = data[8:12]
        if format_ != b"WAVE":
            raise ValueError("Invalid WAV file: not WAVE format")

        # Parse fmt subchunk
        audio_format = struct.unpack("<H", data[20:22])[0]
        num_channels = struct.unpack("<H", data[22:24])[0]
        sample_rate = struct.unpack("<I", data[24:28])[0]
        bits_per_sample = struct.unpack("<H", data[34:36])[0]

        # Find data subchunk
        pos = 36
        while pos < len(data) - 8:
            subchunk_id = data[pos : pos + 4]
            subchunk_size = struct.unpack("<I", data[pos + 4 : pos + 8])[0]
            if subchunk_id == b"data":
                wave_data = data[pos + 8 : pos + 8 + subchunk_size]
                return (
                    num_channels,
                    bits_per_sample // 8,
                    sample_rate,
                    subchunk_size // (num_channels * (bits_per_sample // 8)),
                    wave_data,
                )
            pos += 8 + subchunk_size

        raise ValueError("Invalid WAV file: no data subchunk found")

    @staticmethod
    def split_audio(data: bytes, segment_size: int) -> list[bytes]:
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
