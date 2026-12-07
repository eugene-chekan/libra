"""The httpx2 chat client the server uses for a typed question, against a mock transport."""

import json

import httpx2
import pytest
from pydantic import SecretStr

from app.config import Settings
from rag.deepseek import MAX_OUTPUT_TOKENS, ChatStatusError, DeepSeek, HttpChat, StopRunError

KEY = "sk-test-secret-123"
BASE_URL = "https://llm.example/v1/"
ANSWER = {
    "model": "served-model",
    "system_fingerprint": "fp_1",
    "choices": [{"message": {"role": "assistant", "content": '{"a": 1}'}}],
    "usage": {"prompt_tokens": 7, "completion_tokens": 3, "prompt_cache_hit_tokens": 5},
}


def chat(handler: httpx2.MockTransport) -> DeepSeek:
    client = HttpChat(KEY, BASE_URL, 5, transport=handler)
    return DeepSeek(Settings(deepseek_api_key=SecretStr(KEY)), client=client)


def test_it_sends_the_experiment_request_and_reads_the_answer() -> None:
    sent: list[httpx2.Request] = []

    def answer(request: httpx2.Request) -> httpx2.Response:
        sent.append(request)
        return httpx2.Response(200, json=ANSWER)

    completion = chat(httpx2.MockTransport(answer)).complete_json("json", "q", lambda d: None)

    assert str(sent[0].url) == "https://llm.example/v1/chat/completions"
    assert sent[0].headers["Authorization"] == f"Bearer {KEY}"
    body = json.loads(sent[0].content)
    assert body["temperature"] == 0
    assert body["max_tokens"] == MAX_OUTPUT_TOKENS
    assert body["response_format"] == {"type": "json_object"}
    # extra_body is merged into the JSON, as the SDK does.
    assert body["thinking"] == {"type": "disabled"}
    assert "extra_body" not in body
    assert completion.data == {"a": 1}
    assert (completion.model, completion.system_fingerprint) == ("served-model", "fp_1")
    assert (completion.prompt_tokens, completion.completion_tokens) == (7, 3)
    assert completion.cache_hit_tokens == 5


def test_a_missing_cache_field_reads_as_unknown() -> None:
    usage = {"prompt_tokens": 7, "completion_tokens": 3}
    answer = {**ANSWER, "usage": usage}
    client = chat(httpx2.MockTransport(lambda request: httpx2.Response(200, json=answer)))

    assert client.complete_json("json", "q", lambda d: None).cache_hit_tokens is None


@pytest.mark.parametrize("status", [401, 402])
def test_a_refused_key_or_balance_stops_the_run(status: int) -> None:
    client = chat(httpx2.MockTransport(lambda request: httpx2.Response(status)))

    with pytest.raises(StopRunError, match=str(status)):
        client.complete_json("json", "q", lambda d: None)


def test_another_error_status_is_raised_without_the_server_message() -> None:
    refusal = httpx2.Response(500, json={"error": f"bad key {KEY}"})
    client = chat(httpx2.MockTransport(lambda request: refusal))

    with pytest.raises(ChatStatusError) as caught:
        client.complete_json("json", "q", lambda d: None)

    assert caught.value.status_code == 500
    assert KEY not in str(caught.value)
