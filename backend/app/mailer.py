"""Message construction, and sending through SMTP or Resend's HTTPS API."""

import base64
import smtplib
from dataclasses import dataclass, field
from email.message import EmailMessage

import httpx2 as httpx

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
    """The one mail account the server sends from."""

    host: str
    port: int
    username: str | None
    password: str | None = field(repr=False)
    from_address: str
    starttls: bool
    timeout_seconds: int


@dataclass(frozen=True)
class ResendAccount:
    """The Resend account the server sends from (docs/specs/resend-email.md)."""

    api_key: str = field(repr=False)
    from_address: str
    timeout_seconds: int


MailAccount = SmtpAccount | ResendAccount

RESEND_URL = "https://api.resend.com/emails"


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


def resend_payload(message: EmailMessage) -> dict:
    """The JSON body for Resend's send API, from a message that `build_message` made.

    Args:
        message: The message, with a plain text body and any attachments.

    Returns:
        `from`, `to`, `subject` and `text`, and `attachments` in base64 when there are any.
    """
    payload: dict = {
        "from": message["From"],
        "to": [message["To"]],
        "subject": message["Subject"],
        "text": message.get_body(("plain",)).get_content(),
    }
    attachments = [
        {
            "filename": part.get_filename(),
            "content": base64.b64encode(part.get_payload(decode=True)).decode("ascii"),
        }
        for part in message.iter_attachments()
    ]
    if attachments:
        payload["attachments"] = attachments
    return payload


def send_message(
    message: EmailMessage,
    account: MailAccount,
    *,
    transport: httpx.BaseTransport | None = None,
) -> None:
    """Hand a message to the mail server or to Resend, by the type of `account`.

    Args:
        message: What `build_message` or `build_test_message` produced.
        account: An SMTP or a Resend account.
        transport: Tests only: what answers in place of Resend.

    Raises:
        SendFailedError: The mail server or Resend refused it, or could not be reached.
    """
    if isinstance(account, ResendAccount):
        _send_with_resend(message, account, transport)
        return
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


def _send_with_resend(
    message: EmailMessage, account: ResendAccount, transport: httpx.BaseTransport | None
) -> None:
    try:
        with httpx.Client(timeout=account.timeout_seconds, transport=transport) as client:
            response = client.post(
                RESEND_URL,
                json=resend_payload(message),
                headers={"Authorization": f"Bearer {account.api_key}"},
            )
    except httpx.HTTPError as exc:
        log.error("Resend could not be reached: %s", type(exc).__name__)
        raise SendFailedError("Resend could not be reached") from exc
    if response.is_success:
        return
    # Resend's message says what is wrong, but it may repeat the key.
    reason = response.text[:500].replace(account.api_key, "[key]")
    log.error("Resend refused the email with %s: %s", response.status_code, reason)
    if response.status_code in (401, 403):
        raise SendFailedError("Resend refused the API key or the sender address")
    raise SendFailedError("Resend could not be reached")


def get_mailer():
    """Dependency returning the send function, so tests can override it."""
    return send_message
