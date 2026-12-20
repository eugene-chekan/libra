# Spec: SMTP settings on the admin page

**Status:** Implemented for issue #110.

> **Later change (2026-12-20):** Resend joined SMTP as a second way to send.
> `smtp_sources` is now `mail_sources`, and `smtp_configured` is now
> `mail_configured`, because they cover the Resend fields too. See
> [resend-email.md](resend-email.md). The rules below still hold for each field.

## Goal

Send to Kindle needs one mail account for the whole server (see
[kindle-delivery.md](kindle-delivery.md)). Until now, an admin could set that
account only with the `LIBRA_SMTP_*` environment variables. To change it, they
had to edit the environment and restart the server.

This feature lets an admin set the mail account on the admin page, in a new
**Settings** tab. The admin can also send a test email, to check the account
before a reader tries it.

## What is stored

These six settings go into the `setting` table, next to the librarian
settings (`app/instance_settings.py`). Each one has the same name as its field
on the environment `Settings`, and each one may be stored or not:

| Key | Environment variable | Notes |
|---|---|---|
| `smtp_host` | `LIBRA_SMTP_HOST` | The mail server. |
| `smtp_port` | `LIBRA_SMTP_PORT` | 1 to 65535. Default 587. |
| `smtp_username` | `LIBRA_SMTP_USERNAME` | Not set means no login. |
| `smtp_password` | `LIBRA_SMTP_PASSWORD` | A secret, like `llm_api_key`. Never shown again. |
| `smtp_from` | `LIBRA_SMTP_FROM` | The sender address. Every reader must approve it on Amazon. |
| `smtp_starttls` | `LIBRA_SMTP_STARTTLS` | Upgrade the connection to TLS before the login. Default true. |

The default of every stored key is `null`: "not stored". The defaults 587 and
true belong to the environment `Settings`, and apply when neither place sets
the field.

Two SMTP values stay in the environment only:
`LIBRA_SMTP_TIMEOUT_SECONDS` and `LIBRA_KINDLE_MAX_ATTACHMENT_BYTES`. A
household never needs to change them, and they are not part of the account.

The rules for a stored value:

- An empty string means "not stored", the same as `null`. A form sends `""`
  for an empty field, so this rule keeps the form simple.
- `smtp_from` must look like an email address: one `@`, no spaces.
- `smtp_port` is a whole number from 1 to 65535.

## Which value is used

**Decided (by the owner, 2026-12-17): each field on its own.** For each of the
six fields, the server uses:

1. the value stored on the admin page, if there is one;
2. else the `LIBRA_SMTP_*` variable, if it is set;
3. else the default (587 for the port, true for STARTTLS, none for the rest).

So a stored server may use the password from `LIBRA_SMTP_PASSWORD`, and a
stored sender may use the server from `LIBRA_SMTP_HOST`.
`InstanceSettings.smtp_account()` is the one place that builds the account in
use. Send to Kindle is on when the account in use has a mail server and a
sender address. If not, sending answers `503`, as before.

An earlier version of this spec picked one whole account from one place, and
never mixed the two. The owner chose each field on its own instead. The cost
to keep in mind: when a login fails, the wrong value may come from either
place. The admin page says where each value comes from, for this reason.

Why the stored value wins:

- **Existing installs keep working with no change.** A new install stores
  nothing, so an install that uses the environment keeps using it. This
  includes Docker and Railway.
- **The admin page can always change a field.** If the environment won, a
  field set in `LIBRA_SMTP_*` could not be changed on the page.
- **The way back is one click per field.** Removing a stored value (`null`)
  gives that field back to the environment.

The account is read again for each send. A change takes effect at once, with
no restart.

## The password

`smtp_password` is a secret. It follows the same rules as `llm_api_key`:

- No response ever contains it. `GET /api/settings` has only
  `smtp_password_set: true | false`, for the password in use, stored or from
  `LIBRA_SMTP_PASSWORD`. `smtp_sources.smtp_password` says which.
- No log line and no error message contains it.
- The CLI never takes it as an argument, so it is not kept in the shell
  history: `settings set smtp_password` asks for it with a hidden prompt.
- `PATCH` with `smtp_password: null` or `""` removes the stored one. Then
  `LIBRA_SMTP_PASSWORD` is used again, if it is set.

A stored password is plain text in the database, like `llm_api_key`. So a
backup of the database file holds it. An admin who does not want that can
keep the password in `LIBRA_SMTP_PASSWORD` and store only the other fields.
Encryption at rest would need a key, and that key would live in the
environment again, next to the database. It gains little for a home server,
so it is out of scope.

## API

`GET /api/settings` and `PATCH /api/settings` (admin only) carry the new
fields:

