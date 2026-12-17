"""Settings an admin changes while the server runs, kept in the `setting` table.

They live in the database only: the first start writes the defaults, and after
that only the admin Settings tab and the `settings` CLI command change them.
The SMTP account is the one setting that the environment can also give; see
`InstanceSettings.smtp_account` and docs/specs/smtp-settings.md.
"""

import json

from pydantic import BaseModel, Field, SecretStr, ValidationError, ValidationInfo, field_validator
from sqlmodel import Session, select

from app.config import Settings
from app.mailer import SmtpAccount
from app.models import Setting, email_address

LIBRARIAN_ENABLED = "librarian_enabled"
LLM_MODEL = "llm_model"
LLM_API_KEY = "llm_api_key"
SMTP_HOST = "smtp_host"
SMTP_PORT = "smtp_port"
SMTP_USERNAME = "smtp_username"
SMTP_PASSWORD = "smtp_password"
SMTP_FROM = "smtp_from"
SMTP_STARTTLS = "smtp_starttls"

DEFAULTS: dict[str, object] = {
    LIBRARIAN_ENABLED: False,
    LLM_MODEL: "deepseek-v4-pro",
    LLM_API_KEY: None,
    SMTP_HOST: None,
    SMTP_PORT: 587,
    SMTP_USERNAME: None,
    SMTP_PASSWORD: None,
    SMTP_FROM: None,
    SMTP_STARTTLS: True,
}
SECRETS = frozenset({LLM_API_KEY, SMTP_PASSWORD})


class SettingError(ValueError):
    """A setting that does not exist, or a value it cannot take."""


class InstanceSettings(BaseModel):
    """Every setting, checked. A secret is a `SecretStr`, so printing it hides it."""

    librarian_enabled: bool
    llm_model: str = Field(min_length=1)
    llm_api_key: SecretStr | None
    smtp_host: str | None
    smtp_port: int = Field(ge=1, le=65535)
    smtp_username: str | None
    smtp_password: SecretStr | None
    smtp_from: str | None
    smtp_starttls: bool

    @field_validator(SMTP_HOST, SMTP_USERNAME, mode="before")
    @classmethod
    def _blank_is_unset(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip() or None
        return value

    @field_validator(SMTP_FROM, mode="before")
    @classmethod
    def _sender(cls, value: object, info: ValidationInfo) -> object:
        """An address, and there must be one when a mail server is stored."""
        if isinstance(value, str):
            value = email_address(value)
        if value is None and info.data.get(SMTP_HOST) is not None:
            raise ValueError("a mail server needs a sender address")
        return value

    @property
    def llm_connected(self) -> bool:
        """Whether an LLM is set: a model name and an API key."""
        return self.llm_api_key is not None

    def smtp_account(self, env: Settings) -> SmtpAccount | None:
        """The mail account in use: the stored one if a server is stored, else the environment's.

        Args:
            env: The environment settings, the fallback and the source of the timeout.

        Returns:
            The account, or None when neither place has a complete one. The two are never mixed.
        """
        if self.smtp_host is not None and self.smtp_from is not None:
            password = self.smtp_password
            return SmtpAccount(
                host=self.smtp_host,
                port=self.smtp_port,
                username=self.smtp_username,
                password=password.get_secret_value() if password is not None else None,
                from_address=self.smtp_from,
                starttls=self.smtp_starttls,
                timeout_seconds=env.smtp_timeout_seconds,
                source="settings",
            )
        if self.smtp_host is None and env.smtp_host and env.smtp_from:
            return SmtpAccount(
                host=env.smtp_host,
                port=env.smtp_port,
                username=env.smtp_username,
                password=env.smtp_password,
                from_address=env.smtp_from,
                starttls=env.smtp_starttls,
                timeout_seconds=env.smtp_timeout_seconds,
                source="environment",
            )
        return None


def _reasons(exc: ValidationError) -> str:
    """The refused fields with pydantic's reasons; never a value, and no reason for a secret."""
    reasons = []
    for error in exc.errors():
        key = str(error["loc"][0])
        why = error["msg"].removeprefix("Value error, ")
        reasons.append(key if key in SECRETS else f"{key} ({why})")
    return ", ".join(reasons)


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
        raise SettingError(f"refused value for: {_reasons(exc)}") from None
    for key in cleaned:
        value = getattr(checked, key)
        plain = value.get_secret_value() if isinstance(value, SecretStr) else value
        session.merge(Setting(key=key, value=json.dumps(plain)))
    session.commit()
    return checked
