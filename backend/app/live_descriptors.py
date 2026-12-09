"""A typed question's descriptors from the LLM, for the experiment page and the librarian."""

from collections import OrderedDict

import httpx2
from sqlmodel import Session

from app import instance_settings
from app.config import Settings
from rag.deepseek import ChatStatusError, HttpChat
from rag.descriptors import QUESTION_DESCRIPTORS, QUESTION_PROMPT, describe

# Typed questions whose descriptors are kept, so asking again makes no new API call.
KEPT_DESCRIPTIONS = 256
# A page waits for the LLM this long; the experiment's own runs waited 120 s.
LIVE_TIMEOUT_SECONDS = 30

_described: OrderedDict[str, list[str]] = OrderedDict()


def llm_client(key: str, base_url: str) -> HttpChat:
    """The chat client for a typed question: no retry and a short wait, as a page needs."""
    return HttpChat(key, base_url, LIVE_TIMEOUT_SECONDS)


def describe_question(
    session: Session, settings: Settings, question: str
) -> tuple[list[str] | None, str | None]:
    """A typed question's descriptors, with the experiment's prompt and model.

    Args:
        session: Open database session; it holds the LLM key.
        settings: Names the LLM's model and address.
        question: The question's text.

    Returns:
        The descriptors, or None and why there are none.
    """
    if question in _described:
        _described.move_to_end(question)
        return _described[question], None
    key = instance_settings.load(session).llm_api_key
    if key is None:
        return None, "No LLM key is set, so a new question gets no descriptors."
    # Here, not at the top: the server does not load the SDK until a question needs it.
    from rag.deepseek import DeepSeek, InvalidOutputError, StopRunError

    deepseek = DeepSeek(
        settings.model_copy(update={"deepseek_api_key": key}),
        client=llm_client(key.get_secret_value(), settings.deepseek_base_url),
    )
    try:
        found, _ = describe(deepseek, QUESTION_PROMPT, question, QUESTION_DESCRIPTORS)
    except InvalidOutputError:
        return None, "The LLM gave no valid descriptors for this question."
    except StopRunError:
        return None, "The LLM refused the key, or the account has no balance."
    except (ChatStatusError, httpx2.HTTPError, ValueError, KeyError) as exc:
        # Only the error's type: its message can repeat the request.
        return None, f"The LLM could not be reached ({type(exc).__name__})."
    _described[question] = found
    if len(_described) > KEPT_DESCRIPTIONS:
        _described.popitem(last=False)
    return found, None
