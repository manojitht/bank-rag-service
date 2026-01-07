from openai import OpenAI
from src.config import settings

class ModelFactory:
    def openai_client(self) -> OpenAI:
        if not settings.OPENAI_API_KEY:
            raise ValueError("OPENAI_API_KEY is not set and configured")
        return OpenAI(api_key=settings.OPENAI_API_KEY)
    
    def openai_model_name(self) -> str:
        return settings.OPENAI_MODEL
    
    