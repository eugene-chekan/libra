# Spec: send email through Resend

**Status:** Implemented 2026-12-20, on the branch `feat/resend-email`.

## Why

Send to Kindle sends email over SMTP (see [smtp-settings.md](smtp-settings.md)).
Railway blocks SMTP on its Free, Trial and Hobby plans. Production runs on
Hobby, so Send to Kindle fails there, whatever the settings say.

[Resend](https://resend.com) sends email over HTTPS, which Railway allows.
Railway recommends it. So an admin can now pick Resend instead of SMTP, on the
same **Settings** tab.

## Goals

- An admin picks the way to send: `smtp` or `resend`.
- With Resend, Send to Kindle and the test email work as they do with SMTP.
- Everything is set on the admin page. An environment variable is a fallback,
  with the same rules as the SMTP fields.

## Not in scope

- Replacing SMTP. A home server with an open SMTP port keeps using it.
- Other services (SendGrid, Brevo, Cloudflare Email Sending). The provider
  setting leaves room for them.
- Resend's own SMTP server. Railway blocks it like any other SMTP server.

## What a Resend account needs

Resend sends to any address only from a domain you own and have verified with
them. Without a domain, it sends only to your own Resend account address, and
answers `403` for anything else. Each reader still approves the sender address
on Amazon, as with SMTP.

Production uses `mylibra.net`, bought at Cloudflare on 2026-12-20.

## Approaches

| Approach | Trade-off | Picked |
|---|---|---|
| Resend as a second provider, next to SMTP | Some more settings; every install keeps working | **Yes** |
| Replace SMTP with Resend | Fewer settings; breaks installs that use SMTP, and needs a domain | No |
| Cloudflare Email Sending | Same idea; reaching a Kindle address needs the Workers Paid plan ($5 a month), and it is in beta | No |
| Upgrade Railway to Pro so SMTP works | No code; about $20 a month | No |

## What is stored

Three new keys in the `setting` table, with the same rules as the SMTP keys:

| Key | Environment variable | Notes |
|---|---|---|
| `email_provider` | `LIBRA_EMAIL_PROVIDER` | `smtp` or `resend`. Default `smtp`, so nothing changes for an existing install. |
| `resend_api_key` | `LIBRA_RESEND_API_KEY` | A secret, like `smtp_password`. Never shown again, never logged. |
| `resend_from` | `LIBRA_RESEND_FROM` | The sender address, on the verified domain. Must look like an email address. |

Each field is used in the same order as an SMTP field: the stored value, else
the environment variable, else the default. The nine mail fields now share one
mechanism (`InstanceSettings.mail_value`, `mail_sources`, `mail_account`).

`settings set resend_api_key` asks for the key with a hidden prompt, like the
SMTP password.

## Sending

`InstanceSettings.mail_account(env)` returns the account in use:

- With `smtp`: an `SmtpAccount`, built as before. None without a mail server or
  a sender.
- With `resend`: a `ResendAccount` (API key, sender, timeout). None without a key
  or a sender.

`mailer.send_message(message, account)` stays the one way to send. It looks at
the type of account:

- `SmtpAccount`: SMTP, as before.
- `ResendAccount`: `POST https://api.resend.com/emails` with `httpx2`, which the
  backend already has. The JSON has `from`, `to`, `subject`, `text`, and each
  attachment as `{filename, content}` with the content in base64. It is built
  from the same `EmailMessage` that `build_message` and `build_test_message`
  make, so those do not change. No Resend library is added: one HTTP call does
  not need one.

Errors keep their current meaning for the caller:

- `401` or `403` from Resend: `SendFailedError("Resend refused the API key or the sender address")`.
  The log has Resend's message, which says which one. It never has the key.
- Any other error answer, a timeout, or no connection:
  `SendFailedError("Resend could not be reached")`.

`LIBRA_SMTP_TIMEOUT_SECONDS` is the timeout for both providers. Resend allows
40 MB per email. `LIBRA_KINDLE_MAX_ATTACHMENT_BYTES` (50 MB) stays the check in
front of both.

## API

`GET /api/settings` and `PATCH /api/settings` gain `email_provider`,
`resend_from` and `resend_api_key_set` (`resend_api_key` in `PATCH`). Two fields
are renamed, because they now cover every mail field and not only SMTP:

- `smtp_sources` becomes `mail_sources`, with all nine keys.
- `smtp_configured` becomes `mail_configured`: the chosen provider has what it
  needs to send.

Only the client reads these fields, and it changes in the same PR.

`POST /api/settings/test-email` and `POST /api/books/{id}/send-to-kindle` use
`mail_account`. Their answers do not change.

## The admin page

At the top of the "Send to Kindle email" section, a choice of two:
**SMTP** or **Resend**. It is saved with the rest of the form, and it has the
same source hint and "Use environment" button as every other field.

- With SMTP chosen, the page shows the SMTP fields, as now.
- With Resend chosen, it shows **API key** (a password box, empty, "Saved here.
  Leave this empty to keep it.") and **Sender address** ("Readers approve this
  address on Amazon.").

The fields of the provider not chosen stay stored, so switching back loses
nothing. The test email works for both.

## Left to the builder

- The exact words of hints and messages, in the style of the page as it is.
- Tests: the mailer against a fake Resend endpoint (`httpx2.MockTransport`),
  the settings rules, the routes, and the screen with `FakeLibraApi`. The fake
  follows the server's rules.

## Setup on production, after it ships

1. In Resend, add `mylibra.net`, and copy its DNS records into Cloudflare.
2. In Resend, make an API key that can only send.
3. On the admin page: pick Resend, paste the key, set the sender (for example
   `libra@mylibra.net`), save, and send a test email.
4. Each reader adds that sender to their approved list on Amazon.
