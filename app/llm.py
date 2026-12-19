"""A thin wrapper over any OpenAI-compatible chat API that returns JSON."""

from typing import Protocol


class LLMUnavailableError(Exception):
    """The LLM API could not answer: rate limit, outage, network or auth problem."""

    def __init__(self, message: str, rate_limited: bool = False):
        super().__init__(message)
        self.rate_limited = rate_limited


class LLM(Protocol):
    def complete_json(self, messages: list[dict]) -> str: ...


class OpenAICompatibleLLM:
    """Works with OpenAI, Gemini, Groq, OpenRouter: only base_url and model change."""

    def __init__(self, api_key: str, model: str, base_url: str = "", temperature: float = 0.2):
        from openai import OpenAI

        self._client = OpenAI(api_key=api_key, base_url=base_url or None, timeout=60, max_retries=2)
        self._model = model
        self._temperature = temperature

    def complete_json(self, messages: list[dict]) -> str:
        import openai

        try:
            response = self._client.chat.completions.create(
                model=self._model,
                messages=messages,
                temperature=self._temperature,
                response_format={"type": "json_object"},
            )
        except openai.RateLimitError as e:
            raise LLMUnavailableError("LLM rate limit reached, try again later", rate_limited=True) from e
        except openai.AuthenticationError as e:
            raise LLMUnavailableError("LLM API key was rejected (401), check LLM_API_KEY") from e
        except openai.NotFoundError as e:
            raise LLMUnavailableError(f"LLM model not found: {self._model}, check LLM_MODEL") from e
        except openai.APIError as e:
            raise LLMUnavailableError(f"LLM API error: {type(e).__name__}") from e
        return response.choices[0].message.content or ""
