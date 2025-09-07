#!/usr/bin/env python3
"""
Test script for VolcEngine ASR implementation
"""

import asyncio
import sys
import os

# Add the current directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from asr.service import asr_service


async def test_asr():
    """Test the ASR service"""
    print("Testing VolcEngine ASR Service...")
    
    # Test service availability
    print(f"Service name: {asr_service.get_name()}")
    print(f"Service available: {asr_service.is_available()}")
    print(f"Service URL: {asr_service.get_url()}")
    print(f"Segment duration: {asr_service.get_segment_duration()}")
    
    # Test with a sample audio file (if available)
    sample_audio_path = "sample.wav"
    if os.path.exists(sample_audio_path):
        print(f"\nTesting with sample audio file: {sample_audio_path}")
        try:
            with open(sample_audio_path, 'rb') as f:
                audio_data = f.read()
            
            print(f"Audio file size: {len(audio_data)} bytes")
            result = await asr_service.transcribe(audio_data)
            print(f"Transcription result: {result}")
        except Exception as e:
            print(f"Transcription failed: {e}")
    else:
        print(f"\nNo sample audio file found at {sample_audio_path}")
        print("You can test with a real audio file by placing it at this location")


if __name__ == "__main__":
    asyncio.run(test_asr())
