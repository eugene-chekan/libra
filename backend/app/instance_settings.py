"""Settings an admin changes while the server runs, kept in the `setting` table.

They live in the database only: the first start writes the defaults, and after
that only the admin Settings tab and the `settings` CLI command change them.
"""

import json
from typing import Literal

from pydantic import BaseModel, Field, SecretStr, ValidationError
from sqlmodel import Session, select

from app.models import Setting

LIBRARIAN_ENABLED = "librarian_enabled"
LLM_MODEL = "llm_model"
LLM_API_KEY = "llm_api_key"
LIBRARIAN_PASSAGES = "librarian_passages"
MAX_PASSAGES = 10
LIBRARIAN_METHOD = "librarian_method"
# The search methods a library can use; each is a method of `rag.search`. Only the
# experiment's books have chunk descriptors, so `dense+descriptors` finds the other books
# by `dense` alone. It is here for the pre-defense demo. Best first: pickers show this order.
LIBRARIAN_METHODS = ("bm25+dense", "bm25", "dense", "dense+descriptors")
# The methods that ask the LLM for each question's descriptors, so they need its key.
LLM_METHODS = ("dense+descriptors",)

DEFAULTS: dict[str, object] = {
    LIBRARIAN_ENABLED: False,
    LLM_MODEL: "deepseek-v4-pro",
    LLM_API_KEY: None,
    LIBRARIAN_PASSAGES: 3,
    # The experiment's winner: recall@10 0.860 in the main run of 2026-11-27.
    LIBRARIAN_METHOD: "bm25+dense",
}
SECRETS = frozenset({LLM_API_KEY})


class SettingError(ValueError):
    """A setting that does not exist, or a value it cannot take."""


class InstanceSettings(BaseModel):
    """Every setting, checked. A secret is a `SecretStr`, so printing it hides it."""

    librarian_enabled: bool
    llm_model: str = Field(min_length=1)
    llm_api_key: SecretStr | None
    librarian_passages: int = Field(ge=1, le=MAX_PASSAGES)
    librarian_method: Literal[LIBRARIAN_METHODS]

    @property
    def llm_connected(self) -> bool:
        """Whether an LLM is set: a model name and an API key."""
        return self.llm_api_key is not None

    @property
    def available_methods(self) -> list[str]:
        """The methods a reader may pick now: the LLM ones only while a key is set."""
        return [m for m in LIBRARIAN_METHODS if self.llm_connected or m not in LLM_METHODS]


def _stored(session: Session) -> dict[str, object]:
    return {row.key: json.loads(row.value) for row in session.exec(select(Setting))}


def seed_defaults(session: Session) -> list[str]:
    """Write the default of every setting that is not stored yet.

    Returns:
        The keys written. A value already stored is never changed.
    """
    stored = _stored(session)
    added = [key for key in DEFAULTS if key not in stored]
    for key in added:
        session.add(Setting(key=key, value=json.dumps(DEFAULTS[key])))
    session.commit()
    return added


def load(session: Session) -> InstanceSettings:
    """The current settings; a setting not stored yet has its default."""
    return InstanceSettings.model_validate({**DEFAULTS, **_stored(session)})


def update(session: Session, changes: dict[str, object]) -> InstanceSettings:
    """Check and store new values; nothing is stored if any of them is refused.

    Args:
        session: Open database session.
        changes: New values by key. A secret set to None or "" is removed.

    Returns:
        The settings after the change.

    Raises:
        SettingError: A key does not exist, or a value is refused.
    """
    unknown = sorted(set(changes) - set(DEFAULTS))
    if unknown:
        raise SettingError(f"no such setting: {', '.join(unknown)}")
    cleaned = {
        key: None if key in SECRETS and value == "" else value for key, value in changes.items()
    }
    try:
        checked = InstanceSettings.model_validate({**DEFAULTS, **_stored(session), **cleaned})
    except ValidationError as exc:
        # The message names the fields, never the values, so a refused secret stays hidden.
        fields = ", ".join(str(error["loc"][0]) for error in exc.errors())
        raise SettingError(f"refused value for: {fields}") from None
    for key in cleaned:
        value = getattr(checked, key)
        plain = value.get_secret_value() if isinstance(value, SecretStr) else value
        session.merge(Setting(key=key, value=json.dumps(plain)))
    session.commit()
    return checked
