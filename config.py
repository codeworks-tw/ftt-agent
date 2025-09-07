import os

from ollama import Client


class Config:
    """Configuration class for the FTT Agent application"""

    # Redis Configuration
    REDIS_URL: str = os.getenv("REDIS_URL", "redis://:Hg@redis@localhost:6379")
    MONGO_URI: str = os.getenv("MONGO_URI", "mongodb://root:admin123@localhost:27017/ftt_agent?authSource=admin")
    # Ollama Configuration
    OLLAMA_URL: str = os.getenv("OLLAMA_URL", "http://192.168.68.121:11434")
    OLLAMA_MODEL: str = os.getenv("OLLAMA_MODEL", "gpt-oss:20b")

    # FTT API Configuration
    FTT_API_URL: str = os.getenv("FTT_API_URL", "https://ftt-dev.codeworkstw.com")


class OllamaConfig:
    """Configuration class for Ollama connection"""

    def __init__(self, host: str):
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
            print("✅ Connected to Ollama")
            return True
        except Exception as e:
            print(f"❌ Failed to connect to Ollama: {e}")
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


config = Config()
ollama_config = OllamaConfig(config.OLLAMA_URL)
