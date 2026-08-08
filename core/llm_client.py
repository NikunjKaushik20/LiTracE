from typing import TypeVar

from openai import OpenAI
from pydantic import BaseModel
from tenacity import retry, stop_after_attempt, wait_exponential

from .config import settings

T = TypeVar("T", bound=BaseModel)

_client: OpenAI | None = None


def get_client() -> OpenAI:
    global _client
    if _client is None:
        if not settings.openai_api_key:
            raise RuntimeError(
                "OPENAI_API_KEY is not set. Copy .env.example to .env and fill it in."
            )
        _client = OpenAI(api_key=settings.openai_api_key)
    return _client


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=20))
def structured_completion(
    system: str,
    user: str,
    response_model: type[T],
    model: str | None = None,
    temperature: float = 0.3,
) -> T:
    """Call the LLM and parse the response into `response_model` (Pydantic)."""
    client = get_client()
    completion = client.beta.chat.completions.parse(
        model=model or settings.llm_model,
        temperature=temperature,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        response_format=response_model,
    )
    parsed = completion.choices[0].message.parsed
    if parsed is None:
        raise RuntimeError(f"LLM refused or failed to produce structured output: {completion}")
    return parsed


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=20))
def embed_texts(texts: list[str], model: str = "text-embedding-3-small") -> list[list[float]]:
    if not texts:
        return []
    client = get_client()
    resp = client.embeddings.create(model=model, input=texts)
    return [item.embedding for item in resp.data]


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=20))
def text_completion(
    system: str,
    user: str,
    model: str | None = None,
    temperature: float = 0.4,
) -> str:
    """Plain free-text completion (used for final prose assembly)."""
    client = get_client()
    completion = client.chat.completions.create(
        model=model or settings.llm_model,
        temperature=temperature,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
    )
    return completion.choices[0].message.content or ""
