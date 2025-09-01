#!/usr/bin/env python3
"""
Test script to verify Ollama connection
"""

from config import ollama_config


def test_ollama_connection():
    """Test the connection to Ollama and display available models"""
    print("🔍 Testing Ollama connection...")
    print(f"📍 Target: {ollama_config.host}")
    print("-" * 50)
    
    # Test connection
    if ollama_config.test_connection():
        print("\n✅ Connection successful!")
        
        # Get available models
        models = ollama_config.get_available_models()
        if models:
            print(f"\n📋 Available models ({len(models)}):")
            for i, model in enumerate(models, 1):
                print(f"  {i}. {model}")
        else:
            print("\n⚠️  No models found")
    else:
        print("\n❌ Connection failed!")
        print("\n💡 Troubleshooting tips:")
        print("  1. Make sure Ollama is running on the target machine")
        print("  2. Check if the IP address is correct")
        print("  3. Verify port 11434 is accessible")
        print("  4. Check firewall settings")


if __name__ == "__main__":
    test_ollama_connection()
