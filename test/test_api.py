#!/usr/bin/env python3
"""
Test script for the API endpoint
"""

import asyncio
import os

import aiohttp


async def test_api():
    """Test the API endpoint"""
    print("Testing API endpoint...")
    
    # Test with sample.wav
    sample_audio_path = "sample.wav"
    if os.path.exists(sample_audio_path):
        print(f"Testing with sample audio file: {sample_audio_path}")
        
        async with aiohttp.ClientSession() as session:
            with open(sample_audio_path, 'rb') as f:
                data = aiohttp.FormData()
                data.add_field('audio_file', f, filename='sample.wav', content_type='audio/wav')
                
                try:
                    async with session.post('http://localhost:8080/transcribe', data=data) as response:
                        print(f"Response status: {response.status}")
                        if response.status == 200:
                            result = await response.json()
                            print(f"Transcription result: {result}")
                        else:
                            error_text = await response.text()
                            print(f"Error: {error_text}")
                except Exception as e:
                    print(f"Request failed: {e}")
    else:
        print(f"No sample audio file found at {sample_audio_path}")

if __name__ == "__main__":
    asyncio.run(test_api())
