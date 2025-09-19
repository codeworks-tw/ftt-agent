"""
VolcEngine ASR Protocol Constants
Based on the Python WebSocket implementation
"""

# Default sample rate
DEFAULT_SAMPLE_RATE = 16000


# Protocol version
class ProtocolVersion:
    V1 = 0b0001


# Message types
class MessageType:
    CLIENT_FULL_REQUEST = 0b0001
    CLIENT_AUDIO_ONLY_REQUEST = 0b0010
    SERVER_FULL_RESPONSE = 0b1001
    SERVER_ERROR_RESPONSE = 0b1111


# Message type specific flags
class MessageTypeSpecificFlags:
    NO_SEQUENCE = 0b0000
    POS_SEQUENCE = 0b0001
    NEG_SEQUENCE = 0b0010
    NEG_WITH_SEQUENCE = 0b0011


# Serialization types
class SerializationType:
    NO_SERIALIZATION = 0b0000
    JSON = 0b0001


# Compression types
class CompressionType:
    GZIP = 0b0001


# Configuration
class Config:
    def __init__(self):
        # VolcEngine credentials
        self.auth = {
            # "app_key": "1628365798",
            # "access_key": "RhCt5asGu4nz15FkoNCU1dQoMv14F5O0"
            "app_key": "5857684552",
            "access_key": "Qs5W636EcVq_UJRBFMlSfqajbRXARMvU",
        }

    @property
    def app_key(self) -> str:
        return self.auth["app_key"]

    @property
    def access_key(self) -> str:
        return self.auth["access_key"]


# WebSocket URLs
VOLCENGINE_URLS = {
    # volcengine endpoints
    # "bigmodel": "wss://openspeech.bytedance.com/api/v3/sauc/bigmodel",
    # "bigmodel_async": "wss://openspeech.bytedance.com/api/v3/sauc/bigmodel_async",
    # "bigmodel_nostream": "wss://openspeech.bytedance.com/api/v3/sauc/bigmodel_nostream",

    #  byteplus endpoints
    "bigmodel_nostream": "wss://voice.ap-southeast-1.bytepluses.com/api/v3/sauc/bigmodel_nostream",
    "bigmodel": "wss://voice.ap-southeast-1.bytepluses.com/api/v3/sauc/bigmodel"
}

# Default configuration
config = Config()
