"""Settings an admin changes while the server runs, kept in the `setting` table.

They live in the database only: the first start writes the defaults, and after
that only the admin Settings tab and the `settings` CLI command change them.
The mail fields are the exception: each one not stored here comes from its
`LIBRA_` variable. See `InstanceSettings.mail_account`,
docs/specs/smtp-settings.md and docs/specs/resend-email.md.
"""

import json
from typing import Literal

from pydantic import BaseModel, Field, SecretStr, ValidationError, field_validator
from sqlmodel import Session, select

from app.config import EmailProvider, Settings
from app.mailer import MailAccount, ResendAccount, SmtpAccount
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
EMAIL_PROVIDER = "email_provider"
RESEND_API_KEY = "resend_api_key"
RESEND_FROM = "resend_from"

DEFAULTS: dict[str, object] = {
    LIBRARIAN_ENABLED: False,
    LLM_MODEL: "deepseek-v4-pro",
    LLM_API_KEY: None,
    SMTP_HOST: None,
    SMTP_PORT: None,
    SMTP_USERNAME: None,
    SMTP_PASSWORD: None,
    SMTP_FROM: None,
    SMTP_STARTTLS: None,
    EMAIL_PROVIDER: None,
    RESEND_API_KEY: None,
    RESEND_FROM: None,
}
SECRETS = frozenset({LLM_API_KEY, SMTP_PASSWORD, RESEND_API_KEY})

SMTP_FIELDS = (SMTP_HOST, SMTP_PORT, SMTP_USERNAME, SMTP_PASSWORD, SMTP_FROM, SMTP_STARTTLS)
# The mail fields, each named the same here and on the environment `Settings`.
MAIL_FIELDS = (*SMTP_FIELDS, EMAIL_PROVIDER, RESEND_API_KEY, RESEND_FROM)

MailSource = Literal["settings", "environment"]


class SettingError(ValueError):
    """A setting that does not exist, or a value it cannot take."""


class InstanceSettings(BaseModel):
    """Every setting, checked. A secret is a `SecretStr`, so printing it hides it.

    A mail field set to None is not stored: its `LIBRA_` value is used.
    """

    librarian_enabled: bool
    llm_model: str = Field(min_length=1)
    llm_api_key: SecretStr | None
    smtp_host: str | None
    smtp_port: int | None = Field(ge=1, le=65535)
    smtp_username: str | None
    smtp_password: SecretStr | None
    smtp_from: str | None
    smtp_starttls: bool | None
    email_provider: EmailProvider | None
    resend_api_key: SecretStr | None
    resend_from: str | None

    @field_validator(SMTP_HOST, SMTP_USERNAME, mode="before")
    @classmethod
    def _blank_is_unset(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip() or None
        return value

    @field_validator(SMTP_FROM, RESEND_FROM, mode="before")
    @classmethod
    def _sender(cls, value: object) -> object:
        return email_address(value) if isinstance(value, str) else value

    @property
    def llm_connected(self) -> bool:
        """Whether an LLM is set: a model name and an API key."""
        return self.llm_api_key is not None

    def mail_value(self, key: str, env: Settings) -> object:
        """One mail field in use: the stored value, else the environment's (or its default).

        Args:
            key: One of `MAIL_FIELDS`.
            env: The environment settings.

        Returns:
            The plain value; a stored password is no longer a `SecretStr`.
        """
        stored = getattr(self, key)
        if stored is None:
            return getattr(env, key)
        return stored.get_secret_value() if isinstance(stored, SecretStr) else stored

    def mail_sources(self, env: Settings) -> dict[str, MailSource | None]:
        """Where each mail field in use comes from; None when neither sets it.

        Args:
            env: The environment settings.

        Returns:
            One entry for each of `MAIL_FIELDS`. None means the environment default applies.
        """
        sources: dict[str, MailSource | None] = {}
        for key in MAIL_FIELDS:
            if getattr(self, key) is not None:
                sources[key] = "settings"
            elif key in env.model_fields_set and getattr(env, key) not in (None, ""):
                sources[key] = "environment"
            else:
                sources[key] = None
        return sources

    def mail_account(self, env: Settings) -> MailAccount | None:
        """The account in use for the chosen provider, from the stored values and the environment.

        Args:
            env: The environment settings, the fallback and the source of the timeout.

        Returns:
            The account, or None when the chosen provider lacks what it needs: a mail server
            and a sender for SMTP, an API key and a sender for Resend.
        """
        if self.mail_value(EMAIL_PROVIDER, env) == "resend":
            api_key = self.mail_value(RESEND_API_KEY, env)
            from_address = self.mail_value(RESEND_FROM, env)
            if not api_key or not from_address:
                return None
            return ResendAccount(
                api_key=api_key,
                from_address=from_address,
                timeout_seconds=env.smtp_timeout_seconds,
            )
        host = self.mail_value(SMTP_HOST, env)
        from_address = self.mail_value(SMTP_FROM, env)
        if not host or not from_address:
            return None
        return SmtpAccount(
            host=host,
            port=self.mail_value(SMTP_PORT, env),
            username=self.mail_value(SMTP_USERNAME, env) or None,
            password=self.mail_value(SMTP_PASSWORD, env) or None,
            from_address=from_address,
            starttls=self.mail_value(SMTP_STARTTLS, env),
            timeout_seconds=env.smtp_timeout_seconds,
        )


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
