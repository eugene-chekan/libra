"""A DeepSeek chat client that follows the experiment's descriptor protocol."""

import json
import time
from collections.abc import Callable
from dataclasses import dataclass
from types import SimpleNamespace
from typing import TYPE_CHECKING, Any

import httpx2

from app.config import Settings

# The SDK is imported where a client is made, so the server does not load it at start.
if TYPE_CHECKING:
    import openai

KEY_SETTING = "LIBRA_DEEPSEEK_API_KEY"
JSON_ATTEMPTS = 3
MAX_OUTPUT_TOKENS = 300
SDK_RETRIES = 5
TIMEOUT_SECONDS = 120
_UNAUTHORIZED = 401
_PAYMENT_REQUIRED = 402


@dataclass(frozen=True)
class Completion:
    """One answer, with what the log needs; tokens and seconds cover every attempt."""

    content: str
    data: dict
    model: str
    system_fingerprint: str | None
    prompt_tokens: int
    # None when the server leaves the field out of any attempt's usage.
    cache_hit_tokens: int | None
    completion_tokens: int
    seconds: float
    attempts: int


class MissingKeyError(Exception):
    """No API key is set."""


class StopRunError(Exception):
    """DeepSeek refused the key or the balance, so no later request can work."""


class InvalidOutputError(Exception):
    """Every attempt gave an answer that is not JSON, or JSON of the wrong shape."""

    def __init__(self, message: str, completion: Completion) -> None:
        super().__init__(message)
        # The last attempt's content, with empty `data`.
        self.completion = completion


class ChatStatusError(Exception):
    """The chat server answered with an error status."""

    def __init__(self, status_code: int) -> None:
        # Only the status: the server's message can repeat the key.
        super().__init__(f"the chat server answered {status_code}")
        self.status_code = status_code


class HttpChat:
    """A small chat client on httpx2, for the server, whose image has no `openai`.

    It has the one call `DeepSeek` makes: `chat.completions.create(**kwargs)`.
    """

    def __init__(
        self,
        key: str,
        base_url: str,
        timeout: float,
        transport: httpx2.BaseTransport | None = None,
    ) -> None:
        """Keep the key and the address.

        Args:
            key: The API key, sent as a bearer token.
            base_url: The API address, without "/chat/completions".
            timeout: Seconds to wait for each request.
            transport: Used in place of the network; tests pass a mock.
        """
        self._key = key
        self._url = base_url.rstrip("/") + "/chat/completions"
        self._timeout = timeout
        self._transport = transport
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

    def _create(self, *, extra_body: dict | None = None, **kwargs: Any) -> SimpleNamespace:
        with httpx2.Client(timeout=self._timeout, transport=self._transport) as client:
            response = client.post(
                self._url,
                json={**kwargs, **(extra_body or {})},
                headers={"Authorization": f"Bearer {self._key}"},
            )
        if response.is_error:
            raise ChatStatusError(response.status_code)
        data = response.json()
        usage = data.get("usage") or {}
        return SimpleNamespace(
            choices=[
                SimpleNamespace(message=SimpleNamespace(content=choice["message"]["content"]))
                for choice in data["choices"]
            ],
            model=data.get("model", ""),
            system_fingerprint=data.get("system_fingerprint"),
            usage=SimpleNamespace(
                prompt_tokens=usage.get("prompt_tokens", 0),
                completion_tokens=usage.get("completion_tokens", 0),
                **(
                    {"prompt_cache_hit_tokens": usage["prompt_cache_hit_tokens"]}
                    if "prompt_cache_hit_tokens" in usage
                    else {}
                ),
            ),
        )