```json
{
  "librarian_enabled": false,
  "llm_model": "deepseek-v4-pro",
  "llm_api_key_set": false,
  "smtp_host": "smtp.gmail.com",
  "smtp_port": 587,
  "smtp_username": "libra@gmail.com",
  "smtp_password_set": true,
  "smtp_from": "libra@gmail.com",
  "smtp_starttls": true,
  "smtp_sources": {
    "smtp_host": "settings",
    "smtp_port": null,
    "smtp_username": "environment",
    "smtp_password": "environment",
    "smtp_from": "environment",
    "smtp_starttls": null
  },
  "smtp_configured": true
}
```

- The `smtp_` values are the values in use, field by field.
- `smtp_sources` says where each one comes from: `"settings"` (stored),
  `"environment"`, or `null` (neither: the default applies).
- `smtp_configured` is true when the account in use has a mail server and a
  sender address, so Send to Kindle can send.

`PATCH` takes the six keys, with `smtp_password` in place of
`smtp_password_set`, and changes only the keys sent. A key sent with a value
stores it. A key sent as `null` removes the stored value, so the field goes
back to the environment. Its answer has the same shape as `GET`. A refused
value is `422`, and nothing is stored.

`POST /api/settings/test-email` (admin only) sends a short email with the
account in use:

- Body: `{"to": "someone@example.com"}`.
- `202` with `{"sent_to": "...", "attempted_at": "..."}` when the mail
  server accepted it. Like Send to Kindle, this does not promise the email
  arrived.
- `503` when there is no mail server or no sender. `502` when the mail server
  refused the login or could not be reached, with the same short messages as
  Send to Kindle. `422` when `to` is not an email address.

The test uses the **saved** values, not the values typed in the form. The
page asks the admin to save first. So a test that passes proves the account
the readers will use.

The email goes to an address the admin types. The page fills in the sender
address, because sending to yourself is the simplest check. Sending the test
to a Kindle address is a bad idea: Amazon drops a mail with no book in it.

## The admin page

A third tab, **Settings**, after Users and Maintenance, at `/admin/settings`.
It has one section today: **Send to Kindle email**.

- A line that says whether Send to Kindle is on.
- The form: server, port, username, password, sender address, and a
  STARTTLS checkbox. Each field shows the value in use, and under it where
  the value comes from: "Saved here.", "From LIBRA_SMTP_HOST.", or "Not set."
  The fields are empty when nothing sets them.
- The password field is always empty. Under it, the page says whether a
  password is set, and where. An empty password field on save keeps the
  password in use.
- **Save sends only the fields the admin changed.** A field sent is stored,
  and from then on its environment value is not used. So a field left as
  shown must not be sent: it would pin the environment's value in the
  database, and a later change to `LIBRA_SMTP_*` would do nothing. An emptied
  field is sent as `null`, so it goes back to the environment.
- A field saved here has a small **Use environment** button beside its source
  line. It removes that one stored value. It refreshes only that field in the
  form, so what the admin typed in other fields stays.
- **Send a test email**: an address field and a button. The button is off
  while the form has changes that are not saved, or when there is no mail
  server or no sender. The result shows under the button, as text a screen
  reader reads out (a `role="status"` element).

After a save, an empty test address takes the sender address, so a new
account can be tested at once.

The client does not read `kindle_sender` today, so a save does not ask for
`/api/auth/me` again.

## Out of scope

- The upload size cap and the other environment settings. Issue #110 named
  the upload cap too. It stays in the environment for now.
- Encryption of the stored password (see above).
- The librarian settings on the page. The client on `main` has no librarian
  yet, so the tab shows only the email section.
- A test with values that are not saved yet.
- A stored "no login" that hides a `LIBRA_SMTP_USERNAME`. Not stored means
  "use the environment", so to send with no login, unset the variable.

## Tests

Backend (`tests/test_smtp_settings.py`):

- A stored field wins and the others come from the environment; a whole
  stored account takes nothing from it; `null` gives one field back.
- `smtp_sources` says where each field comes from, with `null` for a field
  that only has its default.
- A refused value stores nothing. A server with no sender anywhere is stored,
  but delivery stays off.
- No response from the new endpoints contains the password, stored or from
  the environment.
- The test email goes through the injected mailer, to the address given,
  with the account in use; `503` with no account; `502` when the mailer
  fails; `403` for a reader.
- In `tests/test_instance_settings.py`, next to the other CLI tests: the CLI
  asks for `smtp_password` with a prompt and refuses it as an argument,
  stores `smtp_port` as a number, and an empty value removes a stored field.

Client: the fake API keeps the stored values and the `LIBRA_SMTP_*` values,
and picks each field by the same rule. The screen tests
(`AdminSettingsScreen.test.tsx`) check what is on screen after each action,
including that Save sends only the changed fields.
`e2e/admin-settings.spec.ts` runs the tab against a real backend: it saves a
mail server on `mail.invalid`, a name that never resolves, so the test email
reaches `smtplib` and fails at once with "The mail server could not be
reached".
