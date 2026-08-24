from dataclasses import dataclass, field
from typing import AsyncGenerator, Optional
from abc import ABC, abstractmethod
import httpx
from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)

@dataclass
class LLMResponse:
    content: str
    model: str
    usage: dict = field(default_factory=dict)

class LLMProvider(ABC):
    @abstractmethod
    async def generate(self, system_prompt: str, user_prompt: str) -> LLMResponse: ...
    
    @abstractmethod
    async def generate_stream(self, system_prompt: str, user_prompt: str) -> AsyncGenerator[str, None]: ...

class OllamaProvider(LLMProvider):
    def __init__(self, base_url: str, model: str):
        self.base_url = base_url.rstrip('/')
        self.model = model
    
    async def generate(self, system_prompt: str, user_prompt: str) -> LLMResponse:
        full_prompt = f"{system_prompt}\n\n{user_prompt}"
        timeout = httpx.Timeout(300.0, connect=30.0)
        async with httpx.AsyncClient(timeout=timeout) as client:
            try:
                resp = await client.post(
                    f"{self.base_url}/api/generate",
                    json={"model": self.model, "prompt": full_prompt, "stream": False},
                )
                resp.raise_for_status()
                data = resp.json()
                return LLMResponse(
                    content=data.get("response", ""),
                    model=self.model,
                    usage={"eval_count": data.get("eval_count", 0)},
                )
            except httpx.ConnectError:
                logger.warning("Ollama not reachable, returning fallback response")
                return LLMResponse(
                    content="[LLM unavailable - Ollama is not running. Start with: ollama serve]",
                    model=self.model,
                )
            except httpx.TimeoutException:
                logger.warning("Ollama generation timed out")
                return LLMResponse(
                    content="[LLM generation timed out. The local model is taking too long to generate a response. Consider using a smaller model like llama3.2 or deepseek-coder.]",
                    model=self.model,
                )
            except Exception as e:
                logger.error(f"Error generating LLM response: {e}")
                return LLMResponse(
                    content=f"[Error during generation: {str(e)}]",
                    model=self.model,
                )
    
    async def generate_stream(self, system_prompt: str, user_prompt: str) -> AsyncGenerator[str, None]:
        full_prompt = f"{system_prompt}\n\n{user_prompt}"
        async with httpx.AsyncClient(timeout=120.0) as client:
            async with client.stream(
                "POST",
                f"{self.base_url}/api/generate",
                json={"model": self.model, "prompt": full_prompt, "stream": True},
            ) as resp:
                async for line in resp.aiter_lines():
                    if line:
                        import json
                        data = json.loads(line)
                        if token := data.get("response"):
                            yield token

_llm_instance: Optional[LLMProvider] = None

def get_llm_provider() -> LLMProvider:
    global _llm_instance
    if _llm_instance is None:
        settings = get_settings()
        if settings.llm_provider == "ollama":
            _llm_instance = OllamaProvider(settings.ollama_base_url, settings.ollama_model)
        else:
            raise ValueError(f"Unknown LLM provider: {settings.llm_provider}")
    return _llm_instance