class DeepSeek:
    """Asks the configured DeepSeek model for JSON, with thinking off and temperature 0."""

    def __init__(
        self, settings: Settings, client: "openai.OpenAI | HttpChat | None" = None
    ) -> None:
        """Check the key and build the SDK client.

        Args:
            settings: Names the key, the base URL and the model.
            client: Used in place of the SDK client; tests pass a fake.

        Raises:
            MissingKeyError: The key is not set.
        """
        key = settings.deepseek_api_key
        if key is None or not key.get_secret_value():
            raise MissingKeyError(f"set {KEY_SETTING} to a DeepSeek API key")
        self.model = settings.deepseek_model
        if client is None:
            import openai

            client = openai.OpenAI(
                api_key=key.get_secret_value(),
                base_url=settings.deepseek_base_url,
                max_retries=SDK_RETRIES,
                timeout=TIMEOUT_SECONDS,
            )
        self.client = client

    def complete_json(
        self, system: str, user: str, validate: Callable[[dict], object]
    ) -> Completion:
        """Send one prompt, and ask again while the answer is not usable JSON.

        Args:
            system: The instructions. JSON mode needs the word "json" in them.
            user: The text the instructions are about.
            validate: Raises `ValueError` for a JSON object of the wrong shape.

        Returns:
            The first answer that `validate` accepts.

        Raises:
            InvalidOutputError: `JSON_ATTEMPTS` answers in a row were not usable.
            StopRunError: The key was refused (401) or the balance is empty (402).
            openai.APIError: Any other failure the SDK's own retries did not cure.
            ChatStatusError: Any other error status, when the client is `HttpChat`.
        """
        started = time.perf_counter()
        prompt_tokens = completion_tokens = 0
        cache_hit_tokens: int | None = 0
        for attempt in range(1, JSON_ATTEMPTS + 1):
            response = self._request(system, user)
            prompt_tokens += response.usage.prompt_tokens
            completion_tokens += response.usage.completion_tokens
            # A DeepSeek field the SDK's types do not name.
            hit = getattr(response.usage, "prompt_cache_hit_tokens", None)
            cache_hit_tokens = (
                None if hit is None or cache_hit_tokens is None else cache_hit_tokens + hit
            )
            content = response.choices[0].message.content or ""
            data, problem = _parse(content, validate)
            completion = Completion(
                content=content,
                data=data,
                model=response.model,
                system_fingerprint=response.system_fingerprint,
                prompt_tokens=prompt_tokens,
                cache_hit_tokens=cache_hit_tokens,
                completion_tokens=completion_tokens,
                seconds=time.perf_counter() - started,
                attempts=attempt,
            )
            if problem is None:
                return completion
        raise InvalidOutputError(
            f"no usable answer in {JSON_ATTEMPTS} attempts: {problem}", completion
        )

    def _request(self, system: str, user: str) -> "openai.types.chat.ChatCompletion":
        try:
            return self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
                temperature=0,
                response_format={"type": "json_object"},
                max_tokens=MAX_OUTPUT_TOKENS,
                extra_body={"thinking": {"type": "disabled"}},
            )
        except Exception as exc:
            if not _stops_the_run(exc):
                raise
            status = exc.status_code
        # Raised outside the handler, and without the server's message: both the chained
        # error and the message can repeat the key.
        raise StopRunError(
            f"DeepSeek answered {status}: check {KEY_SETTING} and the account's balance"
        )


def _stops_the_run(exc: Exception) -> bool:
    """True for a refused key (401) or an empty balance (402), from either client."""
    return getattr(exc, "status_code", None) in (_UNAUTHORIZED, _PAYMENT_REQUIRED)


def _parse(content: str, validate: Callable[[dict], object]) -> tuple[dict, str | None]:
    """The answer as a checked JSON object, or an empty one and what is wrong with it."""
    try:
        data = json.loads(content)
    except json.JSONDecodeError as exc:
        return {}, f"the answer is not JSON ({exc.msg})"
    if not isinstance(data, dict):
        return {}, "the answer is not a JSON object"
    try:
        validate(data)
    except ValueError as exc:
        return {}, str(exc)
    return data, None
