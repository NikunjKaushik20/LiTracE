from typing import TypeVar

from openai import BadRequestError, OpenAI
from pydantic import BaseModel
from tenacity import retry, stop_after_attempt, wait_exponential

from .config import settings

T = TypeVar("T", bound=BaseModel)

_client: OpenAI | None = None

# Some models (verified directly against the API: gpt-5.6-luna) reject any
# temperature other than their default (1) with a 400. Rather than hardcode
# a list of which model families do this — that list would go stale — we
# detect it empirically on first use per model and stop sending temperature
# for that model afterward, instead of eating a failed call every time.
_no_custom_temperature: set[str] = set()


def get_client() -> OpenAI:
    global _client
    if _client is None:
        if not settings.openai_api_key:
            raise RuntimeError(
                "OPENAI_API_KEY is not set. Copy .env.example to .env and fill it in."
            )
        _client = OpenAI(api_key=settings.openai_api_key)
    return _client


def _call_with_temperature_fallback(fn, model: str, temperature: float, **kwargs):
    call_kwargs = dict(model=model, **kwargs)
    if model not in _no_custom_temperature:
        call_kwargs["temperature"] = temperature
    try:
        return fn(**call_kwargs)
    except BadRequestError as e:
        if "temperature" in call_kwargs and "temperature" in str(e).lower():
            _no_custom_temperature.add(model)
            call_kwargs.pop("temperature")
            return fn(**call_kwargs)
        raise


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
    resolved_model = model or settings.llm_model
    completion = _call_with_temperature_fallback(
        client.beta.chat.completions.parse,
        resolved_model,
        temperature,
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


def verify_ready() -> None:
    """Fail fast and loud (before spending minutes on a pipeline run) if the
    key is missing or invalid. Without this, a bad key surfaces as an empty
    "successful" report only after the whole run completes — that's exactly
    what happened once already (see AscendantAgents.md/task history).

    Uses max_completion_tokens, not max_tokens — the latter is rejected
    outright by newer models (verified against gpt-5.6-luna) and
    max_completion_tokens is confirmed backward-compatible with gpt-4o-mini."""
    client = get_client()
    try:
        client.chat.completions.create(
            model=settings.llm_model,
            messages=[{"role": "user", "content": "hi"}],
            max_completion_tokens=5,
        )
    except Exception as e:
        raise RuntimeError(f"OpenAI API check failed — verify OPENAI_API_KEY in .env: {e}") from e


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=20))
def text_completion(
    system: str,
    user: str,
    model: str | None = None,
    temperature: float = 0.4,
) -> str:
    """Plain free-text completion (used for final prose assembly)."""
    client = get_client()
    resolved_model = model or settings.llm_model
    completion = _call_with_temperature_fallback(
        client.chat.completions.create,
        resolved_model,
        temperature,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
    )
    return completion.choices[0].message.content or ""
