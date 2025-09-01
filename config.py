import os

from ollama import Client


class OllamaConfig:
    """Configuration class for Ollama connection"""

    def __init__(self, host: str = "http://192.168.68.121:11434"):
        self.host = host
        self.client = None

    def setup_client(self) -> Client:
        """Setup and return Ollama client"""
        # Set environment variable for ollama package
        os.environ["OLLAMA_HOST"] = self.host

        # Create client instance
        self.client = Client(host=self.host)
        return self.client

    def test_connection(self) -> bool:
        """Test connection to Ollama server"""
        try:
            if not self.client:
                self.setup_client()

            # Try to list models to test connection
            _ = self.client.list()
            # print(f"✅ Connected to Ollama at {self.host}")

            # # Handle different response formats
            # if hasattr(models_response, 'models'):
            #     # Response has a models attribute (list of Model objects)
            #     model_names = [model.model for model in models_response.models]
            #     print(f"📋 Available models: {model_names}")
            # elif isinstance(models_response, list):
            #     # Direct list of Model objects
            #     model_names = [model.model for model in models_response]
            #     print(f"📋 Available models: {model_names}")
            # elif isinstance(models_response, dict) and 'models' in models_response:
            #     # Dictionary format
            #     model_names = [model.get('name', 'Unknown') for model in models_response['models']]
            #     print(f"📋 Available models: {model_names}")
            # else:
            #     print(f"📋 Models response: {models_response}")
            return True
        except Exception as e:
            print(f"❌ Failed to connect to Ollama at {self.host}: {e}")
            return False

    def get_available_models(self) -> list:
        """Get list of available models"""
        try:
            if not self.client:
                self.setup_client()

            models_response = self.client.list()

            # Handle different response formats
            if hasattr(models_response, "models"):
                # Response has a models attribute (list of Model objects)
                return [model.model for model in models_response.models]
            elif isinstance(models_response, list):
                # Direct list of Model objects
                return [model.model for model in models_response]
            elif isinstance(models_response, dict) and "models" in models_response:
                # Dictionary format
                return [model.get("name", "Unknown") for model in models_response["models"]]
            else:
                print(f"⚠️  Unexpected response format: {models_response}")
                return []
        except Exception as e:
            print(f"❌ Error getting models: {e}")
            return []


# Default configuration
DEFAULT_OLLAMA_HOST = "http://192.168.68.121:11434"
ollama_config = OllamaConfig(DEFAULT_OLLAMA_HOST)
