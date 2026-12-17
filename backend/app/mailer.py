"""Message construction and SMTP transport."""

import smtplib
from dataclasses import dataclass, field
from email.message import EmailMessage
from typing import Literal

from app.logging_config import get_logger

log = get_logger(__name__)

# Base64 turns 3 bytes into 4 characters. Checking the raw file against the
# ceiling would pass books the mail server then refuses — the exact failure
# the check exists to prevent, reached by a different route.
BASE64_OVERHEAD = 4 / 3

# Room for headers, the body, and MIME boundaries on top of the attachment.
_ENVELOPE_ALLOWANCE_BYTES = 8 * 1024


@dataclass(frozen=True)
class SmtpAccount:
    """The one mail account the server sends from, and where it was set."""

    host: str
    port: int
    username: str | None
    password: str | None = field(repr=False)
    from_address: str
    starttls: bool
    timeout_seconds: int
    source: Literal["settings", "environment"]


class SendFailedError(RuntimeError):
    """Raised when the mail server refused or could not be reached."""


def encoded_size(raw_bytes: int) -> int:
    """Approximate the size of `raw_bytes` once base64-encoded into a message.

    Args:
        raw_bytes: The attachment before encoding.

    Returns:
        Its size once base64 encoded, which is what the ceiling applies to.
    """
    return int(raw_bytes * BASE64_OVERHEAD) + _ENVELOPE_ALLOWANCE_BYTES


def build_message(
    *,
    to_address: str,
    from_address: str,
    title: str,
    author: str,
    content: bytes,
    filename: str,
) -> EmailMessage:
    message = EmailMessage()
    message["To"] = to_address
    message["From"] = from_address
    # Amazon ignores the subject for EPUB; this is for the human who later
    # reads their own sent-mail folder.
    message["Subject"] = title
    # Some servers treat a wholly empty body as suspicious.
    message.set_content(f"{title} by {author}, sent from your libra library.")
    message.add_attachment(
        content,
        maintype="application",
        subtype="epub+zip",
        filename=filename,
    )
    return message


def build_test_message(*, to_address: str, from_address: str) -> EmailMessage:
    """A short email with no attachment, to check the mail account."""
    message = EmailMessage()
    message["To"] = to_address
    message["From"] = from_address
    message["Subject"] = "libra test email"
    message.set_content(
        "This is a test email from your libra library. The mail account for Send to Kindle works."
    )
    return message


def send_message(message: EmailMessage, account: SmtpAccount) -> None:
    """Hand a message to the mail server of `account`.

    Args:
        message: What `build_message` or `build_test_message` produced.
        account: SMTP host, port, credentials and timeout.

    Raises:
        SendFailedError: The mail server refused it.
    """
    try:
        with smtplib.SMTP(account.host, account.port, timeout=account.timeout_seconds) as smtp:
            if account.starttls:
                smtp.starttls()
            if account.username and account.password:
                smtp.login(account.username, account.password)
            smtp.send_message(message)
    except smtplib.SMTPAuthenticationError as exc:
        log.error("SMTP authentication failed for user %r: %s", account.username, exc)
        raise SendFailedError("The mail server rejected our credentials") from exc
    except (smtplib.SMTPException, OSError) as exc:
        log.error("SMTP delivery failed: %s", exc)
        raise SendFailedError("The mail server could not be reached") from exc


def get_mailer():
    """Dependency returning the send function, so tests can override it."""
    return send_message
